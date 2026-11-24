"""Remote table client. Standard library only; never imports the game engine.

The server remains authoritative for identity, visibility, rolls and mutations.
No automatic retry of a write after an ambiguous network failure.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import ipaddress
import json
import os
from pathlib import Path
import sys
import time
from urllib import error, parse, request
import uuid


class ConsoleError(Exception):
    pass


class ApiError(ConsoleError):
    def __init__(self, status, detail):
        self.status, self.detail = status, str(detail)
        super().__init__(f'HTTP {status} : {self.detail}')


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # Never forward credentials or replay a write at another URL.


def safe_server(value):
    url = parse.urlsplit(value)
    host = url.hostname or ''
    try:
        local = ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = host == 'localhost'
    if not host or url.username or url.password or url.query or url.fragment:
        raise ConsoleError('Adresse serveur invalide ; fournissez une origine sans identifiants ni paramètres.')
    if url.path not in ('', '/') or url.scheme not in ('http', 'https'):
        raise ConsoleError('Adresse attendue : https://votre-domaine ou http://127.0.0.1:8000.')
    if url.scheme == 'http' and not local:
        raise ConsoleError('Une connexion distante doit utiliser HTTPS.')
    return value.rstrip('/')


def redact(value):
    if isinstance(value, dict):
        return {k: '[masqué]' if k.lower() in {'token', 'managercode', 'joincode', 'password', 'secret', 'apikey'}
                else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def clean_terminal(value):
    # Escape sequences from generated prose must never control the terminal.
    return ''.join(c for c in str(value) if c in '\n\t' or (ord(c) >= 32 and not 127 <= ord(c) <= 159))


class TableClient:
    def __init__(self, server, session, actor='', *, token='', gate_user='', gate_password='', timeout=180):
        self.server = safe_server(server)
        self.session, self.actor, self.token = session, actor, token
        self.seat, self.revision = '', None
        self.timeout = timeout
        self.opener = request.build_opener(NoRedirect())
        self.gate = ''
        if gate_user:
            if ':' in gate_user:
                raise ConsoleError('Le nom d’accès privé ne peut pas contenir deux-points.')
            self.gate = 'Basic ' + base64.b64encode(f'{gate_user}:{gate_password}'.encode()).decode()

    def url(self, suffix):
        return self.server + '/api/play/sessions/' + parse.quote(self.session, safe='') + suffix

    def headers(self):
        result = {'Accept': 'application/json'}
        if self.token:
            result['X-Table-Capability'] = self.token
        if self.gate:
            result['Authorization'] = self.gate
        return result

    def call(self, suffix, body=None, *, command_id=None):
        headers = self.headers()
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
        if data is not None:
            headers['Content-Type'] = 'application/json'
        if command_id:
            headers.update({'X-Command-Id': command_id, 'X-Expected-Revision': str(self.revision)})
        req = request.Request(self.url(suffix), data=data, headers=headers)
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                result = json.load(response)
        except error.HTTPError as exc:
            # Validation responses can echo a submitted password; only use detail.
            try:
                payload = json.load(exc)
                detail = payload.get('detail')
                if not isinstance(detail, str):
                    detail = 'Requête refusée par le serveur.'
            except (ValueError, AttributeError):
                detail = 'Requête refusée par le serveur ou la passerelle.'
            raise ApiError(exc.code, detail) from None
        except (error.URLError, TimeoutError, OSError, ValueError):
            text = 'Connexion interrompue ou réponse illisible.'
            if data is not None:
                text += ' Résultat incertain : consultez /voir avant de renvoyer cette commande.'
            raise ConsoleError(text) from None
        revision = result.get('authority', {}).get('revision') if isinstance(result, dict) else None
        if revision is not None:
            self.revision = max(self.revision or 0, int(revision))
        return result

    def join(self, name, code):
        result = self.call('/lobby/join', {'seatName': name, 'password': code, 'actorId': self.actor})
        self.token = result['playerCapability']['token']
        self.actor = result['joinedActorId']
        self.seat = result['joinedSeatId']
        return result

    def authorize_manager(self, code):
        result = self.call('/authorize-manager', {'managerCode': code})
        self.token = result['operatorCapability']['token']
        return result

    def view(self):
        return self.call('/view?' + parse.urlencode({'actorId': self.actor, 'seatId': self.seat}))

    def command(self, suffix, body):
        if self.revision is None:
            self.view()
        cid = 'console-' + uuid.uuid4().hex
        for attempt in range(4):
            try:
                return self.call(suffix, body, command_id=cid)
            except ApiError as exc:
                retryable = exc.status == 409 and ('stale session revision' in exc.detail.lower()
                                                   or 'session is executing command' in exc.detail.lower())
                if not retryable or attempt == 3:
                    raise
                time.sleep(0.5 * (attempt + 1))
                self.view()

    def roll(self, request_id=''):
        pending = self.view().get('view', {}).get('pendingRollRequests', [])
        pending = [r for r in pending if r.get('actorId') == self.actor]
        if request_id:
            pending = [r for r in pending if r.get('id') == request_id]
        if len(pending) != 1:
            raise ConsoleError('Indiquez /des identifiant si plusieurs jets sont demandés ; aucun jet ne sera inventé.')
        row = pending[0]
        return self.command('/roll', {'actorId': self.actor, 'requestId': row['id'], 'formula': row['formula']})

    def events(self, since=0, limit=900):
        """One SSE connection; callers reconnect with the last observed seq."""
        suffix = '/turn/stream?' + parse.urlencode({'since': since, 'limit': limit})
        headers = self.headers() | {'Accept': 'text/event-stream'}
        req = request.Request(self.url(suffix), headers=headers)
        try:
            with self.opener.open(req, timeout=30) as stream:
                fields = []
                for raw in stream:
                    line = raw.decode('utf-8').rstrip('\r\n')
                    if line.startswith('data:'):
                        fields.append(line[5:].lstrip())
                    elif not line and fields:
                        yield json.loads('\n'.join(fields))
                        fields = []
        except error.HTTPError as exc:
            raise ApiError(exc.code, 'Flux de progression inaccessible.') from None
        except (error.URLError, OSError, ValueError):
            raise ConsoleError('Flux interrompu ; /suivre peut reprendre avec le dernier numéro reçu.') from None


def own_actor(client, snapshot):
    return next((a for group in snapshot.get('state', {}).get('actors', {}).values() if isinstance(group, list)
                 for a in group if a.get('id') == client.actor), {})


def execute(client, line):
    text = line.strip()
    if not text:
        return {}
    if not text.startswith('/'):
        return client.command('/action', {'actorId': client.actor, 'text': text})
    operation, _, rest = text.partition(' ')
    rest = rest.strip()
    if operation == '/voir':
        return client.view()
    if operation in {'/fiche', '/sac', '/savoirs'}:
        snapshot = client.view()
        if operation == '/savoirs':
            return {'knowledge': snapshot.get('view', {}).get('knowledge', {})}
        actor = own_actor(client, snapshot)
        return {'character': actor} if operation == '/fiche' else {'inventory': actor.get('inventory', []), 'equipment': actor.get('equipment', {})}
    if operation == '/des':
        return client.roll(rest)
    if operation == '/fin':
        return client.command('/round/yield', {'actorId': client.actor})
    if operation == '/question':
        if not rest:
            raise ConsoleError('Écrivez votre question après /question.')
        return client.command('/round/question', {'actorId': client.actor, 'text': rest})
    if operation == '/partager':
        if not rest:
            raise ConsoleError('Indiquez l’identifiant de la réponse à partager.')
        return client.command('/round/share', {'actorId': client.actor, 'answerId': rest})
    if operation == '/pause':
        if rest not in ('oui', 'non'):
            raise ConsoleError('Utilisez /pause oui ou /pause non.')
        return client.command('/round/automation', {'actorId': client.actor, 'enabled': rest == 'non'})
    if operation == '/ia':
        return client.command('/round/auto', {'actorId': client.actor})
    if operation == '/sauver':
        if not rest:
            raise ConsoleError('Indiquez un nom après /sauver (réservé à l’hôte).')
        return client.command('/save', {'slotName': rest})
    raise ConsoleError('Commande inconnue. /aide affiche les commandes.')


HELP = ('Écrivez librement pour agir ou parler.\n'
        '/voir · /fiche · /sac · /savoirs · /question texte · /partager id\n'
        '/des [id] : lancer un jet demandé, uniquement à votre initiative\n'
        '/fin : laisser la main · /pause oui|non · /ia : une initiative IA\n'
        '/sauver nom : sauvegarde de l’hôte · /suivre : écouter la table (Ctrl-C pour revenir)\n'
        '/aide · /quitter\n'
        'La console ne fait pas avancer les IA en arrière-plan ; /ia déclenche une étape autorisée.')


def display(value, json_mode=False):
    value = redact(value)
    if json_mode:
        print(json.dumps(value, ensure_ascii=False), flush=True)
        return
    state = value.get('state') if isinstance(value, dict) else None
    if isinstance(state, dict):
        locations = value.get('view', {}).get('locations') or {}
        passage = locations.get('lastPassage') or {}
        print(clean_terminal('\nPosition de votre personnage : ' + str(locations.get('playerLocation') or 'Position inconnue')))
        print(clean_terminal('Lieu de la scène : ' + str(locations.get('sceneLocation') or 'Lieu inconnu')))
        passage_label = (passage.get('location') or 'Lieu inconnu') if passage.get('recorded') else 'Aucun passage enregistré'
        print(clean_terminal('Lieu du dernier passage inter-scène : ' + str(passage_label)))
        for event in state.get('history', [])[-30:]:
            print(clean_terminal(f"\n[{event.get('speaker') or event.get('actorName') or event.get('role') or 'Table'}] {event.get('text') or event.get('content') or ''}"))
        for row in value.get('view', {}).get('pendingRollRequests', []):
            print(clean_terminal(f"\nJet demandé : {row.get('formula')} — {row.get('reason') or row.get('label', '')}\n/des {row.get('id')}"))
    else:
        print(clean_terminal(json.dumps(value, ensure_ascii=False, indent=2)))


def display_update(snapshot, previous_history, json_mode=False):
    """Print only new visible messages when listening, including a trimmed log."""
    history = snapshot.get('state', {}).get('history', [])
    overlap = 0
    for count in range(min(len(previous_history), len(history)), 0, -1):
        if previous_history[-count:] == history[:count]:
            overlap = count
            break
    if json_mode:
        display(snapshot, True)
    else:
        shortened = {**snapshot, 'state': {**snapshot.get('state', {}), 'history': history[overlap:]}}
        display(shortened)
    return history


def main(argv=None):
    parser = argparse.ArgumentParser(description='Console Talevyr — même table, mêmes règles, sans dépendance Python supplémentaire.')
    parser.add_argument('--server', default='http://127.0.0.1:8000')
    parser.add_argument('--session', required=True)
    parser.add_argument('--actor', default='')
    parser.add_argument('--name', default='Joueur console')
    parser.add_argument('--manager', action='store_true')
    parser.add_argument('--gate-user', default=os.environ.get('TALEVYR_GATE_USER', ''))
    parser.add_argument('--command', help='Une seule commande, par exemple /voir.')
    parser.add_argument('--script', type=Path, help='Commandes ligne par ligne, arrêt dès la première erreur.')
    parser.add_argument('--json', action='store_true', help='Sortie JSON, jetons masqués.')
    args = parser.parse_args(argv)
    if args.command and args.script:
        parser.error('--command et --script sont exclusifs')
    try:
        gate_password = os.environ.get('TALEVYR_GATE_PASSWORD', '')
        if args.gate_user and not gate_password:
            gate_password = getpass.getpass('Mot de passe de l’accès privé HTTPS : ')
        client = TableClient(args.server, args.session, args.actor, token=os.environ.get('TALEVYR_TABLE_TOKEN', ''),
                             gate_user=args.gate_user, gate_password=gate_password)
        if not client.token:
            if args.manager:
                client.authorize_manager(os.environ.get('TALEVYR_MANAGER_CODE') or getpass.getpass('Code hôte : '))
            else:
                client.join(args.name, os.environ.get('TALEVYR_JOIN_CODE') or getpass.getpass('Code de la table : '))
        if not client.actor:
            raise ConsoleError('Indiquez --actor pour utiliser un jeton existant ou le mode hôte.')
        if args.command:
            display(execute(client, args.command), args.json)
            return 0
        if args.script:
            for line in args.script.read_text(encoding='utf-8').splitlines():
                if line.strip() and not line.lstrip().startswith('#'):
                    display(execute(client, line), args.json)
            return 0
        print(HELP)
        display(client.view(), args.json)
        seq, last_fetch, last_shown_revision = 0, 0.0, client.revision
        while True:
            try:
                line = input('\nTalevyr > ').strip()
                if line == '/quitter':
                    return 0
                if line == '/aide':
                    print(HELP)
                elif line == '/suivre':
                    baseline = client.view()
                    last_history = baseline.get('state', {}).get('history', [])
                    last_shown_revision = client.revision
                    while True:
                        for event in client.events(seq):
                            seq = max(seq, int(event.get('seq') or 0))
                            if time.monotonic() - last_fetch >= 1:
                                snapshot = client.view()
                                last_fetch = time.monotonic()
                                if client.revision != last_shown_revision:
                                    last_history = display_update(snapshot, last_history, args.json)
                                    last_shown_revision = client.revision
                else:
                    result = execute(client, line)
                    if args.json or line.startswith(('/fiche', '/sac', '/savoirs', '/question', '/sauver')):
                        display(result, args.json)
                    elif line:
                        display(client.view(), args.json)
            except KeyboardInterrupt:
                print('\nÉcoute interrompue. /quitter ferme la console.')
            except EOFError:
                return 0
            except ConsoleError as exc:
                print(clean_terminal(str(exc)), file=sys.stderr)
    except EOFError:
        print('Authentification manquante : utilisez les variables de session ou un terminal interactif.', file=sys.stderr)
        return 1
    except (ConsoleError, OSError) as exc:
        print(clean_terminal(str(exc)), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
