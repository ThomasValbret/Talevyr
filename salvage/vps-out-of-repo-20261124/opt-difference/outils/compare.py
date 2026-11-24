#!/usr/bin/env python3
"""Comparaison des exemplaires de chaque fichier de code entre sites Talevyr*.

Regles de selection (demande) :
 - groupe = meme chemin relatif present dans >= 2 sites ;
 - exemplaires = les 2 plus recents d'abord, puis (si > 2 exemplaires) le ou les
   2 plus lourds ; si ces derniers sont les memes fichiers que les recents,
   on prend les 2 plus legers a la place des plus lourds ; plafond 4.
Comparaison sans lecture : taille, mtime, sha256 ; pour les differences, un
resume ligne +/- est calcule localement (difflib) sans transiter dans un LLM.
"""
import difflib
import json
import os
import shutil
import sys

INVENTAIRE = "/opt/différence/donnees/inventaire.jsonl"
TRACES = "/opt/différence/donnees/traces.jsonl"
COPIES = "/opt/différence/code-absent-de-talevyr"
REFERENCE = "Talevyr"
PLAFOND = 4
MAX_DIFF_OCTETS = 4_000_000


def charge():
    groupes = {}
    with open(INVENTAIRE, encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            if "erreur" in e or "__erreur_site__" in e:
                continue
            groupes.setdefault(e["rel"], []).append(e)
    return groupes


def selection(copies):
    """2 plus recents, puis les 2 plus lourds non deja pris (sinon 2 plus legers)."""
    ordre_recent = sorted(copies, key=lambda e: (-e["mtime"], -e["size"]))
    recents = []
    for e in ordre_recent:
        if e not in recents:
            recents.append(e)
        if len(recents) == 2:
            break
    retenus = list(recents)
    if len(copies) > 2 and len(retenus) < PLAFOND:
        lourds = sorted(copies, key=lambda e: (-e["size"], -e["mtime"]))
        ajoutes = 0
        for e in lourds:
            if e not in retenus:
                retenus.append(e)
                ajoutes += 1
                if ajoutes == 2 or len(retenus) == PLAFOND:
                    break
        if ajoutes == 0:  # les plus lourds sont deja les recents -> 2 plus legers
            legers = sorted(copies, key=lambda e: (e["size"], e["mtime"]))
            ajoutes = 0
            for e in legers:
                if e not in retenus:
                    retenus.append(e)
                    ajoutes += 1
                    if ajoutes == 2 or len(retenus) == PLAFOND:
                        break
    return retenus


def resume_lignes(a, b):
    """Compte +/- et quelques lignes marquantes, sans exceder le contexte."""
    if a["size"] > MAX_DIFF_OCTETS or b["size"] > MAX_DIFF_OCTETS:
        return "fichiers trop volumineux pour differenciation ligne a ligne"
    try:
        la = open(a["_full"], "r", encoding="utf-8", errors="replace").read().splitlines()
        lb = open(b["_full"], "r", encoding="utf-8", errors="replace").read().splitlines()
    except OSError as e:
        return f"lecture impossible ({e})"
    diff = list(difflib.unified_diff(la, lb, lineterm="", n=2))
    plus = sum(1 for d in diff if d.startswith("+") and not d.startswith("+++"))
    moins = sum(1 for d in diff if d.startswith("-") and not d.startswith("---"))
    marques = []
    for d in diff[2:]:
        if d[:1] in "+-":
            t = d[1:].strip()
            if t and t not in marques:
                marques.append(t[:80])
        if len(marques) >= 3:
            break
    partie = f"{plus} ligne(s) ajoutee(s), {moins} ligne(s) supprimee(s)"
    if marques:
        partie += " ; extraits : " + " | ".join(marques)
    return partie


def resout(e):
    """Chemin reel du site vers un fichier."""
    return os.path.join("/opt", e["site"], e["rel"])


def main():
    groupes = charge()
    ref_fichiers = {rel for rel, l in groupes.items()
                    if any(c["site"] == REFERENCE for c in l)}
    copiees = set()
    stats = {"groupes": 0, "comparaisons": 0, "differences": 0, "copies": 0}
    with open(TRACES, "w", encoding="utf-8") as out:
        for rel in sorted(groupes):
            copies = groupes[rel]
            sites = len({c["site"] for c in copies})
            if sites < 2:
                continue
            stats["groupes"] += 1
            retenus = selection(copies)
            retenus = [dict(e, _full=resout(e)) for e in retenus]
            for e in retenus:
                out.write(json.dumps({"groupe": stats["groupes"], "rel": rel,
                                      "site": e["site"], "size": e["size"],
                                      "mtime": e["mtime"], "sha": e["sha"][:8]}, ensure_ascii=False) + "\n")
            # comparaisons : cada retenu contre le plus recent
            base = retenus[0]
            diff = []
            for e in retenus[1:]:
                stats["comparaisons"] += 1
                meme = e["sha"] == base["sha"]
                if meme:
                    continue
                stats["differences"] += 1
                detail = resume_lignes(base, e)
                delta = e["size"] - base["size"]
                diff.append((e["site"], delta, detail))
            entete = {"groupe": stats["groupes"], "rel": rel, "sites": sites,
                      "retenus": [e["site"] for e in retenus]}
            out.write(json.dumps({"_resume": entete, "ecarts": diff}, ensure_ascii=False) + "\n")

    # copie des fichiers de code absents de Talevyr (1 exemplaire par contenu)
    if os.path.isdir(COPIES):
        shutil.rmtree(COPIES)
    absents = sorted(rel for rel in groupes if rel not in ref_fichiers and len(groupes[rel]) >= 1)
    with open(os.path.join(os.path.dirname(TRACES), "copiees.json"),
              "w", encoding="utf-8") as mf:
        manifeste = []
        for rel in absents:
            vus = set()
            for c in sorted(groupes[rel], key=lambda e: (-e["mtime"], -e["size"])):
                if c["sha"] in vus:
                    continue
                vus.add(c["sha"])
                if len(vus) > 4:
                    break
                src = resout(c)
                dest = os.path.join(COPIES, c["site"], rel)
                if not os.path.exists(src):
                    continue
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                try:
                    shutil.copy2(src, dest)
                    stats["copies"] += 1
                    manifeste.append({"rel": rel, "site": c["site"], "sha": c["sha"][:8],
                                      "size": c["size"], "copie_vers": dest})
                except OSError:
                    pass
        json.dump(manifeste, mf, ensure_ascii=False, indent=1)
    print(json.dumps(stats))
    return 0


if __name__ == "__main__":
    sys.exit(main())
