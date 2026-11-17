# Lot 17 — reprendre explicitement une intention devenue obsolète

## Défaut reproduit

Sur la base `9207896732902ba1b84ddb60f999d5337cf0eef2`, le consommateur
conserve correctement une intention dont le destinataire a changé, avec l’état
`needs_confirmation`, sans l’envoyer au moteur. Mais le joueur dispose seulement
d’une consigne générique : aucune reprise reliée au reçu, ni annulation de cette
intention non engagée. Le premier échec est conservé dans
`qa/artifacts/vps/lot17/intention-before.txt`.

Cette reproduction utilise deux sessions authentifiées du portail et une fixture
explicite de RPC moteur. Elle démontre le raccordement du portail, **pas** une
génération fournisseur ou un parcours moteur Docker.

## Contrat borné

- `Submission.supersedes` est un lien optionnel vers le reçu d’origine. Un
  nouveau dépôt demande une nouvelle projection attestée, l’autorité actuelle et
  un nouvel identifiant de contribution/commande. La révision native reste
  contrôlée par le consommateur existant.
- Le lien n’est accepté que pour une intention du même auteur, de la même partie
  et du même personnage, en `needs_confirmation`, sans enveloppe ni engagement,
  non annulée et sans successeur existant. Type et audience restent identiques.
- Une transaction courte décide du successeur unique ou de l’annulation. Deux
  demandes concurrentes ne peuvent ni reprendre deux fois l’intention, ni
  annuler une intention déjà remplacée.
- L’ancienne contribution conserve texte, identifiant, commande, branche et
  décision. Le nouveau reçu porte `supersedes`, l’ancien `supersededBy`.
  Aucune copie ni mutation de fiction n’est effectuée par l’admission.
- Une ancienne branche n’est pas automatiquement réaffectée. Une adaptation
  explicite peut être déposée sur la branche actuelle après relecture, pour le
  même personnage. Un personnage réassigné ne reçoit pas ce bouton.
- Aucun bouton de reprise n’est proposé à une commande engagée ou incertaine.
  Une consultation ne réémet jamais une ancienne commande.
- Les reçus antérieurs au lot 17 gardent leur empreinte d’idempotence lorsque
  le lien optionnel est absent. L’ajout des colonnes conserve ces reçus et se
  sérialise entre démarrages du portail et du consommateur.

## Parcours joueur

« Relire la situation puis adapter » lit réellement la projection autorisée. Le
rafraîchissement natif masque ses erreurs réseau : il ne suffit donc pas à
attester cette relecture. En cas d’échec, aucun brouillon de confirmation n’est
créé. En cas de succès, le joueur retrouve son texte, sa position connue au
dépôt, sa position relue et les changements visibles de scène/destinataire.
Une cible absente de la projection est décrite comme telle, sans révéler sa
nouvelle position privée.

Le joueur peut modifier le texte puis choisir « Confirmer cette intention
adaptée », ou annuler l’ancienne intention avant tout engagement. Le dépôt reste
une nouvelle décision explicite ; aucun jet ou effet mécanique n’est simulé.
Un autre brouillon n’est pas écrasé. Une réponse tardive de relecture est ignorée
après changement de personnage ou de branche. La reprise conserve le mode privé
d’une question ; elle n’en fait pas une contribution publique.

## Vérifications

```sh
TALEVYR_BETA_ROOT=/var/lib/talevyr-lot17-intention-tests \
TALEVYR_BETA_SPACES=/var/lib/talevyr-lot17-intention-tests/spaces \
DB_PATH=/var/lib/talevyr-lot17-intention-tests/unused.sqlite \
TALEVYR_CREDENTIALS_FILE=/var/lib/talevyr-lot17-intention-tests/credentials.json \
/opt/talevyr-beta-env/bin/python -m pytest \
  tests/test_lot17_intention_recovery.py \
  tests/test_lot16_acceptance.py tests/test_lot16_core.py -q --tb=line

NODE_PATH=/tmp/talevyr-qa-jsdom26/node_modules \
node --test qa/test_lot16_contributions_ui.cjs
```

Résultat : 27 tests Python réussis, dont 10 ciblés sur cette reprise, et 16 tests
DOM réussis, dont quatre nouveaux. Preuves : `intention-after.txt`,
`intention-dom.txt`, `intention-provenance.json` sous `qa/artifacts/vps/lot17/`.
Les fixtures Python isolent les données avant l’import de l’application ; les
fixtures DOM sont des contrôles de présentation, sans prétendre démontrer une
navigation Chromium. Aucun appel payant, aucune donnée ou unité bêta vivante
modifiée par ces vérifications.

Le contexte affiché est limité à ce qui a été observé par l’auteur. Lorsqu’aucun
détail du changement n’est attesté dans sa projection, la raison reste générale.
Ce parcours ne résout pas automatiquement toutes les ambiguïtés d’intention.
