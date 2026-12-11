# Dernier tri du VPS retiré

Décision du propriétaire : VPS fermé; deux branches finales, main et récupération. Source historique `2f5f5af9ca261c927e05b89479e63a5aeac50396`. Ne pas prendre cet inventaire pour une purge d'objets Git.

## Déduplication

Arbres complets (non tronqués) de main et des neuf têtes historiques déjà préservées : 2 918 des 3 183 occurrences du sous-arbre VPS ont une empreinte de blob déjà présente dans au moins un de ces arbres. 265 occurrences non identiques, représentant 243 blobs distincts, subsistent. Ce sont surtout des copies anciennes de versions de production, recettes et scripts temporaires. Ce rapprochement ne compare pas sémantiquement les variantes et ne prouve pas que toutes sont inutiles. Le choix de retrait de l'ancienne enveloppe VPS repose sur sa fermeture et la validation de la structure finale, non sur une preuve exhaustive d'équivalence fonctionnelle.

## Engrenages de qualification repérés

Les quatre outils d'inventaire et comparaison de l'ancien VPS sont déjà conservés sous `salvage-tools/` en texte inerte. Ils ne doivent pas être exécutés tels quels.

- `tmp-scripts/lot20_stress_resume.py` : préserver comme méthode de recette, pas comme script opérationnel. Tester révision périmée, acteur/contrat de contribution invalide, texte vide, idempotence d'identifiant, concurrence sur une même révision, réception d'un résultat après sauvegarde/restauration, delta réel d'historique, absence d'écho seul et de matérialisation arbitraire de PNJ. Refaire le budget et les appels via les contrats actuels; ne pas relancer l'ancienne configuration.
- `talevyr-operations/lot17-private-verification-611e40a-reconciled/lot17_private_boundary.py` : garde mono-envoi à verrou de fichier, compteur durable (flush/fsync) avant appel réel, refus d'une deuxième tentative; réponses de préparation contrôlées explicitement marquées simulation. Retenir la méthode de qualification séparée et mandat borné, pas l'ancien montage d'interception ni ses fixtures privées. Pas de transfert du fichier de réponses associé.
- `opt-difference/code-absent-de-talevyr/Talevyr-regie/qa/lot_d_recipe.py` : recette interrompue/reprise, refus avant autorisation sans mutation, conservation des artefacts appliqués, identité/biographie inchangées, aucune répétition d'appel au planificateur, restauration de l'historique. À requalifier uniquement si la refonte a besoin de ces contre-épreuves, hors tests courants.

Le code opérationnel, les dumps de runtime, les secrets et les anciennes configurations ne sont pas importés. Deux fichiers d'authentification contenant des empreintes et données de délégation ne sont pas copiés ni rattachés par ascendance. Ne pas renouveler un ancien VPS dans le cadre de ce nettoyage. Vérifier/révoquer tout accès éventuel réutilisé ailleurs. Aucun des anciens scripts de recette ni des anciens tests n'est activé.
