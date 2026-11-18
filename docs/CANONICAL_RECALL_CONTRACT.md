# Rappel fidèle des connaissances canoniques

Base `5e008221283b102f24aa8f1183042d5df7ad9253`; candidat applicatif testé `326c567391208c073780382c856250fc78adb84e`; travail isolé `codex/canonical-recall-20261118`.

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

## Vérification sur le chemin réel

La première requête réelle après la première modification a utilisé une contribution classée `roleplay_utterance` et `_append_conversation_reaction`. Son cadre temporel n’appelait pas le sélecteur avec la question. La réponse « deux/un » a alors été obtenue sans que la source soit présente dans le prompt; elle n’est pas retenue comme preuve du correctif. Le raccordement a donc été étendu à ce chemin conversationnel, qui passe le texte de la contribution à `canonical_temporal_prompt_frame`.

Sur le candidat `326c567…`, le contrôle avant transport a reconstruit le prompt final de `gm_presenter`: source/version/document et contenu deux/un présents, sans appel ni écriture. La nouvelle tentative `e78d7017b6b54e5ca9c2453f570d94dd`, sur une branche avant la mauvaise réponse, a conservé la même source dans la requête et répondu correctement: deux journées promises, une accomplie, sans attribution d’équipe. Le résultat est conservé dans l’état de scène et le registre financier. La contribution a été saisie par Chromium authentifié à 390 px; les observations bureau/390 px ont confirmé son état terminal. La carte de suivi affiche un reçu générique; la capture navigateur conservée n’a pas isolé la phrase du résultat dans son relevé de texte. La sortie modèle et son enregistrement canonique sont vérifiés, mais l’affichage exact du texte de réponse après actualisation du fil joueur reste non attesté.

Une autre tentative, `d575a612d98c42d0bbc55faa06522a8c`, est partie depuis une branche contenant déjà l’ancienne réponse erronée. Son prompt incluait à la fois la source correcte et la réponse erronée comme parole historique attribuée. OpenAI a renvoyé HTTP 429 (quota ou limite de débit); aucun usage ni contenu de réponse n’a été fourni. La tentative reste `uncertain` avec sa borne de 0,010718 USD; elle n’a pas été rejouée. La contribution joueur est restée sans événement de fiction nouveau. Ce cas prouve la contamination testée dans le contexte et l’absence d’application après l’échec, mais ne permet pas de conclure sur la réponse du modèle dans ce cas.

Les trois messages utilisateur finaux mesuraient respectivement 13 348 caractères (premier essai sans source), 13 872 caractères (rappel corrigé avec source) et 26 549 caractères (rappel après l’erreur, source et ancienne réponse inclues). Le cadre de faits reste plafonné à cinq, dont au plus trois sélections pertinentes; les événements restent plafonnés à trois. Les empreintes des prompts et preuves non sensibles sont dans `qa/artifacts/vps/canonical-recall/reconstruction.json`; requêtes/réponses complètes et captures restent dans le stockage protégé de recette.

Les deux tentatives avec usage connu ont coûté 0,00101311 USD estimés au total. La tentative 429 garde une réservation inconnue de 0,010718 USD, qui n’est pas un coût nul ni une facture. Le plafond du prolongement reste donc respecté avec coût connu plus borne inconnue de 0,01173111 USD. La connexion et la délégation temporaires ont été révoquées; les services de contribution et de transport de la recette sont arrêtés. Le relais Chiasme a accusé réception des deux nouvelles lignes avec usage connu. La ligne inconnue n’a pas été expédiée comme coût nul et reste conservée localement.

La qualification est ciblée sur `gpt-6-luna` en Flex, via le transport Chat Completions existant; identifiant et mode ont été vérifiés aux tentatives, et les tarifs ont été consultés dans la documentation OpenAI officielle le 18 novembre 2026. La bonne réponse réelle valide ce parcours corrigé une fois. La reformulation sur branche contaminée n’est pas qualifiée à cause du 429. Cela ne qualifie ni tous les rappels, ni la qualité générale du MJ. La réponse erronée historique reste intacte.

