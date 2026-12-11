#!/usr/bin/env python3
"""Read-only by default. Run in an authenticated clone of Talevyr."""
import argparse
import csv
import pathlib
import subprocess
import sys

BASE = "c663f620271bd5be85e4b4e2ac26eee49281eef0"
RECOVERY = "recovery/legacy-branches-20261211"
RECOVERY_ANCHOR = "ef3319d0fcc0e074276fd57351d2ee9c633dcbcb"
RETIRED_VPS = "salvage/vps-out-of-repo-20261124"
RETIRED_VPS_SHA = "2f5f5af9ca261c927e05b89479e63a5aeac50396"
REPO = "github.com/thomasvalbret/talevyr"

def git(*args, check=True):
    return subprocess.run(["git", *args], text=True, capture_output=True, check=check)

def ancestor(a, b):
    return git("merge-base", "--is-ancestor", a, b, check=False).returncode == 0

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Delete only audited, unchanged and preserved remote branches")
    args = parser.parse_args()
    remote = git("remote", "get-url", "--push", "origin").stdout.strip().lower().removesuffix(".git")
    if remote not in ("https://" + REPO, "git@" + REPO.replace("/", ":", 1), "ssh://git@" + REPO):
        # SSH form has colon after host, not after github.com/path.
        if remote != "git@github.com:thomasvalbret/talevyr":
            sys.exit("Origin push URL does not match Talevyr. No deletion.")
    with pathlib.Path(__file__).with_name("branch-audit.tsv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source, delimiter="\t"))
    def heads():
        return {ref.removeprefix("refs/heads/"): sha for sha, ref in
                (line.split("\t", 1) for line in git("ls-remote", "--heads", "origin").stdout.splitlines())}
    live = heads()
    if "main" not in live or RECOVERY not in live:
        sys.exit("Main or recovery branch missing. No deletion.")
    # Fetch only retained branches, not the retired VPS authentication files.
    git("fetch", "--no-tags", "origin",
        "+refs/heads/main:refs/remotes/talevyr-cleanup/main",
        "+refs/heads/" + RECOVERY + ":refs/remotes/talevyr-cleanup/" + RECOVERY)
    if not ancestor(BASE, live["main"]) or not ancestor(RECOVERY_ANCHOR, live[RECOVERY]):
        sys.exit("Main or recovery does not descend from audited baseline. No deletion.")
    allowed = []
    for row in rows:
        name, sha, decision = row["branch"], row["sha"], row["verdict"]
        if name not in live:
            print("ABSENT", name)
            continue
        if name in {"main", RECOVERY} or decision in {"keep", "hold_sensitive"}:
            print("KEEP", name, decision)
            continue
        if live[name] != sha:
            print("SKIP_CHANGED", name)
            continue
        if decision in {"merged_pr", "ancestor"} and not ancestor(sha, live["main"]):
            print("SKIP_UNREACHABLE", name)
            continue
        if decision == "recovery" and not ancestor(sha, live[RECOVERY]):
            print("SKIP_NOT_RECOVERED", name)
            continue
        if decision == "retired_vps" and (name != RETIRED_VPS or sha != RETIRED_VPS_SHA):
            print("SKIP_UNRECOGNIZED_VPS", name)
            continue
        if decision not in {"merged_pr", "ancestor", "recovery", "duplicate_content", "retired_vps"}:
            print("SKIP_UNKNOWN", name)
            continue
        allowed.append((name, sha))
        print("DELETE_CANDIDATE", name, sha)
    audited = {row["branch"] for row in rows} | {RECOVERY}
    for name in sorted(live.keys() - audited):
        print("KEEP_NEW", name)
    print(f"{len(allowed)} branches eligible; no action unless --apply.")
    if not args.apply or not allowed:
        return
    if heads() != live:
        sys.exit("Remote refs changed since review; rerun dry run. No deletion.")
    leases = ["--force-with-lease=refs/heads/" + n + ":" + s for n, s in allowed]
    deletions = [":refs/heads/" + n for n, _ in allowed]
    result = git("push", "--atomic", *leases, "origin", *deletions, check=False)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        sys.exit("Atomic deletion refused.")
    remaining = heads()
    unresolved = [n for n, _ in allowed if n in remaining]
    if unresolved:
        sys.exit("Remote verification failed for " + ", ".join(unresolved))
    print("Verified removed:", len(allowed))
    print("Remaining:", ", ".join(sorted(remaining)))

if __name__ == "__main__":
    main()
