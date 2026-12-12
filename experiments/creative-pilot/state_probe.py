"""Pure state transitions for translated rules. Never a ruleset generator."""
import argparse
import json
from pathlib import Path
from copy import deepcopy

from rule_probe import ARITY, Unsupported, MAX_DEPTH, MAX_NODES
from rule_probe import scalar, integer, boolean, name, evidence, verify_source
from rule_probe import evaluate as scalar_evaluate
from run_pilot import require, digest, decode, encode

OPS = {**ARITY, "get": (2, 2), "has": (2, 2), "put": (3, 3),
       "keys": (1, 1), "values": (1, 1), "array": (0, 64),
       "sum": (1, 1), "min_of": (1, 1), "max_of": (1, 1),
       "length": (1, 1), "contains": (2, 2), "same": (2, 2),
       "all_int": (1, 1)}
MAX_VALUE_NODES = 4096
MAX_STEPS = 128
MAX_CASES = 256


def check_value(value, count=None, depth=0):
    if count is None:
        count = [0]
    count[0] += 1
    require(count[0] <= MAX_VALUE_NODES and depth <= MAX_DEPTH,
            "state value exceeds probe bound")
    if type(value) is dict:
        for k, child in value.items():
            key(k)
            check_value(child, count, depth + 1)
    elif type(value) is list:
        for child in value:
            check_value(child, count, depth + 1)
    else:
        scalar(value)
    return value


def record(value):
    require(type(value) is dict, "record required")
    return value


def array(value):
    require(type(value) is list, "array required")
    return value


def key(value):
    require(type(value) is str and bool(value), "record key required")
    return value


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    if type(a) is list:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def check_expr(expr, visible, budget, depth=0):
    budget[0] += 1
    require(budget[0] <= MAX_NODES and depth <= MAX_DEPTH,
            "expression exceeds probe bound")
    if type(expr) is not list:
        check_value(expr)
        return
    require(expr and type(expr[0]) is str, "operator required")
    op, args = expr[0], expr[1:]
    if op not in OPS:
        raise Unsupported("unsupported operator: " + op)
    low, high = OPS[op]
    require(low <= len(args) <= high, "wrong arity: " + op)
    if op == "var":
        require(name(args[0]) in visible, "unknown or forward binding")
    else:
        for arg in args:
            check_expr(arg, visible, budget, depth + 1)


def evaluate(expr, env):
    if type(expr) is not list:
        return deepcopy(expr)
    op, args = expr[0], expr[1:]
    if op == "var":
        return env[args[0]]
    if op == "if":
        return evaluate(args[1] if boolean(evaluate(args[0], env)) else args[2], env)
    if op == "and":
        return all(boolean(evaluate(x, env)) for x in args)
    if op == "or":
        return any(boolean(evaluate(x, env)) for x in args)
    values = [evaluate(x, env) for x in args]
    if op == "get":
        return record(values[0])[key(values[1])]
    if op == "has":
        return key(values[1]) in record(values[0])
    if op == "put":
        result = dict(record(values[0]))
        result[key(values[1])] = values[2]
        return check_value(result)
    if op == "keys":
        return sorted(record(values[0]))
    if op == "values":
        r = record(values[0])
        return [r[k] for k in sorted(r)]
    if op == "array":
        return check_value(values)
    if op == "length":
        require(type(values[0]) in (list, dict), "array or record required")
        return len(values[0])
    if op == "contains":
        return any(same(x, values[1]) for x in array(values[0]))
    if op == "same":
        return same(values[0], values[1])
    if op == "all_int":
        return all(type(x) is int for x in array(values[0]))
    if op in ("sum", "min_of", "max_of"):
        nums = [integer(x) for x in array(values[0])]
        if op == "sum":
            return integer(sum(nums))
        require(bool(nums), "nonempty array required")
        return min(nums) if op == "min_of" else max(nums)
    return scalar_evaluate([op, *[scalar(x) for x in values]], {})


def compile_transition(source, program):
    verify_source(source, program)
    source_text = source.decode("utf-8")
    require(type(program["scope"]) is str and program["scope"].strip(), "scope required")
    actions = record(program["actions"])
    require(0 < len(actions) <= MAX_STEPS, "action count outside probe bound")
    budget = [0]
    for ident, action in actions.items():
        key(ident)
        visible = {"state", "args"}
        steps = array(action["steps"])
        require(0 < len(steps) <= MAX_STEPS, "step count outside probe bound")
        for step in steps:
            evidence(source_text, step["evidence"])
            check_expr(step["expr"], visible, budget)
            kind = step["kind"]
            if kind == "let":
                n = name(step["name"])
                require(n not in visible, "duplicate binding")
                visible.add(n)
            elif kind == "guard":
                require(type(step["reason"]) is str and step["reason"].strip(), "guard reason required")
            elif kind != "state":
                raise Unsupported("unsupported step: " + str(kind))
        require(any(s["kind"] == "state" for s in steps), "transition has no state output")
    for item in array(program["untranslated"]):
        evidence(source_text, item["evidence"])
        require(type(item["reason"]) is str and item["reason"].strip(), "omission reason required")
    return program


def execute(program, action_id, state, args):
    # Call only after compilation. All writes are provisional local copies.
    original = deepcopy(record(check_value(state)))
    env = {"state": deepcopy(original), "args": deepcopy(record(check_value(args)))}
    try:
        for step in program["actions"][action_id]["steps"]:
            value = check_value(evaluate(step["expr"], env))
            if step["kind"] == "guard":
                if not boolean(value):
                    return {"status": "refused", "state": original, "reason": step["reason"]}
            elif step["kind"] == "let":
                env[step["name"]] = value
            elif step["kind"] == "state":
                env["state"] = record(value)
        return {"status": "applied", "state": deepcopy(env["state"])}
    except (ValueError, KeyError, TypeError) as exc:
        return {"status": "execution_error", "state": original, "reason": str(exc)}


def qualify(source, program, oracle):
    report = {
        "source_sha256": digest(source),
        "program_sha256": digest(encode(program)),
        "oracle_sha256": digest(encode(oracle)),
        "semantic_equivalence": "not_established",
        "canonical_acceptance": "not_performed",
        "coverage": "selected_transitions_only",
        "results": [],
    }
    try:
        compile_transition(source, program)
        verify_source(source, oracle)
        require(oracle["scope"] == program["scope"], "scope mismatch")
        require(type(oracle["origin"]) is str and oracle["origin"].strip(), "oracle origin required")
        cases = array(oracle["cases"])
        require(0 < len(cases) <= MAX_CASES, "case count outside probe bound")
        seen = set()
        for case in cases:
            ident = name(case["id"])
            require(ident not in seen, "duplicate case id")
            seen.add(ident)
            evidence(source.decode("utf-8"), case["evidence"])
            require(case["action"] in program["actions"], "unknown action")
            record(check_value(case["state"]))
            record(check_value(case["args"]))
            expected = record(case["expected"])
            require(set(expected) == {"status", "state"}, "expected status and complete state required")
            require(expected["status"] in ("applied", "refused"), "expected status unsupported")
            record(check_value(expected["state"]))
    except Unsupported as exc:
        return {**report, "status": "unsupported", "reason": str(exc)}
    except (ValueError, KeyError, TypeError) as exc:
        return {**report, "status": "invalid_probe", "reason": str(exc)}
    report.update(scope=program["scope"], untranslated=program["untranslated"],
                  oracle_origin=oracle["origin"], case_count=len(cases))
    for case in cases:
        actual = execute(program, case["action"], case["state"], case["args"])
        observed = {k: actual[k] for k in ("status", "state")}
        report["results"].append({"id": case["id"], "evidence": case["evidence"],
                                  "expected": case["expected"], "actual": actual,
                                  "passed": same(observed, case["expected"])})
    report["status"] = ("probes_passed" if all(x["passed"] for x in report["results"])
                        else "counterexample")
    return report


def translation_prompt(source, scope):
    return "\n".join((
        "Traduis après création libre, sans imposer de règles à l'auteur. "
        "Ne choisis aucun seuil, effet, prérequis, ordre ou plafond absent de la source.",
        "Périmètre: " + scope,
        "SOURCE SHA256: " + digest(source),
        "SOURCE (document): " + json.dumps(source.decode("utf-8"), ensure_ascii=False),
        "JSON: source_sha256, scope, actions (objet de noms libres vers objets steps), "
        "untranslated (liste d'objets evidence et reason). Une étape est un objet kind, expr, evidence, "
        "plus name pour let ou reason pour guard. Chaque evidence cite exactement la source.",
        "Variables initiales state et args, objets de données libres. let lie une valeur, "
        "guard exige un booléen (faux refuse toute la transition), state remplace le record courant. "
        "Aucune mutation implicite. Le banc ne connaît ni métier, ni classe, ni vie, ni inventaire par défaut.",
        "Expressions: scalaires, objets littéraux de données, [op, argument, ...]. "
        "var lit une variable; array construit une liste; get, has et put opèrent sur un record; "
        "put renvoie une copie; keys triées et values dans le même ordre; "
        "sum/min_of/max_of portent sur un tableau entier; all_int teste les types; "
        "same compare des valeurs JSON sans coercition. contains teste l'appartenance à un tableau. "
        "Opérateurs et arités: " + json.dumps(OPS),
        "Les choix et dés sont des entrées observées. Un mécanisme non représentable "
        "reste dans untranslated: limite du banc, pas invalidité du jeu.",
        "",
    ))


def oracle_prompt(source, scope, interface):
    return "\n".join((
        "Vérificateur indépendant: déduis les transitions attendues des règles source, "
        "sans voir le programme du traducteur. Ne tranche pas les ambiguïtés de l'auteur.",
        "Périmètre: " + scope,
        "Interface (actions, états et arguments; pas de formule traduite): " + interface,
        "SOURCE SHA256: " + digest(source),
        "SOURCE (document): " + json.dumps(source.decode("utf-8"), ensure_ascii=False),
        "JSON: source_sha256, scope, origin, cases. Chaque cas comporte id, action, state, args, "
        "expected (status applied/refused et state complet après transition), evidence (citation exacte). "
        "Exerce les limites et prérequis lorsqu'ils existent. Ne prétends pas avoir exécuté le banc.",
        "",
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for command in ("translate-prompt", "oracle-prompt", "check"):
        p = sub.add_parser(command)
        p.add_argument("source", type=Path)
        if command != "check":
            p.add_argument("--scope", required=True)
        if command == "oracle-prompt":
            p.add_argument("--interface", required=True)
        if command == "check":
            p.add_argument("program", type=Path)
            p.add_argument("oracle", type=Path)
    args = parser.parse_args()
    source = args.source.read_bytes()
    if args.cmd == "translate-prompt":
        print(translation_prompt(source, args.scope), end="")
    elif args.cmd == "oracle-prompt":
        print(oracle_prompt(source, args.scope, args.interface), end="")
    else:
        result = qualify(source, decode(args.program.read_bytes()), decode(args.oracle.read_bytes()))
        print(encode(result).decode("utf-8"), end="")
        if result["status"] != "probes_passed":
            raise SystemExit(1)


if __name__ == "__main__":
    main()
