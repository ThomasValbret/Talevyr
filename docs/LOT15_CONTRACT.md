# Lot15 — contrat de travail borné

Base f638249f6e20642bc7cde1107bbd9bc89078196d. Budget fournisseur0USD; aucune délégation réactivée. Données et identités de recette exclusivement sous /var/lib/talevyr-lot15, définies avant imports. Les sources privées11/14 sont lues sans application contre leurs données actives; réponses capturées rejouées sur copies synthétiques seulement.

Interfaces communes :
- Le registre existant canonicalConsequenceLedger et canonicalTimeline reste l'autorité des effets; actorBeliefRuntime contient les valeurs effectivement apprises par acteur. Un résumé d'acteur utilise cette valeur/version connue et sa provenance, jamais une copie implicite du record global plus récent.
- Une proposition fournisseur est analysée, mise en attente puis soumise au validateur existant. Evidence atteste un extrait de provenance, pas une vérité universelle. Aucun identifiant, libellé ou audience manquant n'est inventé. Les exemples d'indice seront exécutables par le vrai parseur/validateur.
- Les déplacements sont rejoués exactement avant correction. Les références, preuves d'arrivée, intentions et règles restent validées; aucun autre acteur n'est déplacé implicitement.
- engine.py est intégré par l'agent principal. Piste A possède canonical_consequences.py et temporal_memory.py; B possède state_changes.py et table_intents.py; C possède rendu joueur/régie et recette. Les changements nécessaires aux interfaces partagées sont coordonnés avant écriture.

Attendus de recette, fixés avant observation : indice valablement acquis connu d'Alice peut satisfaire une condition explicite de connaissance, son absence ne clôt pas l'objectif correspondant; l'XP/progression légitimes de l'examen restent possibles. Bob seul apprend V2 privée; Alice conserve V1 jusqu'au partage autorisé. Rejeu sans double conséquence/récompense ni transport. Sauvegarde puis reprise dans un nouveau processus conserve identités, valeurs connues et droits actuels. Les versions11/14 historiques ne sont pas réécrites.
