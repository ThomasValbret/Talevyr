"""Durable, metadata-only cost batches for Talevyr QA provider recipes.

Each provider attempt is appended and fsynced before a run batch can be sent.
The same run_id and event attempt_id are reused on every delivery retry.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


PROJECT = "talevyr"
DEFAULT_SPOOL = Path.home() / ".local" / "state" / "talevyr" / "qa-cost-outbox"
DEFAULT_QUEUE = Path(os.environ.get("CHIASME_AI_COST_QUEUE_PATH", "/var/lib/talevyr/ai_cost_queue.jsonl"))
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
_SECRET_TEXT = re.compile(r"(?i)(sk-(?:proj-)?[A-Za-z0-9_-]{12,}|Bearer\s+\S+|(?:openai[_-]?)?api[_-]?key\s*[:=]\s*(?:Bearer\s+)?\S+|(?:chiasme[_-]?)?write[_-]?token\s*[:=]\s*\S+|(?:join|manager|host|player)[_-]?(?:code|token)\s*[:=]\s*\S+)")


def _clean_text(value: Any, limit: int) -> str:
    return _SECRET_TEXT.sub("[redacted]", str(value or ""))[:limit]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _safe_id(value: str, field: str) -> str:
    value = str(value or "").strip()
    if not _SAFE_ID.fullmatch(value) or ".." in value or _SECRET_TEXT.search(value):
        raise ValueError(f"invalid {field}")
    return value


def _usage(provider_usage: Any) -> dict[str, int] | None:
    if not isinstance(provider_usage, dict):
        return None
    details_in = provider_usage.get("prompt_tokens_details")
    details_out = provider_usage.get("completion_tokens_details")
    details_in = details_in if isinstance(details_in, dict) else {}
    details_out = details_out if isinstance(details_out, dict) else {}
    input_tokens = provider_usage.get("prompt_tokens", provider_usage.get("input_tokens"))
    output_tokens = provider_usage.get("completion_tokens", provider_usage.get("output_tokens"))
    if input_tokens is None and output_tokens is None:
        input_tokens = provider_usage.get("prompt_eval_count")
        output_tokens = provider_usage.get("eval_count")
    if input_tokens is None and output_tokens is None:
        return None

    def integer(value: Any) -> int:
        try:
            return max(0, int(value or 0))
        except (TypeError, ValueError):
            return 0

    return {
        "input_tokens": integer(input_tokens),
        "cached_input_tokens": integer(details_in.get("cached_tokens", provider_usage.get("cached_input_tokens"))),
        "cache_write_input_tokens": integer(details_in.get("cache_write_tokens", provider_usage.get("cache_write_input_tokens"))),
        "output_tokens": integer(output_tokens),
        "reasoning_tokens": integer(details_out.get("reasoning_tokens", provider_usage.get("reasoning_tokens"))),
    }


def make_attempt_event(
    *, project: str, runner_id: str, run_id: str, attempt_id: str,
    scenario: str, role: str, step_id: str, provider: str, model: str,
    mode: str, status: str, provider_request_id: str | None,
    usage: Any, occurred_at: str | None = None, custom_id: str | None = None,
    content: dict[str, Any] | None = None,
    financial_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a whitelisted attempt record; optional prompt/response are separate."""
    event = {
        "schema_version": 1,
        "project": str(project or PROJECT).lower()[:120],
        "runner_id": _safe_id(runner_id, "runner_id"),
        "run_id": _safe_id(run_id, "run_id"),
        "attempt_id": _safe_id(attempt_id, "attempt_id"),
        "occurred_at": str(occurred_at or _utc_now()),
        "scenario": _clean_text(scenario or "unspecified", 180),
        "role": _clean_text(role or "unknown", 80),
        "step_id": _safe_id(step_id, "step_id"),
        "provider": _clean_text(provider or "unknown", 80),
        "model": _clean_text(model or "unknown", 160),
        "mode": _clean_text(mode or "unknown", 80),
        "status": _clean_text(status or "unknown", 80),
        "provider_request_id": _clean_text(provider_request_id, 200) if provider_request_id else None,
        "custom_id": _clean_text(custom_id, 200) if custom_id else None,
        "usage": _usage(usage),
    }
    if isinstance(financial_meta, dict):
        # Financial linkage only: do not accept arbitrary narrative metadata.
        identifiers = {'owner_user_id','space_id','party_id','branch_id','grant_id','credential_id'}
        safe_finance = {}
        for key in identifiers:
            value = financial_meta.get(key)
            if isinstance(value,str) and re.fullmatch(r'[a-f0-9-]{36}',value):
                safe_finance[key] = value
        for key in ('estimated_nusd','reservation_nusd'):
            value = financial_meta.get(key)
            if isinstance(value,int) and not isinstance(value,bool) and value >= 0:
                safe_finance[key] = value
        if financial_meta.get('currency') == 'USD':safe_finance['currency']='USD'
        if re.fullmatch(r'\d{4}-\d{2}-\d{2}',str(financial_meta.get('pricing_date',''))):safe_finance['pricing_date']=financial_meta['pricing_date']
        if financial_meta.get('requested_mode') in ('flex','default'):safe_finance['requested_mode']=financial_meta['requested_mode']
        if isinstance(financial_meta.get('simulation'),bool):safe_finance['simulation']=financial_meta['simulation']
        for key in ('source_run_hash','command_hash','source_step_hash'):
            if re.fullmatch(r'[a-f0-9]{64}',str(financial_meta.get(key,''))):safe_finance[key]=financial_meta[key]
        event['financial_meta']=safe_finance
    if isinstance(content, dict):
        prompt = "\n\n".join(_clean_text(content.get(key), 131072) for key in ("system_prompt", "user_prompt") if content.get(key))
        if prompt:
            event["prompt"] = prompt
        if content.get("response"):
            event["response"] = _clean_text(content.get("response"), 262144)
        event["content_truncated"] = any(len(str(content.get(key) or "")) > 131072 for key in ("system_prompt", "user_prompt")) or len(str(content.get("response") or "")) > 262144
    return event


def _atomic_write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def _to_chiasme_batch(batch: dict[str, Any]) -> dict[str, Any]:
    attempts = []
    for event in batch.get("events") or []:
        usage = event.get("usage")
        row = {
            "attempt_id": event["attempt_id"], "scenario": event.get("scenario", batch.get("scenario", "unspecified")),
            "role": event.get("role", "unknown"), "step_id": event.get("step_id", "step-unknown"),
            "step_label": event.get("step_id", "step-unknown"), "provider": event.get("provider", "unknown"),
            "model": event.get("model", "unknown"), "mode": event.get("mode", "unknown"),
            "status": event.get("status", "unknown"), "request_id": event.get("provider_request_id"),
            "custom_id": event.get("custom_id"), "meta": {"content_truncated": bool(event.get("content_truncated"))},
        }
        if isinstance(event.get("financial_meta"),dict):
            row["meta"]["finance"] = event["financial_meta"]
        if event.get("occurred_at"):
            row["meta"]["recorded_at_utc"] = event["occurred_at"]
        if usage is None:
            row["usage_unknown"] = True
        else:
            row.update({"prompt_tokens": usage.get("input_tokens", 0), "completion_tokens": usage.get("output_tokens", 0)})
            row["meta"].update({"cached_input_tokens": usage.get("cached_input_tokens", 0), "cache_write_input_tokens": usage.get("cache_write_input_tokens", 0), "reasoning_tokens": usage.get("reasoning_tokens", 0)})
        for key in ("prompt", "response"):
            if event.get(key):
                row[key] = event[key]
        attempts.append(row)
    return {
        "schema_version": "2", "project_id": str(batch.get("project", PROJECT)).lower(),
        "run_id": batch["run_id"], "runner": batch.get("runner_id", "talevyr-qa"),
        "server": os.environ.get("CHIASME_AI_COST_SERVER_ID", "unknown-server"),
        "status": "incomplete" if batch.get("incomplete") else "complete",
        "report_markdown": (batch.get("report") or {}).get("content", ""), "attempts": attempts,
        "isolation_marker": "", "meta": {"source": "talevyr-qa"},
    }


class JsonlQueue:
    """Durable one-line-per-run queue compatible with Chiasme's lot 2 runner."""
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.chmod(self.path.parent, 0o700)
        except OSError:
            pass
        self.path.touch(mode=0o600, exist_ok=True)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass

    def _rows(self) -> list[dict[str, Any]]:
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def enqueue(self, payload: dict[str, Any]) -> None:
        if payload.get("schema_version") != "2" or not payload.get("project_id") or not payload.get("run_id"):
            raise ValueError("invalid Chiasme run_batch")
        with _file_lock(self.path.with_suffix(self.path.suffix + ".lock")):
            rows = self._rows()
            prior = next((row for row in rows if row.get("project_id") == payload["project_id"] and row.get("run_id") == payload["run_id"]), None)
            if prior is not None:
                if prior != payload:
                    raise ValueError("run_id already queued with different content")
                return
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(self.path, 0o600)

    def flush(self, *, project: str, endpoint: str, write_token: str, run_id: str | None = None,
              sender: Callable[[str, dict[str, str], bytes], tuple[int, bytes]] | None = None) -> dict[str, Any]:
        project = str(project).lower()
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.fragment:
            return {"sent_run_ids": [], "reason": "missing_or_non_https_endpoint"}
        if not write_token:
            return {"sent_run_ids": [], "reason": "missing_write_token"}
        sent, receipts, failed, remaining = [], {}, None, []
        with _file_lock(self.path.with_suffix(self.path.suffix + ".lock")):
            rows = self._rows()
            for row in rows:
                if str(row.get("project_id", "")).lower() != project or (run_id is not None and row.get("run_id") != run_id):
                    remaining.append(row)
                    continue
                body = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
                headers = {"Authorization": f"Bearer {write_token}", "Content-Type": "application/json", "Idempotency-Key": f"{project}:{row['run_id']}"}
                try:
                    status, response = (sender or _https_post)(endpoint, headers, body)
                    ack = json.loads(response.decode("utf-8"))
                    valid = (200 <= int(status) < 300 and isinstance(ack, dict) and ack.get("ok") is True and ack.get("kind") == "run_batch" and ack.get("run_id") == row.get("run_id"))
                    if not valid:
                        failed = "acknowledgement_missing_or_invalid"
                        remaining.append(row)
                    else:
                        sent.append(row["run_id"])
                        receipts[row["run_id"]] = {
                            "report_url": ack.get("report_url"),
                            "duplicated": bool(ack.get("duplicated")),
                            "attempts": [
                                {key: attempt.get(key) for key in ("attempt_id", "report_step_url", "io_page_url") if attempt.get(key)}
                                for attempt in ack.get("attempts", []) if isinstance(attempt, dict)
                            ],
                        }
                except Exception as exc:
                    failed = type(exc).__name__
                    remaining.append(row)
            tmp = self.path.with_name(f".{self.path.name}.tmp")
            with tmp.open("w", encoding="utf-8") as stream:
                for row in remaining:
                    stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(tmp, 0o600)
            os.replace(tmp, self.path)
        return {"sent_run_ids": sent, "receipts": receipts, "reason": failed}


class CostRun:
    """One durable Chiasme batch. It is retained until an explicit ACK."""

    def __init__(self, *, run_id: str, runner_id: str, scenario: str, project: str = PROJECT, spool: Path | str | None = None):
        self.run_id = _safe_id(run_id, "run_id")
        self.runner_id = _safe_id(runner_id, "runner_id")
        self.scenario = str(scenario or "unspecified")[:180]
        self.project = _safe_id(str(project or PROJECT).lower(), "project")
        explicit_spool = spool is not None or bool(os.environ.get("CHIASME_AI_COST_SPOOL") or os.environ.get("CHIASME_COSTS_SPOOL"))
        self.spool = Path(spool or os.environ.get("CHIASME_AI_COST_SPOOL") or os.environ.get("CHIASME_COSTS_SPOOL") or DEFAULT_SPOOL)
        self.queue_path = Path(os.environ.get("CHIASME_AI_COST_QUEUE_PATH", str(self.spool / "ai_cost_queue.jsonl" if explicit_spool else DEFAULT_QUEUE)))
        self.step_id: str | None = None
        self.path = self.spool / f"{self.project}.{self.run_id}.pending.json"
        self.acked_path = self.spool / f"{self.project}.{self.run_id}.acked.json"
        self.already_acked = self.acked_path.exists()
        if self.already_acked:
            return
        if self.path.exists():
            current = self._read()
            if current.get("run_id") != self.run_id or current.get("project") != self.project:
                raise ValueError("outbox identity mismatch")
        else:
            _atomic_write(self.path, {
                "schema_version": 1,
                "project": self.project,
                "runner_id": self.runner_id,
                "run_id": self.run_id,
                "scenario": self.scenario,
                "created_at": _utc_now(),
                "report": None,
                "incomplete": True,
                "events": [],
            })

    def _read(self) -> dict[str, Any]:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def with_step(self, step_id: str) -> "CostRun":
        self.step_id = _safe_id(step_id, "step_id")
        return self

    def record_attempt(self, **metadata: Any) -> dict[str, Any]:
        event = make_attempt_event(
            project=self.project, runner_id=self.runner_id, run_id=self.run_id,
            attempt_id=metadata.get("attempt_id") or os.urandom(16).hex(),
            scenario=metadata.get("scenario") or self.scenario,
            role=metadata.get("role", "unknown"), step_id=metadata.get("step_id") or self.step_id or "step-unknown",
            provider=metadata.get("provider", "unknown"), model=metadata.get("model", "unknown"),
            mode=metadata.get("mode", "unknown"), status=metadata.get("status", "unknown"),
            provider_request_id=metadata.get("provider_request_id"), usage=metadata.get("usage"),
            occurred_at=metadata.get("occurred_at"), custom_id=metadata.get("custom_id"),
            content=metadata.get("content") if isinstance(metadata.get("content"), dict) else None,
            financial_meta=metadata.get("financial_meta") if isinstance(metadata.get("financial_meta"), dict) else None,
        )
        with _file_lock(self.path.with_suffix(self.path.suffix + ".lock")):
            if self.acked_path.exists():
                raise RuntimeError("run was already acknowledged")
            batch = self._read()
            if batch.get("report") is not None:
                raise RuntimeError("cannot add attempts after run finalization")
            events = batch.setdefault("events", [])
            prior = next((row for row in events if row.get("attempt_id") == event["attempt_id"]), None)
            if prior is None:
                events.append(event)
            elif prior != event:
                raise ValueError("attempt_id already exists with different event data")
            _atomic_write(self.path, batch)
        return event

    def finalize(self, report_markdown: str, *, incomplete: bool = False) -> None:
        with _file_lock(self.path.with_suffix(self.path.suffix + ".lock")):
            if self.acked_path.exists():
                return
            batch = self._read()
            # The report is allowed only as the requested private report attachment;
            # redact common credentials/capabilities before the file is persisted.
            clean_report = _clean_text(report_markdown, 4_000_000)
            if batch.get("report") is not None:
                if batch.get("report") != {"format": "markdown", "content": clean_report} or bool(batch.get("incomplete")) != bool(incomplete):
                    raise ValueError("run already finalized with different report data")
                return
            batch["report"] = {"format": "markdown", "content": clean_report}
            batch["incomplete"] = bool(incomplete)
            batch["finalized_at"] = _utc_now()
            _atomic_write(self.path, batch)

    def flush(self, *, endpoint: str | None = None, write_token: str | None = None,
              sender: Callable[[str, dict[str, str], bytes], tuple[int, bytes]] | None = None) -> dict[str, Any]:
        if self.already_acked or self.acked_path.exists():
            self.path.unlink(missing_ok=True)
            return {"sent": True, "run_id": self.run_id, "already_acknowledged": True, "queued": False}
        endpoint = str(endpoint if endpoint is not None else os.environ.get("CHIASME_AI_COST_INGEST_URL") or os.environ.get("CHIASME_COSTS_ENDPOINT", "")).strip()
        write_token = str(write_token if write_token is not None else os.environ.get("CHIASME_AI_COST_WRITE_TOKEN") or os.environ.get("CHIASME_COSTS_WRITE_TOKEN", ""))
        parsed = urlparse(endpoint)
        if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password or parsed.fragment:
            return {"sent": False, "reason": "missing_or_non_https_endpoint", "queued": True}
        if not write_token:
            return {"sent": False, "reason": "missing_write_token", "queued": True}
        if not self.path.exists():
            return {"sent": False, "reason": "pending_batch_missing", "queued": False}
        batch = self._read()
        if not isinstance(batch.get("report"), dict):
            return {"sent": False, "reason": "run_not_finalized", "queued": True}
        payload = _to_chiasme_batch(batch)
        queue = JsonlQueue(self.queue_path)
        try:
            queue.enqueue(payload)
        except Exception as exc:
            return {"sent": False, "reason": type(exc).__name__, "queued": True}
        result = queue.flush(project=self.project, run_id=self.run_id, endpoint=endpoint, write_token=write_token, sender=sender)
        if not result.get("sent_run_ids") or self.run_id not in result["sent_run_ids"]:
            return {"sent": False, "reason": result.get("reason", "not_acknowledged"), "queued": True}
        ack_note = {
            "schema_version": 1,
            "project": self.project,
            "run_id": self.run_id,
            "report_url": (result.get("receipts", {}).get(self.run_id) or {}).get("report_url"),
            "attempts": (result.get("receipts", {}).get(self.run_id) or {}).get("attempts", []),
            "acknowledged_at": _utc_now(),
        }
        _atomic_write(self.acked_path, ack_note)
        self.path.unlink(missing_ok=True)
        receipt = result.get("receipts", {}).get(self.run_id) or {}
        return {"sent": True, "run_id": self.run_id, "events": len(batch.get("events") or []), "queued": False, "duplicated": receipt.get("duplicated", False), "report_url": receipt.get("report_url"), "attempts": receipt.get("attempts", [])}

    def _acknowledged(self, response: bytes) -> bool:
        try:
            ack = json.loads(response.decode("utf-8"))
        except Exception:
            return False
        if not isinstance(ack, dict):
            return False
        return ack.get("ok") is True and ack.get("kind") == "run_batch" and ack.get("run_id") == self.run_id


def _https_post(endpoint: str, headers: dict[str, str], body: bytes) -> tuple[int, bytes]:
    request = Request(endpoint, data=body, headers=headers, method="POST")
    class _NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, response_headers, new_url):
            return None
    with build_opener(_NoRedirect).open(request, timeout=15) as response:
        return int(response.status), response.read(65536)


@contextmanager
def _file_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.open("a+b") as stream:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        try:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        except ImportError:
            pass
        try:
            yield
        finally:
            try:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
            except ImportError:
                pass


def runner_run_from_environment(*, turn: int, role: str, scenario: str = "", step_id: str = "") -> CostRun | None:
    """Return a run only when a recipe runner explicitly enabled the emitter."""
    if os.environ.get("CHIASME_COSTS_RUNNER") != "1":
        return None
    run_id = os.environ.get("CHIASME_COSTS_RUN_ID", "").strip()
    runner_id = os.environ.get("CHIASME_COSTS_RUNNER_ID", "talevyr-qa").strip()
    if not run_id:
        return None
    scenario = scenario or os.environ.get("CHIASME_COSTS_SCENARIO", "") or "Talevyr live recipe"
    step_id = step_id or os.environ.get("CHIASME_COSTS_STEP_ID", "") or f"turn-{int(turn):04d}-{role}"
    return CostRun(run_id=run_id, runner_id=runner_id, scenario=scenario).with_step(step_id)


def record_provider_attempt_from_environment(*, turn: int, role: str, attempt_id: str,
                                             provider: str, model: str, mode: str,
                                             status: str, provider_request_id: str | None,
                                             usage: Any, scenario: str = "", step_id: str = "",
                                             content: dict[str, Any] | None = None,
                                             custom_id: str | None = None) -> dict[str, Any] | None:
    """Persist one attempt only inside an explicitly enabled QA runner process."""
    run = runner_run_from_environment(turn=turn, role=role, scenario=scenario, step_id=step_id)
    if run is None:
        return None
    return run.record_attempt(
        attempt_id=attempt_id, role=role, provider=provider, model=model,
        mode=mode, status=status, provider_request_id=provider_request_id, usage=usage,
        content=content, custom_id=custom_id,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Finalize and flush a persisted Chiasme QA cost batch")
    parser.add_argument("--flush-pending", action="store_true", help="flush all previously finalized pending batches")
    parser.add_argument("--run-id")
    parser.add_argument("--runner-id", default="talevyr-qa")
    parser.add_argument("--scenario", default="Talevyr QA recipe")
    parser.add_argument("--project", default=PROJECT)
    parser.add_argument("--spool", default=None)
    parser.add_argument("--report", help="path to the expurgated Markdown report")
    parser.add_argument("--incomplete", action="store_true", help="mark a recipe interrupted before completion")
    args = parser.parse_args(argv)
    if args.flush_pending:
        spool = Path(args.spool or os.environ.get("CHIASME_COSTS_SPOOL") or DEFAULT_SPOOL)
        paths = sorted(spool.glob("*.pending.json"))
        results = []
        for path in paths:
            try:
                batch = json.loads(path.read_text(encoding="utf-8"))
                run = CostRun(run_id=batch["run_id"], runner_id=batch["runner_id"], scenario=batch.get("scenario", "unspecified"), project=batch["project"], spool=spool)
                results.append(run.flush())
            except Exception as exc:
                results.append({"sent": False, "reason": type(exc).__name__, "queued": True})
        print(json.dumps(results, ensure_ascii=False))
        return 0 if all(result.get("sent") for result in results) else 2
    if not args.run_id or not args.report:
        parser.error("--run-id et --report sont requis sans --flush-pending")
    run = CostRun(run_id=args.run_id, runner_id=args.runner_id, scenario=args.scenario, project=args.project, spool=args.spool)
    run.finalize(Path(args.report).read_text(encoding="utf-8"), incomplete=args.incomplete)
    result = run.flush()
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("sent") else 2


if __name__ == "__main__":
    raise SystemExit(main())
