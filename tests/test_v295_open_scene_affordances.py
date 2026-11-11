from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import branch_demo.engine as engine
from branch_demo.ludic_quality import ensure_ludic_quality_runtime
from branch_demo.scene_affordances import (
    apply_gm_opportunity_directives,
    build_scene_opportunity_prompt_frame,
    capture_player_interest,
    ensure_scene_opportunity_runtime,
    narrative_length_target,
    record_scene_opportunity_beat,
    scene_opportunity_summary,
    split_gm_opportunity_directives,
)


def _resolution(action: str = 'search', outcome: str = 'success') -> SimpleNamespace:
    return SimpleNamespace(
        action_kind=action,
        outcome=outcome,
        guidance='La situation avance sans fermer les voies latérales.',
        roll=None,
        details={},
        progress_delta=1,
        threat_delta=0,
    )


def _state(*, profile: str = 'balanced') -> dict:
    fronts = [
        {'name': 'Archives', 'drive': 'effacer les preuves'},
        {'name': 'Témoins', 'drive': 'isoler les témoins'},
    ]
    leads = [
        {
            'id': 'lead_register',
            'kind': 'record_anomaly',
            'front': 'Archives',
            'playerView': 'Un registre porte trois numéros grattés sous une réparation récente.',
        },
        {
            'id': 'lead_witness',
            'kind': 'witness',
            'front': 'Témoins',
            'playerView': 'Une lingère change de trajet chaque fois que la cloche sonne treize fois.',
        },
    ]
    return {
        'turn': 3,
        'meta': {'generationCostProfile': profile, 'language': 'fr'},
        'config': {
            'language': 'fr',
            'generationCostPolicy': {'profile': profile},
            'sceneOpportunityPolicy': {'enabled': True},
            'behaviorPolicy': {'gmBranchPolicy': 'follow_player_branch', 'gmFailurePolicy': 'commit_consequence'},
        },
        'ruleSystem': {'id': 'graphwrite_investigation', 'mode': 'freeform', 'gmDoctrine': {}},
        'scene': {
            'id': 'scene_archives',
            'location': 'Salle des archives municipales',
            'objective': 'Comprendre qui modifie les registres.',
            'danger': 'Les témoins peuvent être déplacés.',
            'status': 'active',
            'progress': 2,
            'threat': 1,
            'clockTarget': 12,
        },
        'content': {
            'world': {
                'id': 'world_industrial',
                'title': 'La Ville Grise',
                'worldFoundry': {
                    'regions': [
                        {
                            'name': 'Quartier des administrations',
                            'pressure': 'les dossiers officiels sont continuellement réécrits',
                            'landmark': 'la conduite pneumatique condamnée',
                        }
                    ],
                    'factions': [
                        {
                            'name': 'Inspection sanitaire',
                            'method': 'scellés identiques posés à des heures incompatibles',
                        }
                    ],
                    'meetingAffordances': [
                        {
                            'kind': 'public_counter',
                            'site': 'guichet des copies',
                            'playerFacingUse': 'Le guichet des copies permet de comparer les demandes ordinaires aux accès réservés.',
                        }
                    ],
                },
            },
            'ruleset': {'id': 'graphwrite_investigation', 'title': 'Graphwrite Investigation'},
            'scenario': {'title': 'Les Registres qui saignent'},
        },
        'automaticGameGeneration': {
            'completeMinimum': True,
            'intent': {
                'gameTypes': ['investigation', 'horror'],
                'settingGenre': 'realistic',
            },
        },
        'preparedScenario': {
            'fronts': fronts,
            'leadWeb': leads,
            'entryFrames': [
                {
                    'kind': 'open_room',
                    'site': 'Salle des archives municipales',
                    'playerFacingFrame': 'Des employés rangent des dossiers autour d’une conduite pneumatique déclarée hors service.',
                }
            ],
            'activeFront': fronts[0],
            'hiddenTruth': 'La direction déplace les dossiers avant chaque inspection.',
            'genreSpecialization': {'version': 'v295-test'},
        },
        'history': [
            {
                'type': 'gm',
                'speaker': 'MJ',
                'text': 'Sous le guichet, une plaque de cuivre porte une réparation plus récente que le meuble. La conduite pneumatique condamnée vibre une seule fois, sans que personne ne lève les yeux.',
            }
        ],
        'actors': {'humans': [], 'aiPlayers': [], 'npcs': []},
        'canonicalFacts': {'facts': {}},
        'lastMemoryContext': {'summaryText': ''},
        'promptDossier': {'language': 'fr', 'preparedScenarioSummary': 'Enquête ouverte dans les archives.'},
    }


def test_open_scene_frame_exposes_scene_world_action_and_ambient_sources() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 4
    text = build_scene_opportunity_prompt_frame(
        state,
        action_text='Je compare les registres et déplace le chariot pour voir ce qu’il cache.',
        resolution=_resolution('search', 'mixed success'),
        phase='exploration',
    )
    frame = state['sceneOpportunityRuntime']['lastFrame']
    sources = {row['source'] for row in frame['affordances']}
    assert 'Open scene field' in text
    assert 'world' in sources
    assert 'player_consequence' in sources
    assert sources & {'scene', 'prepared_scene'}
    assert len(sources) >= 3
    assert frame['narrative']['questionRequired'] is False


def test_narrative_targets_are_substantially_longer_without_making_economy_a_stub() -> None:
    freeform = narrative_length_target(_state(profile='balanced'), phase='development', action_kind='freeform')
    economy = narrative_length_target(_state(profile='economy'), phase='development', action_kind='freeform')
    rich = narrative_length_target(_state(profile='rich'), phase='revelation', action_kind='freeform')
    assert freeform['minWords'] >= 170
    assert economy['minWords'] >= 110
    assert rich['minWords'] > freeform['minWords']
    assert freeform['questionRequired'] is False


def test_player_can_reopen_a_detail_from_previous_gm_narration() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 5
    state['history'][-1]['text'] = 'Près de la fenêtre, une tasse verte ébréchée reste chaude alors que le bureau est vide depuis le matin.'
    detail = capture_player_interest(
        state,
        action_text='Je reviens sur la tasse verte ébréchée et je vérifie pourquoi elle est encore chaude.',
        beat=5,
    )
    assert detail is not None
    assert detail['source'] == 'emergent_narration'
    assert detail['interestCount'] == 1
    assert 'tasse verte' in detail['summary'].lower()


def test_structured_ai_boilerplate_does_not_fake_repeated_interest() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 5
    build_scene_opportunity_prompt_frame(
        state,
        action_text='PJ-1 choisit search en tenant compte de la dernière conséquence et des autres membres du groupe.',
        resolution=_resolution('search', 'success'),
        phase='exploration',
    )
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 6
    build_scene_opportunity_prompt_frame(
        state,
        action_text='PJ-2 choisit observe en tenant compte de la dernière conséquence et des autres membres du groupe.',
        resolution=_resolution('observe', 'success'),
        phase='exploration',
    )
    consequences = [
        row for row in state['sceneOpportunityRuntime']['details'].values()
        if isinstance(row, dict) and row.get('source') == 'player_consequence'
    ]
    assert consequences
    assert all(int(row.get('interestCount') or 0) == 0 for row in consequences)


def test_one_ambient_interest_does_not_automatically_create_a_side_quest() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 6
    build_scene_opportunity_prompt_frame(
        state,
        action_text='Je cherche une incohérence dans le registre.',
        resolution=_resolution(),
        phase='exploration',
    )
    runtime = state['sceneOpportunityRuntime']
    ambient = next(row for row in runtime['details'].values() if row.get('source') == 'ambient')
    ambient['interestCount'] = 1
    ambient['status'] = 'engaged'
    result = apply_gm_opportunity_directives(
        state,
        [{'detailId': ambient['id'], 'disposition': 'side_thread', 'title': 'Le décalage discret', 'reason': 'premier intérêt'}],
        public_text=ambient['summary'],
        action_text='Je regarde ce détail.',
    )
    assert result[0]['applied'] is False
    assert scene_opportunity_summary(state)['activeThreadCount'] == 0


def test_repeated_interest_can_promote_an_optional_thread_without_making_it_canonical() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 7
    build_scene_opportunity_prompt_frame(
        state,
        action_text='Je fouille les copies ordinaires.',
        resolution=_resolution(),
        phase='exploration',
    )
    runtime = state['sceneOpportunityRuntime']
    ambient = next(row for row in runtime['details'].values() if row.get('source') == 'ambient')
    ambient['interestCount'] = 2
    ambient['status'] = 'engaged'
    # Offer it in the current frame so the same-call GM may disposition it.
    runtime['lastFrame']['affordances'][0] = {
        'id': ambient['id'], 'source': 'ambient', 'kind': ambient['kind'],
        'cue': ambient['summary'], 'status': 'engaged', 'interest': 2, 'linkedFront': '',
    }
    state['sceneOpportunityRuntime'] = runtime
    result = apply_gm_opportunity_directives(
        state,
        [{'detailId': ambient['id'], 'disposition': 'side_thread', 'title': 'L’horloge décalée', 'reason': 'les joueurs y reviennent'}],
        public_text='L’horloge décalée mène à une salle de service, sans promettre de lien avec le mystère central.',
        action_text='Je retourne examiner l’horloge décalée.',
    )
    summary = scene_opportunity_summary(state)
    assert result[0]['applied'] is True
    assert summary['activeThreadCount'] == 1
    thread = next(iter(state['sceneOpportunityRuntime']['threads'].values()))
    assert thread['scope'] == 'optional_side_thread'
    assert thread['optional'] is True
    assert thread['canonical'] is False


def test_hidden_opportunity_directive_is_removed_from_public_text() -> None:
    public, directives = split_gm_opportunity_directives(
        'Le cuivre vibre et un employé recule sans commentaire.\n'
        '<gm_opportunities>[{"detailId":"detail_1","disposition":"deepen","reason":"intérêt joueur"}]</gm_opportunities>'
    )
    assert '<gm_opportunities>' not in public
    assert len(directives) == 1
    assert directives[0]['disposition'] == 'deepen'


def test_recorded_beat_tracks_length_question_and_affordance_use() -> None:
    state = _state()
    ensure_ludic_quality_runtime(state)['gmBeatCount'] = 8
    build_scene_opportunity_prompt_frame(
        state,
        action_text='Je déplace le chariot.',
        resolution=_resolution('interact', 'success'),
        phase='development',
    )
    offered = state['sceneOpportunityRuntime']['lastFrame']['affordances'][0]
    text = (offered['cue'] + ' ' + ('La salle reste ouverte à plusieurs approches. ' * 35)).strip()
    beat = record_scene_opportunity_beat(
        state,
        text=text,
        action_text='Je déplace le chariot.',
        resolution=_resolution('interact', 'success'),
    )
    assert beat['wordCount'] >= 150
    assert beat['endedWithQuestion'] is False
    assert offered['id'] in beat['usedDetailIds']


def test_prompt_integration_is_local_and_adds_no_provider_call(monkeypatch) -> None:
    state = _state()
    calls = {'count': 0}

    def forbidden_provider(**kwargs):
        calls['count'] += 1
        raise AssertionError('scene-affordance construction must not call a provider')

    monkeypatch.setattr(engine, 'call_chat_provider', forbidden_provider)
    prompt = engine._llm_user_prompt(
        state,
        actor={'role': 'investigator', 'biography': 'Archiviste.'},
        actor_name='Alice',
        action_text='Je déplace le chariot puis j’examine la conduite condamnée.',
        resolution=_resolution('search', 'success'),
        memory_context={'summaryText': ''},
    )
    assert calls['count'] == 0
    assert 'Open scene field' in prompt
    assert '2-4 substantial' in prompt
    assert 'Do not force a final question' in prompt


def test_player_projection_hides_scene_opportunity_runtime() -> None:
    payload = {
        'state': {
            'sceneOpportunityRuntime': {
                'threads': {'thread_1': {'title': 'Fil caché', 'summary': 'backstage'}},
            },
            'scene': {'status': 'active'},
        }
    }
    redacted = engine._redact_player_view_payload(payload)
    assert 'sceneOpportunityRuntime' not in redacted['state']
    assert redacted['state']['scene']['status'] == 'active'


def test_v295_scripts_and_artifacts_are_shipped() -> None:
    root = Path(__file__).resolve().parents[1]
    required = [
        root / 'qa' / 'jdr_open_scene_affordance_playtest.py',
        root / 'qa' / 'jdr_open_scene_affordance_analyzer.py',
        root / 'qa' / 'render_v295_open_scene_transcripts.py',
        root / 'qa' / 'run_v295_open_scene_campaign.sh',
        root / 'qa' / 'artifacts' / 'v295' / 'final_analysis.json',
        root / 'qa' / 'artifacts' / 'v295' / 'investigation_open_scene_transcript.md',
        root / 'qa' / 'artifacts' / 'v295' / 'fantasy_open_scene_transcript.md',
        root / 'qa' / 'artifacts' / 'v295' / 'cyberpunk_open_scene_transcript.md',
    ]
    assert all(path.exists() for path in required)
    analysis = (root / 'qa' / 'artifacts' / 'v295' / 'final_analysis.json').read_text(encoding='utf-8')
    assert '"ok": true' in analysis
    assert '"realModelQualityClaim": false' in analysis
