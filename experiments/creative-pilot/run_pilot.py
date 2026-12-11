"""Independent five-stage experiment with explicit, immutable stage receipts.

No network, no credentials, no automatic inference. The operator supplies each
raw response from an independently invoked model. Receipts attest local bytes,
not a provider signature or the truth of an operator's provenance claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from pilot import STAGES, prompt, require, validate_rules, validate_case, items

VERSION = "creative-pilot-run-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(raw):
    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                       parse_constant=invalid)
    require(isinstance(value, dict), "expected JSON object")
    return value


def atomic_new(path, data):
    # Exclusive publication: a concurrent writer cannot replace an accepted file.
    fd, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        os.unlink(temporary)


def init(directory, choices, seed):
    require(isinstance(choices, dict) and bool(choices), "choices required")
    directory.mkdir(parents=True, exist_ok=False)
    atomic_new(directory / "run.json", encode({
        "version": VERSION, "choices": choices, "seed": str(seed)}))


def require_text(obj, fields):
    for key in fields:
        require(isinstance(obj.get(key), str) and bool(obj[key].strip()),
                "missing text: " + key)


def require_text_list(obj, key):
    rows = obj.get(key)
    require(isinstance(rows, list) and bool(rows) and
            all(isinstance(x, str) and x.strip() for x in rows),
            "missing text list: " + key)


def stage_instruction(key):
    return {
        "rules": "Respect the executable D100 contract above. Use JSON numbers for integer values; no executable code.",
        "world": "Return title, premise, laws (nonempty string array). Distinguish fiction and historical claims.",
        "depth": "Return entities (array of objects with id, kind, name, description), relations (array of objects with from, to, relation). Stable unique ids; no dangling references.",
        "scenario": "Return title, situation, hooks (array of objects with kind, motif, refs), approaches (nonempty string array), if_ignored. Each ref must name an entity from depth. Hooks are abstract, not mandatory dialogue.",
        "gm": "Return voice, pacing, agent_directives (nonempty string array), opening_example. The example is illustrative, not compulsory.",
    }[key]


def make_request(meta, prior, stage):
    key = STAGES[stage - 1][0]
    return (prompt(stage, meta["choices"], prior, meta["seed"]) +
            "\n" + stage_instruction(key) + "\n").encode("utf-8")


def validate_stage(key, obj, previous):
    if key == "rules":
        validate_rules(obj)
    elif key == "world":
        require_text(obj, ("title", "premise"))
        require_text_list(obj, "laws")
    elif key == "depth":
        require(isinstance(obj.get("entities"), list) and obj["entities"], "entities required")
        refs = set(items(obj["entities"]))
        for entity in obj["entities"]:
            require_text(entity, ("id", "kind", "name", "description"))
        require(isinstance(obj.get("relations"), list), "relations required")
        for edge in obj["relations"]:
            require(edge["from"] in refs and edge["to"] in refs, "bad relation reference")
            require_text(edge, ("relation",))
    elif key == "scenario":
        require_text(obj, ("title", "situation", "if_ignored"))
        require_text_list(obj, "approaches")
        refs = set(items(previous["depth"]["entities"]))
        require(isinstance(obj.get("hooks"), list), "hooks required")
        for hook in obj["hooks"]:
            require_text(hook, ("kind", "motif"))
            require(hook["kind"] in ("abstraction", "ressort"), "unsupported hook kind")
            require(isinstance(hook.get("refs"), list) and set(hook["refs"]) <= refs,
                    "bad hook reference")
    elif key == "gm":
        require_text(obj, ("voice", "pacing", "opening_example"))
        require_text_list(obj, "agent_directives")


def load(directory):
    meta_bytes = (directory / "run.json").read_bytes()
    meta = decode(meta_bytes)
    require(meta.get("version") == VERSION, "unknown run version")
    prior = {}
    receipts = []
    missing = False
    for stage, (key, _) in enumerate(STAGES, 1):
        path = directory / (key + ".receipt.json")
        if not path.exists():
            missing = True
            continue
        require(not missing, "stage receipt gap")
        raw_receipt = path.read_bytes()
        record = decode(raw_receipt)
        expected = make_request(meta, prior, stage)
        require(record["stage"] == stage and record["key"] == key, "wrong stage identity")
        require(record["run_sha256"] == digest(meta_bytes), "run metadata changed")
        require(record["request"].encode("utf-8") == expected, "request changed")
        require(record["request_sha256"] == digest(expected), "request digest mismatch")
        raw = record["raw_response"].encode("utf-8")
        require(record["response_sha256"] == digest(raw), "response digest mismatch")
        require(record["previous_receipt_sha256"] == (receipts[-1] if receipts else None),
                "receipt chain broken")
        require_text(record, ("model", "provider", "origin"))
        require(record["origin"] in ("operator_reported", "synthetic"), "invalid origin")
        obj = decode(raw)
        validate_stage(key, obj, prior)
        prior[key] = obj
        receipts.append(digest(raw_receipt))
    return meta, prior, receipts, digest(meta_bytes)


def next_request(directory):
    meta, prior, _, _ = load(directory)
    require(len(prior) < len(STAGES), "run complete")
    return make_request(meta, prior, len(prior) + 1)


def accept(directory, raw, request, provider, model, origin="operator_reported"):
    meta, prior, chain, run_hash = load(directory)
    stage = len(prior) + 1
    require(stage <= len(STAGES), "run complete")
    key = STAGES[stage - 1][0]
    expected = make_request(meta, prior, stage)
    require(request == expected, "response belongs to a different request")
    require(origin in ("operator_reported", "synthetic"), "invalid origin")
    require_text({"model": model, "provider": provider}, ("model", "provider"))
    obj = decode(raw)
    validate_stage(key, obj, prior)
    record = {
        "stage": stage, "key": key, "run_sha256": run_hash,
        "request": request.decode("utf-8"), "request_sha256": digest(request),
        "raw_response": raw.decode("utf-8"), "response_sha256": digest(raw),
        "previous_receipt_sha256": chain[-1] if chain else None,
        "provider": provider, "model": model, "origin": origin,
    }
    atomic_new(directory / (key + ".receipt.json"), encode(record))
    return key


def export_case(directory, players, checks):
    meta, prior, receipts, _ = load(directory)
    require(len(prior) == len(STAGES), "incomplete run")
    case = {"choices": meta["choices"], **prior, "players": players, "checks": checks}
    verdict = validate_case(case)
    return {"case": case, "qualification": verdict, "receipt_sha256": receipts,
            "provenance": "Local receipts; provider identity is operator-reported, not independently verified."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("init", "next", "accept", "status", "export"):
        p = sub.add_parser(name)
        p.add_argument("directory", type=Path)
        if name == "init":
            p.add_argument("choices", type=Path)
            p.add_argument("--seed", required=True)
        if name == "accept":
            p.add_argument("request", type=Path)
            p.add_argument("response", type=Path)
            p.add_argument("--provider", required=True)
            p.add_argument("--model", required=True)
            p.add_argument("--synthetic", action="store_true")
        if name == "export":
            p.add_argument("table", type=Path)
    args = parser.parse_args()
    if args.cmd == "init":
        init(args.directory, decode(args.choices.read_bytes()), args.seed)
    elif args.cmd == "next":
        import sys
        sys.stdout.buffer.write(next_request(args.directory))
    elif args.cmd == "accept":
        print(accept(args.directory, args.response.read_bytes(), args.request.read_bytes(),
                     args.provider, args.model, "synthetic" if args.synthetic else "operator_reported"))
    elif args.cmd == "status":
        _, prior, chain, _ = load(args.directory)
        print(json.dumps({"completed": list(prior), "receipt_sha256": chain,
                          "complete": len(prior) == len(STAGES)}, ensure_ascii=False))
    else:
        table = decode(args.table.read_bytes())
        print(encode(export_case(args.directory, table["players"], table["checks"])).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
