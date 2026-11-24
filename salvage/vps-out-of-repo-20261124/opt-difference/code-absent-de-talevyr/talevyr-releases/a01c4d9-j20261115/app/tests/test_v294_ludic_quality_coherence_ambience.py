from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import branch_demo.engine as engine
from branch_demo.ludic_quality import (
    _is_branch_action,
    _latest_continuity_cue,
    build_ludic_quality_prompt_frame,
    ensure_ludic_quality_runtime,
    record_gm_beat,
    select_scenario_material,
)


def _resolution(action='search', outcome='success'):
    return SimpleNamespace(action_kind=action, outcome=outcome)


def _state():
    fronts = [
        {'name': 'Archives', 'drive': 'effacer les preuves'},
        {'name': 'Témoins', 'drive': 'isoler les témoins'},
        {'name': 'Institution', 'drive': 'fermer les accès'},
        {'name': 'Phénomène', 'drive': 'élargir l’anomalie'},
    ]
    leads = [
        {'id': 'archive', 'kind': 'record_anomaly', 'lane': 'investigation', 'front': 'Archives', 'playerView': 'Des numéros manquent dans le registre.'},
        {'id': 'witness', 'kind': 'witness', 'lane': 'social', 'front': 'Témoins', 'playerView': 'Un témoin change son horaire.'},
        {'id': 'money', 'kind': 'institutional_trace', 'lane': 'institutional', 'front': 'Institution', 'playerView': 'Un paiement relie deux incidents.'},
        {'id': 'site', 'kind': 'site_anomaly', 'lane': 'physical', 'front': 'Phénomène', 'playerView': 'Une zone technique altère les montres.'},
    ]
    return {
        'turn': 0,
        'scene': {'progress': 0, 'threat': 0, 'clockTarget': 20},
        'content': {'ruleset': {'id': 'graphwrite_investigation'}},
        'automaticGameGeneration': {'intent': {'gameTypes': ['investigation', 'horror'], 'settingGenre': 'realistic'}, 'completeMinimum': True},
        'preparedScenario': {
            'fronts': fronts,
            'leadWeb': leads,
            'activeFront': fronts[0],
            'genreSpecialization': {'version': 'test'},
            'revealedSteps': [],
        },
        'canonicalFacts': {'facts': {}},
    }


def test_ludic_runtime_initializes_and_stays_bounded():
    state = _state()
    runtime = ensure_ludic_quality_runtime(state)
    runtime['recentOpeners'] = [f'opener-{i}' for i in range(30)]
    runtime['recentQuestions'] = [f'question-{i}' for i in range(30)]
    runtime['recentPhases'] = [f'phase-{i}' for i in range(30)]
    runtime = ensure_ludic_quality_runtime(state)
    assert runtime['version'] == 'ludic_quality_runtime_v1'
    assert len(runtime['recentOpeners']) == 6
    assert len(runtime['recentQuestions']) == 6
    assert len(runtime['recentPhases']) == 8


def test_scenario_selection_rotates_fronts_without_ignoring_action_relevance():
    state = _state()
    ensure_ludic_quality_runtime(state)
    for beat in range(16):
        state['turn'] = beat
        ensure_ludic_quality_runtime(state)['gmBeatCount'] = beat
        select_scenario_material(state, action_text='Je cherche une trace, puis je questionne le témoin.', fronts=state['preparedScenario']['fronts'], leads=state['preparedScenario']['leadWeb'])
    runtime = state['ludicQualityRuntime']
    counts = [int(row.get('count') or 0) for row in runtime['frontUse'].values()]
    assert len(counts) == 4
    assert max(counts) / sum(counts) <= 0.50
    assert runtime['scenarioHandleUse']['archive']['count'] > 0
    assert runtime['scenarioHandleUse']['witness']['count'] > 0


def test_revelation_pacing_requires_time_and_distinct_engagements():
    state = _state()
    ensure_ludic_quality_runtime(state)
    stages = []
    actions = [
        'Je fouille les archives.',
        'Je questionne le témoin.',
        'J’examine la trace du paiement.',
        'J’analyse la zone technique.',
    ]
    for beat in range(18):
        state['turn'] = beat
        ensure_ludic_quality_runtime(state)['gmBeatCount'] = beat
        selected = select_scenario_material(state, action_text=actions[beat % len(actions)], fronts=state['preparedScenario']['fronts'], leads=state['preparedScenario']['leadWeb'])
        stages.append(selected['revealStage'])
    rank = {'concealed': 0, 'suggestive': 1, 'converging': 2, 'earned_partial': 3}
    assert stages[:4] == ['concealed'] * 4
    assert all(rank[b] >= rank[a] for a, b in zip(stages, stages[1:]))
    assert 'converging' in stages[10:]
    assert 'earned_partial' in stages[16:]


def test_ludic_frame_rotates_sensory_phase_and_questions_without_extra_model_call():
    state = _state()
    seen = {'sensory': set(), 'phase': set(), 'question': set()}
    for beat, action in enumerate(('Je fouille les archives.', 'Je parle au témoin.', 'Je résiste à la pression.', 'Je change de route.', 'Je rassemble les indices.', 'Je protège le témoin.')):
        state['turn'] = beat
        ensure_ludic_quality_runtime(state)['gmBeatCount'] = beat
        select_scenario_material(state, action_text=action, fronts=state['preparedScenario']['fronts'], leads=state['preparedScenario']['leadWeb'])
        frame_text = build_ludic_quality_prompt_frame(state, action_text=action, resolution=_resolution('freeform'))
        frame = state['ludicQualityRuntime']['lastPromptFrame']
        assert 'Ludic quality frame' in frame_text
        for key in seen:
            seen[key].add(frame[key])
        record_gm_beat(state, text=f"Ouverture {beat}. Invitation {beat} ?", action_text=action, resolution=_resolution('freeform'))
    assert len(seen['sensory']) >= 4
    assert len(seen['phase']) >= 3
    assert len(seen['question']) >= 3


def test_branch_detection_is_strict_enough_to_avoid_false_positive():
    assert _is_branch_action('Je quitte la piste officielle et vais ailleurs.') is True
    assert _is_branch_action('Je mets à l’épreuve cette explication au lieu de la croire.') is False
    assert _is_branch_action('Je poursuis simplement la même piste.') is False


def test_continuity_cue_preserves_boolean_and_prefers_action_relevant_fact():
    state = _state()
    state['canonicalFacts']['facts'] = {
        'consequence.location.archive': {
            'label': 'Salle des archives',
            'value': {'condition': 'forced_open', 'accessible': True, 'label': 'Salle des archives', 'transformations': ['sceau brisé']},
            'validFromEventSeq': 12,
        },
        'consequence.injury.actor': {
            'label': 'Blessure de Bram',
            'value': {'status': 'active', 'label': 'Blessure de Bram'},
            'validFromEventSeq': 13,
        },
    }
    cue = _latest_continuity_cue(state, action_text='Je retourne dans la Salle des archives.')
    assert 'Salle des archives' in cue
    assert 'accessible:true' in cue
    assert 'forced_open' in cue


def test_climax_is_not_repeated_on_every_high_pressure_beat():
    state = _state()
    state['scene'] = {'progress': 18, 'threat': 17, 'clockTarget': 20}
    phases = []
    for beat in range(8):
        state['turn'] = beat
        ensure_ludic_quality_runtime(state)['gmBeatCount'] = beat
        select_scenario_material(state, action_text='Je poursuis sous pression.', fronts=state['preparedScenario']['fronts'], leads=state['preparedScenario']['leadWeb'])
        build_ludic_quality_prompt_frame(state, action_text='Je poursuis sous pression.', resolution=_resolution('freeform'))
        phase = state['ludicQualityRuntime']['lastPromptFrame']['phase']
        phases.append(phase)
        record_gm_beat(state, text=f'Beat {beat}. Choix {beat} ?', action_text='Je poursuis sous pression.', resolution=_resolution('freeform'))
    assert phases.count('climax') >= 2
    assert phases.count('climax') < len(phases)
    assert not any(a == b == c == 'climax' for a, b, c in zip(phases, phases[1:], phases[2:]))


def test_player_projection_redacts_hidden_ludic_runtime():
    payload = {
        'state': {
            'ludicQualityRuntime': {'lastScenarioSelection': {'hidden': 'secret'}},
            'scene': {'status': 'active'},
        }
    }
    redacted = engine._redact_player_view_payload(payload)
    assert 'ludicQualityRuntime' not in redacted['state']
    assert redacted['state']['scene']['status'] == 'active'


def test_v294_qa_scripts_and_artifacts_are_shipped():
    root = Path(__file__).resolve().parents[1]
    required = [
        root / 'qa' / 'jdr_one_hour_multi_mode_playtest.py',
        root / 'qa' / 'jdr_ludic_quality_analyzer.py',
        root / 'qa' / 'render_v294_playtest_transcripts.py',
        root / 'qa' / 'run_v294_ludic_quality_campaign.sh',
        root / 'qa' / 'artifacts' / 'v294' / 'final_analysis.json',
        root / 'qa' / 'artifacts' / 'v294' / 'investigation_horror_transcript.md',
        root / 'qa' / 'artifacts' / 'v294' / 'fantasy_adventure_transcript.md',
        root / 'qa' / 'artifacts' / 'v294' / 'cyberpunk_transcript.md',
    ]
    assert all(path.exists() for path in required)
    analysis = (root / 'qa' / 'artifacts' / 'v294' / 'final_analysis.json').read_text(encoding='utf-8')
    assert '"ok": true' in analysis
    assert '"turns": 58' in analysis
    assert '"realModelQualityClaim": false' in analysis
