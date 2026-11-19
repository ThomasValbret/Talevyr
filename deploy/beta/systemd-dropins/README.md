# Drop-ins systemd bêta — chemins InaccessiblePaths optionnels

## Problème
`InaccessiblePaths=/opt/Talevyr` (sans préfixe `-`) fait échouer le démarrage
avec `status=226/NAMESPACE` lorsque le chemin a été archivé / est absent.

## Rôle de ces drop-ins
Installés sous `/etc/systemd/system/<unit>.d/10-optional-inaccessible.conf`.

Ils **réinitialisent** puis redéfinissent `InaccessiblePaths` avec le préfixe
`-` pour les arbres historiques. Ainsi :

- un rollback `install.py` vers une release immuable qui réécrit encore les
  unités « strictes » ne réintroduit pas NAMESPACE 226 ;
- les restrictions restent effectives dès que les chemins existent ;
- `docker.sock` reste inaccessible.

## Compatibilité avec `install.py`
`install.py` réécrit les fichiers `/etc/systemd/system/talevyr-beta*.service`
depuis la release, mais **ne supprime pas** les répertoires `.d/`.
À partir de cette release, l’installateur **réinstalle** aussi ces drop-ins
depuis `deploy/beta/systemd-dropins/`.

## Unités concernées
- `talevyr-beta.service`
- `talevyr-beta-provider.service`
- `talevyr-beta-contributions.service`
