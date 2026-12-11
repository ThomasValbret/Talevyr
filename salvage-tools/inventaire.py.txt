#!/usr/bin/env python3
"""Inventaire des fichiers de code de tous les dossiers Talevyr*/talevyr* de /opt.

Exclusions (demande + .gitignore du projet) :
 - textes : .md .txt .log .rst .pdf .csv
 - binaires/donnees : .pyc .pyo .db .db-wal .db-shm .whl .tar .tgz .zip .png .jpg .svg .ico
 - environnements python : .venv venv env env-* env.* ; credentials.json ; .env* ; secrets
 - bruit git : .git __pycache__ .pytest_cache node_modules client/dist static/assets
"""
import hashlib
import json
import os
import sys

DOCS_EXT = {".md", ".txt", ".log", ".rst", ".pdf", ".csv", ".pem", ".key", ".env"}
DATA_EXT = {".pyc", ".pyo", ".db", ".whl", ".tar", ".tgz", ".zip", ".png", ".jpg",
            ".jpeg", ".svg", ".ico", ".gif", ".sqlite", ".pyd"}
CODE_EXT = {".py", ".pyw", ".pyi", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx",
            ".sh", ".bash", ".bat", ".cmd", ".ps1", ".html", ".htm", ".css",
            ".scss", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
            ".sql", ".c", ".h", ".cpp", ".hpp", ".rs", ".go", ".java", ".rb",
            ".php", ".lua", ".pl", ".service", ".properties"}
NO_EXT_FILES = {"dockerfile", "makefile", ".gitignore", ".gitattributes"}
EXCL_DIRS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
             ".mypy_cache", ".ruff_cache", "node_modules"}
EXCL_DIR_PREFIX = ("env-", "env.")
EXCL_FILES = {"credentials.json", ".envkeys", ".ds_store", "thumbs.db"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(site, root, out):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames
            if d.lower() not in EXCL_DIRS
            and not d.lower().startswith(EXCL_DIR_PREFIX)
        )
        for fn in sorted(filenames):
            base = fn.lower()
            stem, ext = os.path.splitext(fn)
            ext = ext.lower()
            if base in EXCL_FILES or base.endswith(".env") or base.startswith(".env"):
                continue
            if base in NO_EXT_FILES:
                pass
            elif ext in DOCS_EXT or ext in DATA_EXT:
                continue
            elif ext not in CODE_EXT:
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            try:
                st = os.stat(full)
                out.write(json.dumps({
                    "site": site, "rel": rel, "size": st.st_size,
                    "mtime": int(st.st_mtime), "sha": sha256(full),
                }) + "\n")
            except OSError as e:
                out.write(json.dumps({"site": site, "rel": rel,
                                      "erreur": str(e)}) + "\n")


def main():
    racine = "/opt"
    out = open("/opt/différence/donnees/inventaire.jsonl", "w", encoding="utf-8")
    sites = []
    for name in sorted(os.listdir(racine)):
        p = os.path.join(racine, name)
        if not os.path.isdir(p):
            continue
        if not (name.startswith("Talevyr") or name.startswith("talevyr")):
            continue
        if name in ("talevyr-beta-env",):  # environnement python pur
            continue
        if name in ("talevyr-releases",):
            for sub in sorted(os.listdir(p)):
                sp = os.path.join(p, sub)
                if os.path.isdir(sp):
                    sites.append((f"{name}/{sub}", sp))
            continue
        marker = os.path.isfile(os.path.join(p, "AUDIT_JDR_TABLE_VIVANTE_v273.md"))
        sous = sorted(
            sub for sub in os.listdir(p)
            if os.path.isdir(os.path.join(p, sub))
            and os.path.isfile(os.path.join(p, sub, "AUDIT_JDR_TABLE_VIVANTE_v273.md"))
        )
        if sous:
            for sub in sous:
                sites.append((f"{name}/{sub}", os.path.join(p, sub)))
        elif marker or name in ("talevyr-operations",):
            sites.append((name, p))
    n = 0
    for site, root in sites:
        try:
            scan(site, root, out)
        except Exception as e:  # site inexploré : trace, jamais silencieux
            out.write(json.dumps({"__erreur_site__": site, "erreur": str(e)}) + "\n")
        n += 1
    out.close()
    print(json.dumps({"sites": sites and [s[0] for s in sites], "nb_sites": n}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
