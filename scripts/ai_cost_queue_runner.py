#!/usr/bin/env python3
"""Queue and flush Chiasme schema-v2 recipe batches for Talevyr."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa.cost_telemetry import DEFAULT_QUEUE, JsonlQueue


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    enqueue = commands.add_parser("enqueue-batch")
    enqueue.add_argument("--project", required=True)
    enqueue.add_argument("--file", required=True)
    flush = commands.add_parser("flush")
    flush.add_argument("--project", required=True)
    args = parser.parse_args(argv)
    if args.project.lower() not in {"talevyr", "nimagent", "nimagnet"}:
        parser.error("unsupported project")
    queue = JsonlQueue(os.environ.get("CHIASME_AI_COST_QUEUE_PATH", str(DEFAULT_QUEUE)))
    if args.command == "enqueue-batch":
        payload = json.loads(Path(args.file).read_text(encoding="utf-8"))
        if str(payload.get("project_id", "")).lower() != args.project.lower():
            parser.error("batch project_id does not match --project")
        queue.enqueue(payload)
        print(json.dumps({"queued": True, "project_id": args.project.lower(), "run_id": payload.get("run_id")}))
        return 0
    endpoint = os.environ.get("CHIASME_AI_COST_INGEST_URL", "")
    token = os.environ.get("CHIASME_AI_COST_WRITE_TOKEN", "")
    result = queue.flush(project=args.project.lower(), endpoint=endpoint, write_token=token)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("sent_run_ids") else 2


if __name__ == "__main__":
    raise SystemExit(main())
