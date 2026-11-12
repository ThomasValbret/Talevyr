from __future__ import annotations

import json

import qa.cost_telemetry as telemetry
from qa.cost_telemetry import CostRun, JsonlQueue, make_attempt_event, record_provider_attempt_from_environment


def _run(tmp_path, run_id='run-001'):
    return CostRun(run_id=run_id, runner_id='talevyr-qa', scenario='Nacre recipe', spool=tmp_path)


def _attempt(run, attempt_id='attempt-001'):
    return run.record_attempt(
        attempt_id=attempt_id,
        role='gm_presenter', step_id='turn-0007-gm_presenter',
        provider='openai', model='gpt-6-luna', mode='default', status='completed',
        provider_request_id='chatcmpl-test-123',
        usage={
            'prompt_tokens': 120, 'completion_tokens': 40,
            'prompt_tokens_details': {'cached_tokens': 30, 'cache_write_tokens': 15},
            'completion_tokens_details': {'reasoning_tokens': 12},
        },
    )


def test_outage_keeps_batch_then_acknowledged_flush_removes_pending_file(tmp_path):
    run = _run(tmp_path)
    event = _attempt(run)
    run.finalize('# Rapport expurgé\nRecette terminée.', incomplete=False)
    assert run.path.exists()  # persisted before any send attempt
    assert event['usage'] == {
        'input_tokens': 120, 'cached_input_tokens': 30,
        'cache_write_input_tokens': 15, 'output_tokens': 40, 'reasoning_tokens': 12,
    }

    def unavailable(*_):
        raise OSError('collector unavailable')

    failed = run.flush(endpoint='https://costs.example/write', write_token='write-only-test', sender=unavailable)
    assert failed == {'sent': False, 'reason': 'OSError', 'queued': True}
    assert run.path.exists()

    def accepted(endpoint, headers, body):
        assert endpoint == 'https://costs.example/write'
        assert headers['Authorization'] == 'Bearer write-only-test'
        payload = json.loads(body)
        assert payload['schema_version'] == '2' and payload['project_id'] == 'talevyr'
        assert len(payload['attempts']) == 1
        assert payload['attempts'][0]['attempt_id'] == 'attempt-001'
        assert payload['attempts'][0]['prompt_tokens'] == 120
        assert payload['report_markdown'].startswith('# Rapport')
        return 200, json.dumps({'ok': True, 'kind': 'run_batch', 'run_id': 'run-001', 'duplicated': False, 'report_url': '/r/run-001', 'attempts':[{'attempt_id':'attempt-001','report_step_url':'/r/run-001#step-turn-0007-gm_presenter','io_page_url':'/r/run-001/steps/turn-0007-gm_presenter/io'}]}).encode()

    ok = run.flush(endpoint='https://costs.example/write', write_token='write-only-test', sender=accepted)
    assert ok['sent'] is True and ok['events'] == 1
    assert ok['report_url'] == '/r/run-001'
    assert ok['duplicated'] is False
    assert ok['attempts'][0]['io_page_url'].endswith('/io')
    assert not run.path.exists()
    assert run.acked_path.exists()
    assert run.flush(endpoint='https://costs.example/write', write_token='write-only-test', sender=unavailable)['already_acknowledged'] is True


def test_lost_ack_retry_reuses_identical_batch_and_dedupes_report_and_attempt(tmp_path):
    run = _run(tmp_path, 'run-retry')
    _attempt(run, 'attempt-stable')
    run.finalize('# Rapport unique\nUne action réussie.', incomplete=False)
    accepted_by_collector = {}
    first_body = []

    def accepts_then_loses_ack(endpoint, headers, body):
        key = headers['Idempotency-Key']
        payload = json.loads(body)
        first_body.append(body)
        if key not in accepted_by_collector:
            accepted_by_collector[key] = payload
        if len(first_body) == 1:
            raise TimeoutError('ack lost after collector accepted the batch')
        return 200, json.dumps({'ok': True, 'kind': 'run_batch', 'run_id': 'run-retry', 'duplicated': True}).encode()

    assert run.flush(endpoint='https://costs.example/write', write_token='write-only-test', sender=accepts_then_loses_ack)['queued'] is True
    assert run.path.exists()
    assert run.flush(endpoint='https://costs.example/write', write_token='write-only-test', sender=accepts_then_loses_ack)['sent'] is True
    assert first_body[0] == first_body[1]
    payload = accepted_by_collector['talevyr:run-retry']
    assert payload['report_markdown'].count('# Rapport unique') == 1
    assert len(payload['attempts']) == 1
    assert [row['attempt_id'] for row in payload['attempts']] == ['attempt-stable']


def test_event_whitelists_metadata_redacts_report_and_missing_usage_is_null(tmp_path):
    event = make_attempt_event(
        project='Talevyr', runner_id='runner', run_id='batch', attempt_id='attempt',
        scenario='Enquête', role='npc_director', step_id='scene-02-npc',
        provider='openai', model='gpt-5-nano', mode='default', status='provider_error',
        provider_request_id=None, usage=None,
        content={'system_prompt':'Préfixe privé', 'user_prompt':'Action claire', 'response':'Issue française.'},
    )
    assert event['usage'] is None
    assert event['custom_id'] is None  # unrecognized extras cannot leak into the schema
    assert event['prompt']=='Préfixe privé\n\nAction claire' and event['response']=='Issue française.'

    run = _run(tmp_path, 'run-redact')
    event = run.record_attempt(
        attempt_id='batch-attempt', role='scenario_plan', step_id='prep-01',
        provider='openai', model='gpt-6-luna', mode='default', status='completed',
        provider_request_id='req-2', usage=None, custom_id='batch-job-99',
        prompt='must never be copied', response='must never be copied', api_key='never',
        content={'system_prompt':'system sk-proj-abcdefghijklmnop', 'user_prompt':'user Bearer top-secret', 'response':'OPENAI_API_KEY=very-secret La scène avance.'},
    )
    run.finalize('# Plan\nclé sk-proj-abcdefghijklmnop Bearer secret-token', incomplete=True)
    batch = json.loads(run.path.read_text())
    assert batch['incomplete'] is True
    assert batch['events'][0]['custom_id'] == 'batch-job-99'
    assert batch['events'][0]['prompt']=='system [redacted]\n\nuser [redacted]'
    assert batch['events'][0]['response']=='[redacted] La scène avance.'
    assert batch['events'][0]['usage'] is None
    assert 'sk-proj-' not in batch['report']['content']
    assert 'Bearer secret-token' not in batch['report']['content']


def test_flush_pending_cli_sends_only_finalized_runs_and_keeps_unacked(tmp_path, monkeypatch, capsys):
    ready = _run(tmp_path, 'ready-run')
    assert ready.queue_path == tmp_path/'ai_cost_queue.jsonl'
    _attempt(ready, 'attempt-flush')
    ready.finalize('# Rapport\nExpurgé.', incomplete=True)
    waiting = _run(tmp_path, 'waiting-run')
    sent = []
    monkeypatch.setenv('CHIASME_AI_COST_INGEST_URL', 'https://costs.example/write')
    monkeypatch.setenv('CHIASME_AI_COST_WRITE_TOKEN', 'write-only-test')
    monkeypatch.setenv('CHIASME_AI_COST_QUEUE_PATH', str(tmp_path/'queue.jsonl'))

    def post(endpoint, headers, body):
        sent.append(json.loads(body))
        return 200, json.dumps({'ok': True, 'kind': 'run_batch', 'run_id': sent[-1]['run_id']}).encode()

    monkeypatch.setattr(telemetry, '_https_post', post)
    assert telemetry.main(['--flush-pending', '--spool', str(tmp_path)]) == 2
    assert len(sent) == 1 and sent[0]['status'] == 'incomplete'
    assert waiting.path.exists()  # an incomplete runner can still attach its report
    assert ready.acked_path.exists() and not ready.path.exists()


def test_runner_bridge_persists_each_attempt_only_when_explicitly_enabled(tmp_path, monkeypatch):
    monkeypatch.setenv('CHIASME_COSTS_RUNNER', '1')
    monkeypatch.setenv('CHIASME_COSTS_RUN_ID', 'runner-bridge')
    monkeypatch.setenv('CHIASME_COSTS_RUNNER_ID', 'talevyr-ci')
    monkeypatch.setenv('CHIASME_COSTS_SCENARIO', 'Partie de recette')
    monkeypatch.setenv('CHIASME_COSTS_SPOOL', str(tmp_path))
    event = record_provider_attempt_from_environment(
        turn=3, role='gm_presenter', attempt_id='request-attempt-3',
        provider='openai', model='gpt-6-luna', mode='default', status='completed',
        provider_request_id='req-safe-id', usage={'prompt_tokens': 31, 'completion_tokens': 9},
        step_id='partie-1-tour-03', content={'system_prompt':'MJ français', 'user_prompt':'Action', 'response':'Conséquence.'},
    )
    path=tmp_path/'talevyr.runner-bridge.pending.json'
    batch=json.loads(path.read_text())
    assert event['attempt_id']=='request-attempt-3'
    assert batch['events'][0]['step_id']=='partie-1-tour-03'
    assert batch['events'][0]['usage']['input_tokens']==31
    assert batch['events'][0]['response']=='Conséquence.'

    monkeypatch.delenv('CHIASME_COSTS_RUNNER')
    monkeypatch.setenv('CHIASME_COSTS_RUN_ID', 'disabled-run')
    assert record_provider_attempt_from_environment(
        turn=0, role='gm_presenter', attempt_id='unused', provider='openai', model='gpt-6-luna',
        mode='default', status='completed', provider_request_id=None, usage=None,
    ) is None
    assert not (tmp_path/'Talevyr.disabled-run.pending.json').exists()


def test_adapter_without_engine_scope_is_still_recorded_for_opted_in_runner(tmp_path, monkeypatch):
    import branch_demo.providers as providers
    monkeypatch.setenv('CHIASME_COSTS_RUNNER', '1')
    monkeypatch.setenv('CHIASME_COSTS_RUN_ID', 'adapter-run')
    monkeypatch.setenv('CHIASME_COSTS_SPOOL', str(tmp_path))
    monkeypatch.setenv('CHIASME_COSTS_STEP_ID', 'connection-probe')
    monkeypatch.setattr(providers, '_call_chat_provider_impl', lambda **kwargs: {
        'text':'Réponse de test.', 'provider':'openai', 'model':'gpt-6-luna',
        'serviceTier':'default', 'providerRequestId':'req-probe',
        'usage':{'prompt_tokens':6,'completion_tokens':3},
    })
    providers.call_chat_provider(provider='openai', model='gpt-6-luna', system_prompt='system', user_prompt='probe')
    batch=json.loads((tmp_path/'talevyr.adapter-run.pending.json').read_text())
    assert batch['events'][0]['role']=='provider_call'
    assert batch['events'][0]['step_id']=='connection-probe'
    assert batch['events'][0]['provider_request_id']=='req-probe'
    assert batch['events'][0]['response']=='Réponse de test.'


def test_jsonl_queue_enqueue_is_idempotent_and_flush_retains_until_valid_ack(tmp_path):
    queue = JsonlQueue(tmp_path/'ai_cost_queue.jsonl')
    payload = {
        'schema_version':'2', 'project_id':'talevyr', 'run_id':'same-run', 'runner':'talevyr-qa',
        'server':'test-vps', 'status':'incomplete', 'report_markdown':'# Interrompu',
        'attempts':[{'attempt_id':'stable-attempt', 'scenario':'Nacre', 'role':'gm', 'step_id':'s1',
                     'provider':'openai', 'model':'gpt-6-luna', 'mode':'standard', 'status':'completed',
                     'prompt_tokens':10, 'completion_tokens':4, 'meta':{}}],
        'isolation_marker':'', 'meta':{},
    }
    queue.enqueue(payload)
    queue.enqueue(payload)
    assert len(queue.path.read_text().splitlines()) == 1
    sent = []

    def lost_ack(_endpoint, _headers, body):
        sent.append(body)
        raise TimeoutError('ack lost')

    result = queue.flush(project='talevyr', endpoint='https://costs.example/ingest', write_token='write-only', sender=lost_ack)
    assert result['sent_run_ids'] == [] and queue.path.exists()

    def acknowledged(_endpoint, headers, body):
        sent.append(body)
        assert headers['Idempotency-Key'] == 'talevyr:same-run'
        return 200, json.dumps({'ok':True, 'kind':'run_batch', 'run_id':'same-run', 'duplicated':True}).encode()

    result = queue.flush(project='talevyr', endpoint='https://costs.example/ingest', write_token='write-only', sender=acknowledged)
    assert result['sent_run_ids'] == ['same-run']
    assert result['receipts']['same-run']['duplicated'] is True
    assert sent[0] == sent[1]
    assert queue.path.read_text() == ''
