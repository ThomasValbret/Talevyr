# Rappel fidèle des connaissances canoniques

Base `5e008221283b102f24aa8f1183042d5df7ad9253`; travail isolé `codex/canonical-recall-20261118`.

## Contrat

La requête du joueur sert d’ancrage pour sélectionner, **avant la limite de taille**, les faits de `actorBeliefRuntime` effectivement connus par le personnage. La sélection compare les mots de la demande à l’identité lisible, au libellé, au type et au contenu utile des faits déjà autorisés. Elle retient au plus trois sources pertinentes, puis complète au plus cinq faits avec les faits récents; la récence départage les scores égaux, elle ne peut pas exclure une source directement pertinente. Le cadre reste borné à cinq faits et trois événements récents. Le chemin de réponse conversationnelle et le chemin d’action doivent tous deux transmettre leur texte courant à ce sélecteur; corriger seulement le prompt d’action ne corrige pas une question adressée pendant une conversation.

Chaque fait transmis conserve sa nature, son libellé, le texte utile, l’identifiant de version et l’événement source. Un document ou témoignage est le contenu de cette source, pas une vérité mondiale. Une réponse antérieure du MJ/PNJ reste une parole attribuée; elle ne remplace pas le contenu canonique connu du document. Si plusieurs sources sont également pertinentes, le MJ demande laquelle. Si aucune source connue et autorisée ne répond à la demande, il exprime l’incertitude sans fabriquer une valeur.

Les événements et faits sont filtrés par les croyances de l’acteur avant le classement. Une version privée non apprise n’entre pas dans le cadre. Aucune récupération ne consulte une autre branche ou une note de critique. L’assembleur final du MJ reçoit la demande originale et ce cadre; aucun historique complet ni nouveau cache n’est introduit.

## Reproduction avant correction

La capture `17a74ecbd00c40a4a9f7a110bff1451e` conserve la question de rappel, le résultat fournisseur six/quatre et l’absence, dans la requête réelle, de la référence et du contenu deux/un. Le fait documentaire demeure dans la croyance de l’acteur. Le cadre temporel retenait cinq autres faits récents sans connaître la demande; `_compact_value` rendait un dictionnaire puis tronquait à 180 caractères. La recette déterministe de ce lot reconstruit la requête finale à partir de la branche isolée et conserve le résultat historique comme parole récente distincte.

## Appréciations de preuve

- **Déterministe** : prouve sélection, autorité, audience, borne, sérialisation et assemblage de la requête; ne prouve pas l’interprétation du modèle.
- **Fournisseur réel** : nouvelle tentative avec requête finale conservée; évalue cette réponse et cette configuration seulement.
- **Reprise** : une copie/reprise authentique de la sauvegarde, nouvelle branche et nouveau processus; n’efface ni ne rejoue les anciennes tentatives.

