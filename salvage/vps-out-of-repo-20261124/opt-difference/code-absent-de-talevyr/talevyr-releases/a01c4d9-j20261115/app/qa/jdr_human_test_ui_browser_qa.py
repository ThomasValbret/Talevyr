#!/usr/bin/env python3
"""Browser QA for v297 setup and player table.

Requires a running local Graphwrite-RPG server and a JSON session fixture with:
{sessionId, seatId, actorId, token}.  Produces screenshots and a machine-readable
report.  No provider network call is made by this script.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def _visible_text(page) -> str:
    return page.locator('body').inner_text(timeout=10_000)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', default='http://127.0.0.1:8898')
    parser.add_argument('--session-file', required=True)
    parser.add_argument('--output-dir', default='qa/artifacts/v297')
    parser.add_argument('--output-json', default='')
    args = parser.parse_args()

    fixture = json.loads(Path(args.session_file).read_text(encoding='utf-8'))
    sid = str(fixture['sessionId'])
    seat = str(fixture['seatId'])
    token = str(fixture['token'])
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report: dict = {'status': 'failed', 'baseUrl': args.base_url, 'checks': {}, 'screenshots': {}}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            executable_path='/usr/bin/chromium',
            args=['--no-sandbox', '--disable-dev-shm-usage'],
        )
        context = browser.new_context(viewport={'width': 1440, 'height': 1050}, locale='fr-FR')
        page = context.new_page()
        console_errors: list[str] = []
        page_errors: list[str] = []
        page.on('console', lambda msg: console_errors.append(msg.text) if msg.type == 'error' else None)
        page.on('pageerror', lambda exc: page_errors.append(str(exc)))

        # Setup / host surface.
        page.goto(f'{args.base_url}/play', wait_until='networkidle', timeout=30_000)
        page.locator('#setup-panel').wait_for(state='visible')
        setup_box = page.locator('#setup-panel').bounding_box() or {}
        game_heading = page.get_by_role('heading', name='Choix de jeu')
        provider_heading = page.get_by_role('heading', name='IA & génération')
        report['checks']['setupLoads'] = bool(_visible_text(page).strip())
        report['checks']['setupWideDesktop'] = float(setup_box.get('width') or 0) >= 1000
        report['checks']['gameProviderSeparated'] = game_heading.count() == 1 and provider_heading.count() == 1
        report['checks']['gameBeforeProvider'] = page.evaluate("""() => {
          const a=document.querySelector('.game-intent-card'); const b=document.querySelector('.provider-domain-card');
          return !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
        }""")
        report['checks']['advancedHiddenInSimple'] = page.evaluate("""() => [
          '.provider-streaming-mode-card', '.clarification-policy-card', '.ai-launch-section'
        ].every(sel => { const el=document.querySelector(sel); return !el || getComputedStyle(el).display === 'none'; })""")
        report['checks']['legacyLaunchOptionsHiddenInSimple'] = page.evaluate("""() => {
          const el=document.querySelector('.legacy-launch-options');
          return !!el && getComputedStyle(el).display === 'none';
        }""")
        report['checks']['providerColumnReadable'] = page.evaluate("""() => {
          const grid=document.querySelector('.provider-domain-card > .simple-grid');
          if (!grid) return false;
          const columns=getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean);
          const validation=document.querySelector('#provider-validation-card');
          return columns.length === 1 && !!validation && validation.getBoundingClientRect().width > 260;
        }""")

        expected_provider = {
            'ollama': ('http://127.0.0.1:11434', ''),
            'ollama_cloud': ('https://ollama.com/api', 'OLLAMA_API_KEY'),
            'lm_studio': ('http://127.0.0.1:1234/v1', 'OPENAI_API_KEY'),
            'llama_cpp': ('http://127.0.0.1:8080/v1', 'OPENAI_API_KEY'),
            'openai_compat': ('http://127.0.0.1:1234/v1', 'OPENAI_API_KEY'),
        }
        provider_rows = {}
        for provider, expected in expected_provider.items():
            page.locator('#provider-select').select_option(provider)
            page.wait_for_timeout(80)
            actual = (
                page.locator('input[name="baseUrl"]').input_value(),
                page.locator('input[name="apiKeyEnv"]').input_value(),
            )
            provider_rows[provider] = {'actual': actual, 'expected': expected, 'ok': actual == expected}
        report['checks']['providerSwitching'] = all(row['ok'] for row in provider_rows.values())
        report['providerMatrix'] = provider_rows
        setup_shot = output_dir / 'setup_desktop.png'
        page.screenshot(path=str(setup_shot), full_page=True)
        report['screenshots']['setupDesktop'] = str(setup_shot)

        # Mobile setup.
        page.set_viewport_size({'width': 390, 'height': 844})
        page.goto(f'{args.base_url}/play', wait_until='networkidle', timeout=30_000)
        report['checks']['setupMobileNoHorizontalOverflow'] = page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2')
        setup_mobile = output_dir / 'setup_mobile.png'
        page.screenshot(path=str(setup_mobile), full_page=True)
        report['screenshots']['setupMobile'] = str(setup_mobile)

        # Waiting-room UX: exercise a real staged session persisted in the
        # same SQLite DB as the server.  No network/provider call is required.
        wait_sid = str(fixture.get('waitingSessionId') or '')
        wait_operator = str(fixture.get('waitingOperatorToken') or '')
        if wait_sid and wait_operator:
            wait_page = context.new_page()
            wait_page.on('console', lambda msg: console_errors.append(msg.text) if msg.type == 'error' else None)
            wait_page.on('pageerror', lambda exc: page_errors.append(str(exc)))
            wait_page.add_init_script(
                f"""localStorage.setItem('graphwrite_rpg_operator_capability:{wait_sid}', {json.dumps(wait_operator)});
Object.defineProperty(window, 'EventSource', {{value: undefined, configurable: true}});"""
            )
            wait_page.goto(f'{args.base_url}/play?session={wait_sid}', wait_until='domcontentloaded', timeout=30_000)
            wait_page.locator('#launch-room-panel').wait_for(state='visible', timeout=15_000)
            wait_page.wait_for_timeout(700)
            wait_text = _visible_text(wait_page)
            report['checks']['waitingRoomActualStateReadable'] = all(text in wait_text for text in (
                'Chaque étape est sauvegardée',
                'Les personnages trouvent leur place dans le monde',
                'Les résultats déjà obtenus sont conservés',
            ))
            report['checks']['waitingTechnicalDetailsCollapsed'] = wait_page.locator('.launch-technical-details').evaluate_all(
                'els => els.length > 0 && els.every(el => !el.open)'
            )
            report['checks']['waitingNoRawBackstageTerms'] = not any(term in wait_text for term in (
                'preparedScenario', 'providerOverlay', 'taskConnectors', 'promptDossier', 'hiddenTruth'
            ))
            report['checks']['waitingUsesRealServerState'] = wait_sid in wait_page.url and wait_page.url.endswith(wait_sid)
            wait_shot = output_dir / 'waiting_desktop.png'
            wait_page.screenshot(path=str(wait_shot), full_page=True)
            report['screenshots']['waitingDesktop'] = str(wait_shot)
            wait_page.set_viewport_size({'width': 390, 'height': 844})
            wait_page.reload(wait_until='domcontentloaded')
            wait_page.locator('#launch-room-panel').wait_for(state='visible', timeout=15_000)
            wait_page.wait_for_timeout(400)
            report['checks']['waitingMobileNoHorizontalOverflow'] = wait_page.evaluate(
                'document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2'
            )
            wait_mobile = output_dir / 'waiting_mobile.png'
            wait_page.screenshot(path=str(wait_mobile), full_page=True)
            report['screenshots']['waitingMobile'] = str(wait_mobile)
            wait_page.close()
        else:
            report['checks']['waitingRoomActualStateReadable'] = False
            report['checks']['waitingTechnicalDetailsCollapsed'] = False
            report['checks']['waitingNoRawBackstageTerms'] = False
            report['checks']['waitingUsesRealServerState'] = False
            report['checks']['waitingMobileNoHorizontalOverflow'] = False

        # Player table: seed the seat and opaque capability exactly as the real join flow does.
        page.evaluate(
            """({sid, seat, token}) => {
              localStorage.setItem('play_table_seat', seat);
              localStorage.setItem(`graphwrite_rpg_player_capability:${sid}`, token);
            }""",
            {'sid': sid, 'seat': seat, 'token': token},
        )
        page.set_viewport_size({'width': 1440, 'height': 1050})
        page.goto(f'{args.base_url}/table?session={sid}&seat={seat}', wait_until='domcontentloaded', timeout=30_000)
        page.locator('#table-narrative-feed').wait_for(state='visible', timeout=15_000)
        page.wait_for_timeout(800)
        table_text = _visible_text(page)
        report['checks']['tableLoads'] = bool(table_text.strip())
        report['checks']['journalClosedByDefault'] = not page.locator('#table-journal-details').evaluate('el => el.open')
        report['checks']['recoveryClosedByDefault'] = not page.locator('#table-recovery-tools').evaluate('el => el.open')
        technical = page.locator('.technical-hidden')
        report['checks']['technicalIllustrationHidden'] = technical.count() == 0 or technical.evaluate_all(
            'els => els.every(el => getComputedStyle(el).display === "none")'
        )
        report['checks']['playerCoreVisible'] = all(page.locator(sel).is_visible() for sel in (
            '#table-narrative-feed', '#table-character-sheet', '#table-player-inventory',
            '#table-player-notes', '#table-declaration-input', '#table-last-roll',
        ))
        report['checks']['accessAndLobbyControlsWithdrawnInPlay'] = (
            not page.locator('#toggle-table-join-details').is_visible()
            and not page.locator('#toggle-table-details').is_visible()
        )
        forbidden_visible = [
            'hiddenTruth', 'providerOverlay', 'preparedScenario', 'promptDossier',
            'managerCode', 'GM regie', 'Régie MJ', 'vérité cachée :',
        ]
        lowered = table_text.lower()
        report['checks']['noVisibleGmBackstage'] = not any(token.lower() in lowered for token in forbidden_visible)

        # Theme is user-controlled.
        theme_results = {}
        for theme in ('parchment', 'orbital', 'obsidian'):
            page.locator('#table-theme-select').select_option(theme)
            page.wait_for_timeout(50)
            actual = page.locator('body').get_attribute('data-table-theme')
            theme_results[theme] = actual == theme
        report['checks']['themesUserControlled'] = all(theme_results.values())
        report['themeResults'] = theme_results

        # Notes persist locally and do not touch the server.
        note = 'v297 note locale — témoin, promesse et piste secondaire'
        page.locator('#table-player-notes').fill(note)
        page.wait_for_timeout(500)
        page.reload(wait_until='domcontentloaded')
        page.locator('#table-player-notes').wait_for(state='visible')
        page.wait_for_timeout(500)
        report['checks']['notesPersistLocally'] = page.locator('#table-player-notes').input_value() == note

        # Dice visibly roll on the table.
        page.locator('[data-free-roll-formula="1d20"]').click()
        page.wait_for_timeout(250)
        die_count = page.locator('#table-free-roll-tray .die').count()
        report['checks']['diceRollOnTable'] = die_count >= 1
        report['diceCount'] = die_count

        # The player API view itself must not contain backstage state.
        response = context.request.get(
            f'{args.base_url}/api/play/sessions/{sid}/view?actorId={fixture.get("actorId", "")}&seatId={seat}',
            headers={'X-Table-Capability': token},
        )
        response_text = response.text()
        report['checks']['playerViewAuthorized'] = response.ok
        report['checks']['playerViewBackstageAbsent'] = response.ok and not any(
            token_name in response_text
            for token_name in ('"preparedScenario"', '"promptDossier"', '"hiddenTruth"', '"campaignFoundry"')
        )
        lobby_response = context.request.get(f'{args.base_url}/api/play/sessions/{sid}/lobby')
        lobby_text = lobby_response.text()
        report['checks']['publicLobbyBackstageAbsent'] = lobby_response.ok and not any(
            token_name in lobby_text
            for token_name in ('"preparedScenario"', '"promptDossier"', '"hiddenTruth"', '"campaignFoundry"', '"worldFoundry"')
        )
        sync_response = context.request.get(f'{args.base_url}/api/play/sessions/{sid}/sync')
        sync_text = sync_response.text()
        report['checks']['publicSyncBackstageAbsent'] = sync_response.ok and not any(
            token_name in sync_text
            for token_name in ('"preparedScenario"', '"promptDossier"', '"hiddenTruth"', '"campaignFoundry"', '"secret_gm_roll"', 'Résolution secrète MJ')
        )

        table_shot = output_dir / 'table_desktop.png'
        page.screenshot(path=str(table_shot), full_page=True)
        report['screenshots']['tableDesktop'] = str(table_shot)

        page.set_viewport_size({'width': 390, 'height': 844})
        page.reload(wait_until='domcontentloaded')
        page.wait_for_timeout(600)
        report['checks']['tableMobileNoHorizontalOverflow'] = page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2')
        table_mobile = output_dir / 'table_mobile.png'
        page.screenshot(path=str(table_mobile), full_page=True)
        report['screenshots']['tableMobile'] = str(table_mobile)

        report['consoleErrors'] = console_errors
        report['pageErrors'] = page_errors
        report['checks']['noBrowserErrors'] = not console_errors and not page_errors
        browser.close()

    report['status'] = 'ok' if all(report['checks'].values()) else 'failed'
    output_json = Path(args.output_json) if args.output_json else output_dir / 'browser_qa.json'
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] == 'ok' else 1


if __name__ == '__main__':
    raise SystemExit(main())
