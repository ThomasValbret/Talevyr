# Lot A — journal des tentatives de recette

Date : 2026-11-13. Aucun appel fournisseur réel.

- Premier lancement avec `python -m pytest` : le shell ne fournit pas la commande `python`.
- Relance avec `/opt/Talevyr/.venv/bin/python` : cet environnement n’a pas pytest. Le pytest système a ensuite échoué à la collecte car il ne trouvait pas FastAPI.
- Les dépendances de recette `pytest` et `httpx` ont été ajoutées sous `qa/runtime/lot-a-20261113/testdeps`, sans modifier le virtualenv du service. `PYTHONPATH` pointe sur ces dépendances puis sur le site-packages de l’interpréteur existant ; la base SQLite est passée explicitement dans `qa/runtime/lot-a-20261113/` avant import.
- Sur la base 4575aca, le parcours public a atteint le cas visé et échoué sur l’assertion d’invariant : total 8 / `mixed success`, progression 5/5, scène `resolved`, détenteur canonique toujours le PNJ. Voir `lot-a-partial-before.json` et `lot-a-partial-before.log`.
- Premières relances après correction : erreurs du test, pas de l’application — import manquant de `authority_snapshot`, capacité joueur insuffisante pour la route hôte `/save`, puis recherche erronée de l’identifiant canonique comme clé directe du dictionnaire. Le test a été ajusté pour utiliser l’API d’autorité de recette et rechercher l’instance par `consequenceId`.
- Résultat final après ajustements : `tests/test_talevyr_vps_regressions.py` — 69 passés. Un avertissement Starlette indique que `httpx` est déprécié pour `TestClient`; il n’a pas affecté le résultat.
