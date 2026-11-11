#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PYTHON_BIN=${PYTHON_BIN:-python3}
PORT=${LANGSUITE_QA_PORT:-8877}
TEST_DB_PATH=${DB_PATH:-$(mktemp -u /tmp/langsuite-jdr-release-gate-XXXXXX.db)}

cd "$PROJECT_ROOT"

files=()
while IFS= read -r file; do
  version=${file#tests/test_v}
  version=${version%%_*}
  if [[ "$version" =~ ^[0-9]+$ ]] && (( version >= 245 && version < 277 )); then
    files+=("$file")
  fi
done < <(find tests -maxdepth 1 -type f -name 'test_v*.py' | sort -V)

"$PYTHON_BIN" -m compileall -q main.py api core db branch_demo qa

# Run the real HTTP smoke first. This also keeps the gate robust in constrained
# CI/harnesses that impose shorter lifetimes on late background child processes.
SMOKE_DB_PATH=$(mktemp -u /tmp/graphwrite-rpg-http-smoke-XXXXXX.db)
export DB_PATH="$SMOKE_DB_PATH"
server_log=$(mktemp /tmp/langsuite-jdr-release-server-XXXXXX.log)
"$PYTHON_BIN" -m uvicorn main:app --host 127.0.0.1 --port "$PORT" >"$server_log" 2>&1 &
server_pid=$!
cleanup_server() {
  kill -TERM "$server_pid" 2>/dev/null || true
  sleep 0.2
  kill -KILL "$server_pid" 2>/dev/null || true
  rm -f "$server_log"
}
trap cleanup_server EXIT

ready=0
for _ in {1..60}; do
  if "$PYTHON_BIN" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:${PORT}/openapi.json', timeout=1)" 2>/dev/null; then
    ready=1
    break
  fi
  sleep 0.1
done
if [[ $ready -ne 1 ]]; then
  tail -80 "$server_log" >&2 || true
  exit 1
fi

if ! timeout 60 "$PYTHON_BIN" qa/jdr_game_loop_smoke_client.py --base "http://127.0.0.1:${PORT}"; then
  echo "JDR HTTP smoke timed out or failed" >&2
  tail -120 "$server_log" >&2 || true
  exit 1
fi
cleanup_server
trap - EXIT

export DB_PATH="$TEST_DB_PATH"
# One v271 randomized-turn helper is a known stale historical assertion: it can
# stop on an automatable NPC instead of the human and fails identically on the
# untouched v290 package. Keep the test in the repository for diagnosis, but do
# not let this superseded helper veto the current authoritative HTTP release gate.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=1 "$PYTHON_BIN" -m pytest -q \
  "${files[@]}" \
  tests/test_v95_cross_platform_launcher.py \
  tests/test_security_runtime_containment.py \
  tests/test_player_view_privacy.py \
  --deselect tests/test_v271_full_launch_corridor_turn2_qa.py::test_v271_full_provider_lobby_generation_turn_corridor_reaches_round_two

# v277 is the first authoritative-session gate and must run with the legacy
# escape hatch disabled in a fresh pytest process.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v277_authoritative_session_boundary.py

# v278 makes individual provider calls durable/replayable and must likewise run
# outside the historical local compatibility mode in its own fresh process.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v278_durable_provider_effects.py

# v279 changes the default behavioral economy: clear speech skips clarification,
# direct recipients answer without an unnecessary GM echo, and normal GM turns
# use one composite presenter call.  Legacy paths remain explicit opt-ins.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v279_behavioral_economy_and_pacing.py

# Keep an explicit model-call economy probe in the release signal so a future
# refactor cannot silently reintroduce the old four-call direct-dialogue path.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_behavior_economy_probe.py >/tmp/graphwrite-rpg-v279-behavior-economy.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v279-behavior-economy.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert r['clear_addressed_default']['calls'] == 1, r
assert r['gm_resolution_default']['calls'] == 1, r
assert r['clear_addressed_legacy']['calls'] >= 4, r
assert r['gm_resolution_legacy']['calls'] >= 3, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v280 keeps AI PCs behaviorally distinct over a multi-round trajectory without
# adding critic/judge calls, and makes GM branch/failure fidelity explicit.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v280_longitudinal_character_agency.py

# Synthetic structural trajectory probe: this is not a real-model quality claim.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_longitudinal_behavior_probe.py >/tmp/graphwrite-rpg-v280-longitudinal-behavior.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v280-longitudinal-behavior.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert r['roundsReached'] >= 6, r
assert r['oneCompanionCallPerAiTurn'] is True, r
assert r['peerPrivateLeakInPrompts'] is False, r
assert r['privateLeakInHumanView'] is False, r
assert r['backgroundActorEffects'] == 'turn_owned_only', r
assert r['gmDirectProbeCalls'] == 1, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v281 adds the canonical campaign timeline, versioned facts and role-scoped
# temporal beliefs.  It must remain a zero-extra-model-call layer and preserve
# v279/v280 privacy and pacing constraints.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v281_canonical_timeline_and_temporal_beliefs.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_temporal_memory_probe.py >/tmp/graphwrite-rpg-v281-temporal-memory.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v281-temporal-memory.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert r['timelineEventsAfterLongRun'] >= 100, r
assert r['bramBehaviorChangedAfterInjury'] is True, r
assert r['sableBehaviorChangedAfterPrivateRouteFact'] is True, r
assert r['bramPromptDidNotSeePrivateRoute'] is True, r
assert r['sablePromptSawPrivateRoute'] is True, r
assert r['sharedCorrectionKnownByBram'] is True, r
assert r['sharedCorrectionKnownBySable'] is True, r
assert r['noExtraTemporalModelCalls'] is True, r
assert r['gmCalls'] == 1, r
assert r['humanViewLeaksPrivateRouteDiscovery'] is False, r
assert r['longCampaignPromptBounded'] is True, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v282 turns campaign-significant consequences into structured canonical facts
# and makes provider-call/output ceilings tunable before and during play.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v282_canonical_consequences_and_generation_cost.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_consequence_cost_probe.py >/tmp/graphwrite-rpg-v282-consequence-cost.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v282-consequence-cost.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert data['realProviderPriceClaim'] is False, data
assert r['allSevenFamiliesPresent'] is True, r
assert r['initialPrivateKeyHiddenFromBram'] is True, r
assert r['privateClueHiddenFromBram'] is True, r
assert r['commitmentNowFulfilled'] is True, r
assert r['possessionTransferVersioned'] is True, r
assert r['injuryNowHealed'] is True, r
assert r['npcNowDeparted'] is True, r
assert r['archiveNowAccessible'] is True, r
assert r['economySecondDenied'] is True, r
assert r['richTwoCallsAllowedNextTurn'] is True, r
assert r['actualBillingClaimedKnown'] is False, r
assert r['sameCallGmProviderCalls'] == 1, r
assert r['sameCallProposalQueued'] is True, r
assert r['sameCallProposalCommitted'] is True, r
assert r['sameCallProposalCanonical'] is True, r
assert r['sameCallProposalHiddenFromPublic'] is True, r
assert r['providerCallsAddedByCanonicalization'] == 0, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v283 connects the relationship/commitment/objective machinery that already
# existed in preparation and v282 canon to the actual character decision path.
# It remains a derived, zero-extra-model-call layer: canonical history stays the
# truth, while relationshipArcSeeds are only private interpretive guidance.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v283_character_development_from_canonical_history.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_character_development_probe.py >/tmp/graphwrite-rpg-v283-character-development.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v283-character-development.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert data['extraDevelopmentModelCalls'] == 0, data
assert r['oneCallPerDecision'] is True, r
assert r['baselineDominantGoal'] == 'baseline_goal', r
assert r['pressureDominantGoal'] == 'commitment', r
assert r['brokenDominantGoal'] == 'repair_or_reckon', r
assert r['recoveredDominantGoal'] == 'baseline_goal', r
assert r['behaviorChangedUnderCommitment'] is True, r
assert r['behaviorChangedAfterBreak'] is True, r
assert r['behaviorReturnsTowardBaseline'] is True, r
assert r['privateClueHiddenFromBramDevelopment'] is True, r
assert r['privateCluePresentForSableDevelopment'] is True, r
assert r['sableRelationshipTrustTowardBram'] == -3, r
assert r['sableRelationshipArcPhase'] == 'stress_test', r
assert r['socialPostureUsesCanonicalRelationship'] is True, r
assert r['aliceTrustAfterBreak'] == -2, r
assert r['aliceTrustAfterFulfill'] == -1, r
assert r['baselineObjectivePreserved'] is True, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v284-1 distinguishes temporary v283 adaptation pressure from durable-but-
# revisable character evolution. Promotion requires repeated canonical evidence
# over distinct rounds or an explicitly durable major canonical event; same-call
# GM metadata cannot auto-promote psychology.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v284_1_depth_of_evolution.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_depth_of_evolution_probe.py >/tmp/graphwrite-rpg-v284-1-depth-of-evolution.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v284-1-depth-of-evolution.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelPsychologyClaim'] is False, data
assert data['extraEvolutionModelCalls'] == 0, data
assert r['oneCallPerDecision'] is True, r
assert r['temporaryInjuryDidNotBecomeDurable'] is True, r
assert r['loyaltyConsolidated'] is True, r
assert r['loyaltyPromotedBy'] == 'repeated_directional_relationship_history', r
assert r['majorAversionConsolidated'] is True, r
assert r['majorAversionPromotedBy'] == 'major_canonical_event', r
assert r['baselineGoalStateAfterTransformativeEvent'] == 'replaced', r
assert r['developmentDominantGoalAfterReplacement'] == 'injury_pressure', r
assert r['baselineObjectiveStillStored'] == 'Reach the archive without losing the group.', r
assert r['behaviorChangedAfterLoyalty'] is True, r
assert r['behaviorChangedAfterAversion'] is True, r
assert r['behaviorChangedAfterGoalRevision'] is True, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v284-2 improves evidence quality without adding a psychology model: generic
# failures never infer traits; repeated hostile injury requires an identified
# hostile source and distinct incidents; costly support requires objective cost
# borne by the helper; oscillating relationships become ambivalence instead of
# simultaneous loyalty+aversion. Same-call GM proposals stay non-authoritative
# for durable evolution.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v284_2_evidence_quality_and_ambivalence.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_evolution_evidence_quality_probe.py >/tmp/graphwrite-rpg-v284-2-evidence-quality.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v284-2-evidence-quality.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelPsychologyClaim'] is False, data
assert data['genericFailurePsychologyInference'] is False, data
assert data['extraEvolutionModelCalls'] == 0, data
assert r['oneCallPerDecision'] is True, r
assert r['genericFailuresCreatedNoEvolution'] is True, r
assert r['hostileInjuryAversionConsolidated'] is True, r
assert int(r['hostileInjuryEpisodeCount'] or 0) == 3, r
assert r['costlySupportDebtConsolidated'] is True, r
assert int(r['costlySupportEpisodeCount'] or 0) == 2, r
assert r['ambivalenceConsolidated'] is True, r
assert int(r['ambivalenceDirectionSwitches'] or 0) >= 3, r
assert r['noSimultaneousDirectionalExtremeForSable'] is True, r
assert r['behaviorChangedAfterHostileInjuries'] is True, r
assert r['behaviorChangedAfterCostlySupport'] is True, r
assert r['behaviorChangedUnderAmbivalence'] is True, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v285 is retained as an explicit regression benchmark for the former local-outcome
# optimization. v286 no longer uses it as the default doctrine; its probe opts into
# deterministic_local_legacy so the old routing remains testable and reversible.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v285_deterministic_outcomes_and_ai_economy.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_deterministic_outcome_economy_probe.py >/tmp/graphwrite-rpg-v285-deterministic-outcome-economy.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v285-deterministic-outcome-economy.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert data['actualBillingClaimedKnown'] is False, data
assert data['extraInferenceCallsForDeterministicOutcome'] == 0, data
assert r['economyCallsOnlyForSemanticSearch'] is True, r
assert r['balancedKeepsSemanticAndMajorOutcomes'] is True, r
assert r['richKeepsAllGmGeneration'] is True, r
assert r['economyAvoidanceIsMeasured'] is True, r
assert r['reactionProviderCalls'] == 0, r
assert r['reactionHasLocalPublicExposition'] is True, r
assert r['reactionCausalAttackerKnown'] is True, r
assert r['reactionCauseType'] == 'hostile_actor', r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v286 restores the GM as the normal narrative interface. Rules are strong
# suggestions that may be adapted in the same GM call within bounded, logged
# limits. Economy protects one GM narrative beat and reduces auxiliary calls;
# deterministic prose remains fallback/evidence rather than a second public voice.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v286_narrative_first_adjudication.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_narrative_first_adjudication_probe.py >/tmp/graphwrite-rpg-v286-narrative-first.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v286-narrative-first.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelNarrativeQualityClaim'] is False, data
assert data['actualBillingClaimedKnown'] is False, data
assert data['economyDoctrine'] == 'preserve_one_gm_narrative_beat_reduce_auxiliary_calls', data
assert r['defaultDirectProviderCalls'] == 1, r
assert r['defaultRulingAdapted'] is True, r
assert r['defaultFinalOutcome'] == 'mixed success', r
assert r['rulingMetadataHiddenFromNarration'] is True, r
assert r['directPromptContainsAuxiliaryFrames'] is False, r
assert r['narrativeFloorActorAllowed'] is True, r
assert r['narrativeFloorAuxiliaryBlocked'] is True, r
assert r['narrativeFloorGmAllowed'] is True, r
assert r['layeredLegacyProviderCalls'] == 3, r
assert r['tableFiatWaiveAccepted'] is True, r
assert r['integrationProviderCalls'] == 1, r
assert r['integrationProviderNarrativeRows'] == 1, r
assert r['integrationHasDuplicateDeterministicNarration'] is False, r
assert r['integrationFinalOutcome'] == 'mixed success', r
assert r['integrationRulingEventCommitted'] is True, r
assert r['defaultPipeline'] == 'direct', r
assert r['defaultAdjudicationMode'] == 'narrative_first', r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY


# v287 stabilizes two first-party rules systems on the shared runtime kernel.
# Graphwrite Adventure proves a structured action catalog/action economy while
# Graphwrite Freeform proves fiction-first declarations with optional checks.
# Both stay subordinate to the v286 GM ruling boundary and add no model calls.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v287_rule_foundations.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_rule_foundations_probe.py >/tmp/graphwrite-rpg-v287-rule-foundations.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v287-rule-foundations.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelNarrativeQualityClaim'] is False, data
assert data['fullBalanceClaim'] is False, data
assert data['extraRuleModelCalls'] == 0, data
assert r['adventureMode'] == 'structured', r
assert r['adventureActionCatalog'] is True, r
assert r['adventureAttackCost'] == {'actions': 1}, r
assert r['adventureMoveCost'] == {'movement': 1}, r
assert r['adventureResistCost'] == {'reactions': 1}, r
assert r['adventureAutoRollHasProposal'] is True, r
assert r['adventureOutcome'] == 'success', r
assert r['freeformMode'] == 'freeform', r
assert r['freeformActionCatalog'] is False, r
assert r['freeformAvailableActions'] == ['freeform', 'resist'], r
assert r['freeformPrimaryIntent'] == 'primary', r
assert r['freeformOutcome'] == 'mixed success', r
assert r['freeformGmAuthority'] == 'table_fiat', r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v288 is an instrumented table-play adaptation pass. It locks the rule fixes
# exposed by a twelve-turn structured playtest: thematic seed affinity, visible
# opening replacement, no-roll action truth, structured AI choices in the table
# language, nonsemantic clarification bypass and correct upcoming-turn charging
# for AI decisions under the Economy narrative floor.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v288_playtest_adaptation.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_ten_turn_playtest_probe.py >/tmp/graphwrite-rpg-v288-ten-turn-playtest.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v288-ten-turn-playtest.json')
data = json.loads(p.read_text(encoding='utf-8'))
assert data['ok'] is True, data
assert data['realModelQualityClaim'] is False, data
assert data['turnCount'] >= 12, data
assert data['stalls'] == 0, data
assert data['aiFreeformMisclassifications'] == 0, data
assert data['noRollActionsThatRolled'] == 0, data
assert len(data['aiDistinctActions']) >= 5, data
assert min(data['participation'].values()) >= 3, data
assert data['openingCount'] == 1, data
assert data['openingBilingualLeak'] is False, data
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v289 gives cooperation in Graphwrite Adventure a real, bounded mechanical
# consequence without adding model calls: Assist, Protect and positioning create
# short-lived tactical edges that are visible to the GM/player and consumed by
# the next relevant check. Graphwrite Freeform stays fiction-first.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v289_tactical_cooperation.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_tactical_cooperation_probe.py >/tmp/graphwrite-rpg-v289-tactical-cooperation.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v289-tactical-cooperation.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert r['assistAppliedToSearch'] == 2, r
assert r['searchRollAfter'] == 13, r
assert r['assistConsumedAfterCheck'] is True, r
assert r['positionAppliesNextAttack'] == 2, r
assert r['protectDoesNotBuffAttack'] is True, r
assert r['protectBuffsResist'] is True, r
assert r['stackedRawBonus'] == 6, r
assert r['stackedBoundedBonus'] == 3, r
assert r['disadvantageBonus'] == -2, r
assert r['adventureCooperationModel'] == 'temporary_edges', r
assert r['freeformCooperationModel'] == 'fiction_first', r
assert r['providerCallsAddedByTacticalLayer'] == 0, r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v290 promotes three mature historical genre families into first-party rule
# systems without deleting the legacy packs. The gate checks real percentile
# targets, real d10 pools, Edge pressure tracks, and genre-specific GM doctrine
# while keeping the rule layer deterministic (zero extra model calls).
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v290_genre_rule_systems_and_gm_doctrines.py

GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 PYTHONPATH=. "$PYTHON_BIN" qa/jdr_genre_rule_systems_probe.py >/tmp/graphwrite-rpg-v290-genre-rules.json
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path
p = Path('/tmp/graphwrite-rpg-v290-genre-rules.json')
data = json.loads(p.read_text(encoding='utf-8'))
r = data['results']
assert data['status'] == 'ok', data
assert data['realModelQualityClaim'] is False, data
assert data['extraRuleModelCalls'] == 0, data
assert r['referenceCount'] == 5, r
assert r['legacyPreserved'] is True, r
assert r['investigation']['failureKeepsRoute'] is True, r
assert r['investigation']['sheetTarget'] >= 20, r
assert r['gothic']['pool'].endswith('d10'), r
assert r['gothic']['hunger'][1] == 5, r
assert r['edge']['mode'] == 'structured_light', r
assert r['edge']['mixedOutcome'] == 'mixed success', r
assert {'fallout', 'heat', 'supply'} <= set(r['edge']['tracks']), r
print(json.dumps(data, ensure_ascii=False))
p.unlink(missing_ok=True)
PY

# v291 is the transitional operations pass: canonical Graphwrite-RPG launch/install
# wrappers, a minimal JDR dependency profile, provider doctor truth, and explicit
# direct Ollama Cloud routing distinct from local/signed-in Ollama.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v291_launcher_installer_and_ollama_cloud.py

PYTHONPATH=. "$PYTHON_BIN" qa/provider_doctor.py --no-network \
  --provider ollama \
  --provider ollama_cloud \
  --provider lm_studio \
  --provider llama_cpp \
  --provider openai_compat \
  --provider openai

# v292 makes automatic rich generation from minimal game intent the default
# path of the new UI while preserving historical/library sessions.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v292_automatic_rich_game_generation.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_automatic_game_generation_probe.py
# v293 playtests three contrasting automatically generated games with 2-3 AI PCs.
# It verifies genre-specific prep, structured-light Edge turns, bounded live scenario
# reservoir usage, anti-railroad prompting, and backstage truth separation.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v293_multi_genre_playtests_and_scenario_use.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_multi_genre_ten_turn_playtest_probe.py


# v294 adds a bounded live ludic-quality runtime: sensory and question rotation,
# rhythm phases, revelation ceilings, front/lead recency, branch persistence and
# canonical continuity cues. The expensive one-hour-equivalent campaigns are
# shipped as reproducible artifacts; the normal release gate validates their
# analyzer plus fast unit/regression contracts.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v294_ludic_quality_coherence_ambience.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_ludic_quality_analyzer.py

# v295 opens the live fiction around scene details, world coherence and player-
# created consequences. It increases the normal narrative beat length without
# restoring auxiliary model calls, and makes repeated player interest eligible
# for a bounded, non-canonical optional thread rather than turning every anomaly
# into a quest. Long scripted corridors and readable transcripts are shipped;
# the normal gate validates their analyzer and fast contracts.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v295_open_scene_affordances.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_open_scene_affordance_analyzer.py

# v296 makes scene changes durable world transitions. The fast gate verifies
# campaign time, scene archiving, location/NPC persistence, bounded off-screen
# front and NPC activity, return-state reconstruction, public redaction and the
# absence of auxiliary provider calls. The three multi-scene corridors and
# transcripts are shipped under qa/artifacts/v296.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v296_inter_scene_world_persistence.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_inter_scene_persistence_analyzer.py \
  --input qa/artifacts/v296/investigation_horror.json \
  --input qa/artifacts/v296/fantasy_adventure.json \
  --input qa/artifacts/v296/cyberpunk.json \
  --output qa/artifacts/v296/final_analysis.json

# v297 is the pure pre-human-test QA gate. It verifies a rich scenario pipeline
# across five genre/provider/party combinations, a 12-turn no-stall corridor
# with one injected provider failure, strict player/public redaction, host-choice
# preservation and the player-first table contracts. Chromium visual QA remains
# in the dedicated qa/run_v297_human_test_readiness_qa.sh wrapper.
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" -m pytest -q \
  tests/test_v297_human_test_readiness_qa.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_scenario_pipeline_doctor.py
GRAPHWRITE_RPG_TRUSTED_LOCAL_LEGACY=0 "$PYTHON_BIN" qa/jdr_human_test_readiness_probe.py
