#!/usr/bin/env python3
"""Genere differenceentrefonction.md depuis les traces de comparaison."""
import json
from datetime import datetime, timezone

TRACES = "/opt/différence/donnees/traces.jsonl"
INVENTAIRE = "/opt/différence/donnees/inventaire.jsonl"
SORTIE = "/opt/différence/différenceentrefonction.md"
SEUIL_SITES = 12


def charge_sites_par_fichier():
    sites_f = {}
    with open(INVENTAIRE, encoding="utf-8") as f:
        for ligne in f:
            e = json.loads(ligne)
            if "erreur" in e or "__erreur_site__" in e:
                continue
            sites_f.setdefault(e["rel"], set()).add(e["site"])
    return sites_f


def fmt_size(octets):
    if octets < 1024:
        return f"{octets} o"
    if octets < 1024 * 1024:
        return f"{octets / 1024:.1f} Ko"
    return f"{octets / (1024 * 1024):.1f} Mo"


def main():
    groupes = {}
    resumes = {}
    with open(TRACES, encoding="utf-8") as f:
        for ligne in f:
            e = json.loads(ligne)
            if "_resume" in e:
                resumes[e["_resume"]["groupe"]] = e
            else:
                groupes.setdefault(e["groupe"], []).append(e)

    sites_f = charge_sites_par_fichier()
    lignes = [
        "# differenceentrefonction — traces de comparaison des fichiers de code",
        "",
        "Regle de selection : pour chaque nom de fichier present dans 2 sites ou plus,",
        "les 2 exemplaires les plus recents sont compares, puis le ou les 2 plus lourds",
        "(ou les 2 plus legers s'il s'agit deja des plus recents) ; plafond 4 exemplaires.",
        "Comparaison par taille (poids), date de modification et empreinte sha256 sans",
        "lecture de contenu ; les phrases « difference observee » sont derivees du calcul",
        "local de differences lignes a lignes.",
        "Reference temporelle : empreinte mtime en UTC, format AAAA-MM-JJ HH:MM.",
        "",
    ]
    diff_significatives = 0
    n_groupes = 0
    for gid in sorted(groupes):
        exemplaires = sorted(groupes[gid], key=lambda e: (-e["mtime"], -e["size"]))
        resume = resumes.get(gid)
        rel = exemplaires[0]["rel"]
        sites_dup = sites_f.get(rel, {e["site"] for e in exemplaires})
        n_groupes += 1
        detail_resume = (resume or {}).get("_resume") or {}
        ecarts = (resume or {}).get("ecarts") or []
        sites_copies = detail_resume.get("retenus") or []
        texte_sites = ", ".join(sites_dup)
        if len(sites_dup) > SEUIL_SITES:
            texte_sites = (", ".join(sorted(sites_dup)[:SEUIL_SITES]) +
                           f" … (+{len(sites_dup) - SEUIL_SITES} autres sites)")
        lignes.append(f"## {rel}")
        lignes.append(f"Trouve dans {len(sites_dup)} dossier(s) : {texte_sites};"
                      f" exemplaires compares (les 2 plus recents puis les plus"
                      f" lourds ou legers, plafond 4) : " + " ; ".join(
                          f"{e['site']} ({fmt_size(e['size'])}, {fmt_date(e['mtime'])},"
                          f" sha {e['sha']})" for e in exemplaires) + ".")
        if not ecarts:
            lignes.append("Difference observee : aucune, tous les exemplaires"
                          " retenus ont un contenu identique (meme empreinte"
                          f" sha256 et meme poids sur {len(sites_copies)}"
                          " exemplaire(s) retenu(s)).")
        else:
            phrases = []
            for site, delta, detail in ecarts:
                phrases.append(f"{site} {detail}, ecart de poids {delta:+d} o"
                               " par rapport a la copie la plus recente")
            resume_txt = " ; ".join(phrases[:2])
            if len(phrases) > 2:
                resume_txt += " etc."
            lignes.append("Difference significative observee : " + resume_txt + ".")
            if len(ecarts) > 2:
                n_autres = len(ecarts) - 2
                lignes.append(f"Autres ecarts (hors plafond de deux phrases) :"
                              f" {n_autres} autres copie(s) en difference;")
            diff_significatives += 1
        lignes.append("")
    lignes.append(f"---")
    lignes.append(f"Synthese : {n_groupes} groupes de fichiers compares ;"
                  f" {diff_significatives} avec difference significative.")
    with open(SORTIE, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    print(f"groupes={n_groupes} diffs={diff_significatives} lignes={len(lignes)}")


def fmt_date(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M")


if __name__ == "__main__":
    main()
