"""Root-only acknowledgement of one reviewed, uncertain control-plane intent.
Never replay/undo a command, invent its outcome, restore permissions or move a branch.
Inspect the private evidence first. The key remains consumed and non-replayable.
"""
import argparse
import fcntl
import hashlib
import json
import os
import stat
from pathlib import Path
import uuid

from beta import store as s


class ReconciliationError(RuntimeError):
    pass


def private_probe(space, session, command):
    """Authenticated private metadata read; no authority app or engine getter import."""
    import httpx
    root = s.SPACES_ROOT / space
    token = (root / 'bridge').read_text().strip()
    if len(token) < 60:
        raise ReconciliationError('configuration_bridge_invalide')
    try:
        with httpx.Client(transport=httpx.HTTPTransport(uds=str(root / 'run/engine.sock')),
                          base_url='http://engine', timeout=5) as client:
            response = client.get('/__beta/command-status/' + session,
                                  params={'command': command}, headers={'X-Beta-Bridge': token})
    except httpx.HTTPError:
        raise ReconciliationError('statut_moteur_indisponible_aucune_reconciliation') from None
    if response.status_code != 200:
        raise ReconciliationError('statut_moteur_refuse_aucune_reconciliation')
    try:
        return response.json()
    except ValueError:
        raise ReconciliationError('statut_moteur_invalide') from None


def _uuid(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise ReconciliationError('identifiant_uuid_invalide') from None


def acknowledge_uncertain(party, source, command, *, evidence, acknowledge_unknown=False, probe=None):
    if os.geteuid() != 0:
        raise PermissionError('Administration locale root requise.')
    if not acknowledge_unknown:
        raise ReconciliationError('confirmation_explicite_issue_inconnue_requise')
    party, source = _uuid(party), _uuid(source)
    if not isinstance(command, str) or not 8 <= len(command) <= 160 or any(ord(c) < 32 or ord(c) == 127 for c in command):
        raise ReconciliationError('identifiant_commande_invalide')
    if not evidence or len(evidence) > 500 or any(ord(c) < 32 for c in evidence):
        raise ReconciliationError('reference_preuve_requise')
    if not (s.ROOT / 'control.sqlite').is_file():
        raise ReconciliationError('controle_introuvable')
    owner = s.ROOT.stat()
    folder = s.ROOT / 'party-locks'
    if folder.is_symlink():
        raise ReconciliationError('repertoire_verrou_invalide')
    try:
        folder.mkdir(mode=0o700)
        os.chown(folder, owner.st_uid, owner.st_gid)
    except FileExistsError:
        if not folder.is_dir():
            raise ReconciliationError('repertoire_verrou_invalide') from None
    path = folder / (party + '.lock')
    flags = os.O_WRONLY | os.O_APPEND | os.O_NONBLOCK | getattr(os, 'O_NOFOLLOW', 0)
    try:
        fd = os.open(path, flags | os.O_CREAT | os.O_EXCL, 0o600)
        os.fchown(fd, owner.st_uid, owner.st_gid)
        os.fchmod(fd, 0o600)
    except FileExistsError:
        fd = os.open(path, flags)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ReconciliationError('fichier_verrou_invalide')
    lock = os.fdopen(fd, 'a')
    try:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ReconciliationError('operation_partie_encore_active') from None
        # No SQLite transaction spans either metadata RPC.
        with s.db() as c:
            row = c.execute('SELECT party,command,kind,native,user,status FROM party_operations WHERE party=? AND command=?', (party, command)).fetchone()
            p = c.execute('SELECT id,space,native FROM parties WHERE id=?', (party,)).fetchone()
        if row is None or p is None:
            raise ReconciliationError('intention_introuvable')
        original = dict(row)
        current = dict(p)
        if original['status'] != 'uncertain':
            raise ReconciliationError('intention_non_incertaine')
        if original['native'] != source:
            raise ReconciliationError('source_differente')
        space = _uuid(current['space'])
        current_native = _uuid(current['native'])
        observations = []
        reader = probe or private_probe
        for native in dict.fromkeys([source, current_native]):
            status = reader(space, native, command)
            if not isinstance(status, dict) or status.get('session') != native or type(status.get('hasActiveCommand')) is not bool:
                raise ReconciliationError('statut_moteur_invalide')
            if status['hasActiveCommand'] or status.get('commandStatus') == 'running':
                raise ReconciliationError('commande_moteur_encore_active')
            if status.get('commandStatus') not in ('completed', 'failed', 'not_recorded'):
                raise ReconciliationError('statut_commande_inconnu')
            observations.append({'source': native, 'status': status['commandStatus']})
        digest = hashlib.sha256(command.encode()).hexdigest()
        receipt = {'party': party, 'source': source, 'commandSha256': digest, 'status': 'reviewed_uncertain',
                   'outcome': 'inconnue; aucune réussite ni annulation inventée', 'nativeObserved': observations,
                   'obsoleteBranch': source != current_native, 'engineReplayed': False,
                   'permissionsChanged': False, 'costsChanged': False}
        with s.db() as c:
            c.execute('BEGIN IMMEDIATE')
            latest = c.execute('SELECT party,command,kind,native,user,status FROM party_operations WHERE party=? AND command=?', (party, command)).fetchone()
            latest_party = c.execute('SELECT id,space,native FROM parties WHERE id=?', (party,)).fetchone()
            if latest is None or dict(latest) != original or latest_party is None or dict(latest_party) != current:
                raise ReconciliationError('intention_ou_branche_modifiee')
            c.execute("UPDATE party_operations SET status='reviewed_uncertain',error=? WHERE party=? AND command=? AND status='uncertain'",
                      ('Issue inconnue examinée par administration locale; identifiant consommé, ne pas rejouer.', party, command))
            s.event(c, 'host-root', 'uncertain_intent_reviewed', space, party,
                    {'source': source, 'commandSha256': digest, 'kind': original['kind'],
                     'evidenceSha256': hashlib.sha256(evidence.encode()).hexdigest(), 'nativeObserved': observations,
                     'outcome': 'unknown', 'permissionsChanged': False})
        return receipt
    finally:
        lock.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description='ROOT seulement : examiner les preuves avant de lever une clôture incertaine. Ne rejoue jamais le moteur.')
    parser.add_argument('--party', required=True)
    parser.add_argument('--source', required=True)
    parser.add_argument('--command', required=True)
    parser.add_argument('--evidence', required=True, help='Référence de preuve déjà examinée; seul son hash est journalisé.')
    parser.add_argument('--acknowledge-unknown', action='store_true')
    args = parser.parse_args(argv)
    try:
        result = acknowledge_uncertain(args.party, args.source, args.command, evidence=args.evidence,
                                       acknowledge_unknown=args.acknowledge_unknown)
    except Exception as exc:
        # Known diagnostics contain no private response, token, payload or capability.
        print(json.dumps({'reconciled': False, 'errorType': type(exc).__name__,
                          'reason': str(exc) if isinstance(exc, (ReconciliationError, PermissionError)) else 'Accès local indisponible.'}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
