#!/usr/bin/env python3
"""Genere 'Différence entre dossiers.md' : carte de Talevyr puis les ecarts
structurels (fichiers de code et documents .md, presence/absence seulement)
de chaque dossier projet de /opt par rapport a Talevyr."""
import json
from collections import defaultdict

INVENTAIRE = "/opt/différence/donnees/inventaire.jsonl"
SORTIE = "/opt/différence/Différence entre dossiers.md"


def charge():
    par = defaultdict(lambda: defaultdict(list))
    for ligne in open(INVENTAIRE, encoding="utf-8"):
        e = json.loads(ligne)
        if "erreur" in e or "__erreur_site__" in e:
            continue
        par[e["site"]][e["rel"]] = e
    return {s: dict(d) for s, d in par.items()}


def sous_dossiers(fichiers):
    return {rel.rsplit("/", 1)[0] if "/" in rel else "." for rel in fichiers}


def main():
    par_site = charge()
    sites = sorted(par_site)
    if "Talevyr" not in sites:
        raise SystemExit("dossier de reference manquant")
    ref = par_site["Talevyr"]
    ref_dirs = sous_dossiers(ref)
    lignes = [
        "# Différence entre dossiers Talevyr*/talevyr* de /opt",
        "",
        "## Dossier de reference : Talevyr",
        "",
        f"- {len(ref)} fichiers de code inventories (hors .md texte, .log, .pyc,",
        "  .venv, __pycache__, node_modules et fichiers .gitignore-excludes).",
        f"- Sous-dossiers de code : {', '.join(sorted(ref_dirs))}.",
        "",
    ]
    for site in sites:
        if site == "Talevyr":
            continue
        courant = par_site[site]
        dirs = sous_dossiers(courant)
        seulement_site = sorted(set(courant) - set(ref))
        seulement_ref = sorted(set(ref) - set(courant))
        nouveaux_dirs = sorted(dirs - ref_dirs)
        dirs_absents = sorted(ref_dirs - dirs)
        lignes.append(f"## {site}")
        lignes.append(f"- {len(courant)} fichier(s) de code inventories,"
                      f" {len(dirs)} sous-dossier(s).")
        if nouveaux_dirs:
            lignes.append(f"- Sous-dossier(s) nouveau(x) vs Talevyr : "
                          + ", ".join(nouveaux_dirs) + ".")
        if dirs_absents:
            lignes.append(f"- Sous-dossier(s) absent(s) vs Talevyr : "
                          + ", ".join(dirs_absents) + ".")
        if seulement_site:
            extraits = seulement_site
            lignes.append(f"- Fichier(s) absent(s) de Talevyr mais present(s) ici"
                          f" ({len(extraits)}) : " + ", ".join(extraits[:40])
                          + (f" … et {len(extraits) - 40} autres" if len(extraits) > 40 else "") + ".")
        if seulement_ref:
            extraits = seulement_ref
            lignes.append(f"- Fichier(s) de Talevyr absent(s) ici ({len(extraits)}) : "
                          + ", ".join(extraits[:40])
                          + (f" … et {len(extraits) - 40} autres" if len(extraits) > 40 else "") + ".")
        identiques = sum(1 for rel, e in courant.items()
                         if rel in ref and e["sha"] == ref[rel]["sha"])
        differents = len(set(courant) & set(ref)) - identiques
        lignes.append(f"- Contenus par rapport a Talevyr : {identiques} identique(s),"
                      f" {differents} different(s).")
        lignes.append("")
    with open(SORTIE, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    print(f"sites={len(sites)} lignes={len(lignes)}")


if __name__ == "__main__":
    main()
