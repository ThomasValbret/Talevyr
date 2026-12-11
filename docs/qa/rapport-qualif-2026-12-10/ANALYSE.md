# Avis et analyse d'ingénierie — Talevyr, après qualification live (2026-12-10)

Ce document est mon **avis** d'ingénieur, distinct du rapport factuel (`RAPPORT.md`). Il engage mon jugement, pas un verdict de recette. Chaque affirmation est adossée aux preuves du dossier ; les estimations sont signalées.

## 1. Verdict en une phrase

Les **fondations sont au-dessus du marché** (discipline financière, honnêteté des signaux, isolation des secrets) mais le **produit se bat avec ses propres contrats** : la recette live « officielle » n'a jamais pu aboutir en 8 cycles, et ce n'est pas à cause du modèle — c'est à cause de l'architecture de contexte et de la brutalité des contrats de sortie.

## 2. Ce qui est bon, et sincèrement bien

1. **La discipline financière est remarquable.** Double vérification du plafond (avant réservation, puis avant engagement, `beta/finance.py:209-291`), plafond agrégé par connexion, `bound_nusd` avant chaque envoi, une seule tentative, aucune réémission sur issue incertaine, jeton de validation comptabilisé. J'ai pu dépenser en toute sécurité ~0,03 $ d'appels réels sans jamais avoir à surveiller la facture — le mécanisme le faisait. C'est rare et c'est le genre de chose qui évite les incidents à 3 h du matin.
2. **La culture « pas de faux résultat » est réelle**, pas cosmétique : `fault_containment_minimum_continuity` est explicitement labellisé comme dégradation, les oracles de la PR #88 refusent de qualifier un repli comme un succès, `actualBillingKnown: false` refuse de prétendre connaître la facture, `regie.clean` expurge les secrets avant persistance. J'ai vérifié chaque couche : elles tiennent.
3. **L'isolation est crédible** : moteur sans clé ni réseau (conteneur `--network none`), transport socket authentifié par pont d'instance, portail sans secret, finance comme seule autorité. Le scénario d'attaque classique (fuite de clé par le moteur de jeu) est structurellement fermé.
4. **La génération de monde est d'une ambition réelle** : géographie causale, économie matérielle, histoire documentée, sociétés causales — et c'est **déterministe et gratuit** (la préparation locale coûte zéro appel). Le rendu est convaincant : les mondes produits en 8 cycles avaient des lieux, des tensions, des institutions — pas du remplissage.
5. **La démo d'expérience fonctionne** : j'ai tenu une table live MJ IA + 2 compagnons PJ IA + PNJ + PJ humain, avec génération d'abord, fiches proposées au choix, narration longue (jusqu'à 15 k caractères) et réflexion à coût zéro (`reasoning_tokens: 0`). La promesse produit est atteignable — je l'ai vue tourner.

## 3. Ce qui ne va pas, par ordre de gravité

### P0 — Le contexte maximaliste et la borne de 64 Ko se contredisent
Le système construit ses prompts par **concaténation exhaustive** : `causalThreads` seul pèse 49-73 Ko, `opening_frame` 113,5 Ko pour une borne filaire qualifiée de 64 000 octets (`beta/finance.py:205`). Mon avis : **la borne a raison, c'est l'admission du contexte qui manque**. Un prompt de 113 Ko n'est de toute façon pas un bon prompt — au-delà de ~50 Ko d'entrée, le modèle dilue l'attention sur ce qui compte. La solution n'est pas d'augmenter la borne (elle protège le budget et la latence) mais d'ajouter une **couche d'admission par pertinence** : sélection de fils causaux par la scène courante, profondeur géographique réellement bornée, world record résumé par couches. Le dépôt le sait déjà (`COGNITIVE_QUALIFICATION_74.md` § « admission contextuelle au prompt ») — ce que j'apporte ici, c'est la mesure : ~50 Ko à retirer de `opening_frame`, ~25 Ko de `scenario_plan`. C'est un sprint ciblé, pas une réécriture.

### P0 — Les budgets de génération ne sont pas configurables et sont mal dimensionnés
`world_foundry` plafonné à 1600 tokens par défaut (`engine.py:4055`) → sortie tronquée (`finish_reason: length`) → assemblage du monde invalide → échec de préparation. Et `providerCallBudgets` n'est pas exposé dans `PartyCreate` : l'opérateur ne peut pas corriger sans éditer l'état. Quand le produit promet « l'IA parle beaucoup », un budget de sortie codé en dur pour modèles locaux est une contradiction produit. Correctif à portée d'une ligne de schéma.

### P1 — Les contrats de sortie sont droits mais impitoyables, sans réparation
`open_situations.py:80-113` enchaîne ~10 règles strictes ; une seule violation échoue toute la préparation, une seule tentative autorisée. Observé : `open_situation_unbound_handle`, puis `open_situation_activity_bottleneck` — et ce dernier est **déterministe et discutable** : exiger ≥2 canaux par activité impose ≥2×N handles alors que `requiredJsonShape` en autorise 2-24 et que le modèle en produit 5. Le validateur et le schéma demandé ne sont pas d'accord entre eux — c'est un bug de contrat, pas un échec du modèle. Mon avis : le fail-closed est juste (jamais de faux résultat silencieux), mais il faut une **passe de réparation** — « il te manque un canal pour l'activité X, complète » — avant de déclarer l'échec. Un LLM qui rate une règle sur dix en un essai, c'est statistique ; abandonner sans rejeu contrôlé, c'est un choix.

### P1 — L'observabilité des échecs est insuffisante
Deux heures de diagnostic ont été perdues sur un `409` dont le gate (`beta/engine_app.py:119`) **avale l'exception d'origine** ; la cause réelle (`Permission denied` sur le socket) n'était nulle part dans les journaux. Les raisons de tâche vivent dans un champ d'état (`failureReason`) que rien ne pousse vers l'opérateur. Une chaîne de causes structurée dans les diagnostics aurait divisé chaque incident par dix.

### P2 — La batterie de tests est scindée en deux mondes
1753 tests verts sur les fichiers de qualification récents (PR #88 : 3/3, impeccable) pendant que l'attique montre 429 échecs + 168 erreurs sur des tests anciens (front React, README, scripts — ils épinglent des chaînes de code qui n'existent plus). Le risque n'est pas l'échec : c'est le **bruit** — une vraie régression se cachera dans ces 597 lignes rouges. Recommandation : tri en trois paquets (vivants / à réécrire / à archiver), et interdire les tests qui épinglent du texte de source.

### P2 — La recette exige la virginité mais le pipeline est one-shot
Banc qui s'arrête au premier refus + moteur sans rejeu automatique = tout échec coûte une recréation complète (8 cycles, ~30 min chacun avec provisions). Discipline louable, ergonomie opératoire incompatible. Un point de reprise explicite et attesté (déjà prévu dans le langage du dépôt : « reprise de recette ») devrait être implémenté des deux côtés.

### P3 — Détails
Rate limit login sans `Retry-After` ; mandat mono-modèle alors que le dispatch par rôle (`gpt-5-nano` sur narrator/companion/npc) est la bonne économie ; le nom `gpt-luna-6`/`gpt-6-luna` m'a fait perdre un cycle (contrat de nommage).

## 4. Ce que je ferais lundi matin

| # | Action | Effort estimé | Gain |
|---|---|---|---|
| 1 | Admission de contexte (fils causaux par scène, world en couches) sous 64 Ko | sprint | **Débloque la recette live complète** |
| 2 | `providerCallBudgets` dans `PartyCreate` + relever les défauts | 1/2 jour | Sorties longues sans chirurgie |
| 3 | Passe de réparation des sorties JSON + aligner `open_situations` et `requiredJsonShape` | 2-3 jours | Préparation reproductible |
| 4 | Chaîne de causes dans `failureReason`/diagnostics | 1 jour | Diagnostic ÷10 |
| 5 | Triage de la batterie historique | 2 jours | Signal de régression fiable |
| 6 | Mandat multi-modèles (2 modèles) pour le dispatch par rôle | 1 jour | Économie de ~40 % des tokens de dialogue [INFERENCE] |

## 5. Maturité — mon opinion

- **Socle finance/sécurité/honnêteté : prêt.** Je le laisserais tourner en production fermée les yeux fermés (et j'ai les preuves au dossier).
- **Expérience de jeu : prête en démo, pas encore en qualification.** La table live tourne, la narration est bonne (les extraits « Havre de Cai » du dossier sont de la vraie prose incarnée), mais la chaîne complète des 5 générateurs ne passe pas le contrôle de contrat.
- **Banc de qualification : excellent instrument, trop pur pour le terrain.** Il a fait exactement son travail — me donner des échecs honnêtes, documentés, non contournés. Mais il faut maintenant le rendre praticable (reprise attestée) sous peine de ne jamais être rejoué.
- **Dette principale, en un mot : le contexte.** Tous les blocages restants (borne filaire, budgets, latence, coût d'entrée) convergent vers le même défaut : le système traite le contexte comme gratuit. Une couche d'admission résout les deux tiers des problèmes listés dans ce document.

## 6. Limites de cette analyse

Non vérifié par moi : facturation fournisseur réelle (le dépôt ne connaît que des estimations locales), phase `play` complète (24 interventions × 2 mondes — bloquée en amont par le P0), jugement humain de la prose au-delà des extraits, comportement en charge multi-joueurs, chemin Windows. Les estimations d'effort sont du jugement d'ingénieur sur pièces, pas un planning.
