# Configurations de qualification

- `live_gpt6_demo.py` : smoke live de l'expérience JDR complète.
  - Provider `openai`, modèle `gpt-6-luna`, clé lue depuis le fichier de secrets (jamais stockée ni affichée).
  - `generationCostPolicy` = custom : `preGame.providerTasks=[]`, `maxCalls=0` (zéro réflexion préparatoire payante,
    univers/scénario/règles/fiches générés localement), `live.maxCallsPerTurn=4`, `maxCallsPerRound=8`,
    `maxRequestedTokensPerTurn=5200`, `maxProviderAttemptsPerRole=1`,
    `roleMaxTokens` : gm_presenter 2200 / narrator 1200 / npc_director 900 / companion_director 900 / rules_arbiter 320.
  - Plafond de dépense visé : 3 (€ ou $) — le dépôt ne connaît pas les prix (`actualBillingKnown: false`).
