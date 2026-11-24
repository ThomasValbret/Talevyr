"""Offline volume backup/restore. The service MUST be stopped by the caller.

Includes provider credentials; the host wrapper creates a private archive.
Restore verifies every byte and path before replacing any existing data.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import tempfile

ROOTS = {'data': Path('/data'), 'content': Path('/app/branch_demo_content/user_library'),
         'registry': Path('/app/artifact_registry')}


def digest(stream):
    hasher = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        hasher.update(chunk)
    return hasher.hexdigest()


def create_backup(output, roots=ROOTS):
    manifest = {}
    with tarfile.open(fileobj=output, mode='w|gz') as archive:
        for label, root in roots.items():
            if root.is_symlink() or not root.is_dir():
                raise ValueError('Racine de sauvegarde absente ou invalide : ' + label)
            for path in sorted(root.rglob('*')):
                if path.is_symlink():
                    raise ValueError('Lien symbolique interdit dans la sauvegarde.')
                if path.is_dir():
                    continue
                if not path.is_file():
                    raise ValueError('Fichier spécial interdit dans la sauvegarde.')
                name = label + '/' + path.relative_to(root).as_posix()
                # Hash and archive the same opened file while service is stopped.
                with path.open('rb') as source:
                    checksum = digest(source)
                    source.seek(0)
                    info = archive.gettarinfo(str(path), arcname=name)
                    info.mode = 0o600
                    archive.addfile(info, source)
                    manifest[name] = {'size': info.size, 'sha256': checksum}
        blob = json.dumps({'format': 'talevyr-backup-v1', 'files': manifest}, sort_keys=True).encode()
        info = tarfile.TarInfo('manifest.json'); info.size = len(blob); info.mode = 0o600
        archive.addfile(info, io.BytesIO(blob))


def verify_backup(path):
    with tarfile.open(path, 'r:gz') as archive:
        members = archive.getmembers()
        names = [m.name for m in members]
        if len(names) != len(set(names)):
            raise ValueError('Entrées dupliquées.')
        if sum(m.size for m in members) > 20 * 1024**3:
            raise ValueError('Sauvegarde supérieure à la limite de restauration de 20 Gio.')
        for member in members:
            parts = PurePosixPath(member.name).parts
            if not member.isfile() or member.name.startswith('/') or '..' in parts or '\\' in member.name:
                raise ValueError('Chemin ou type de fichier interdit.')
            if member.name != 'manifest.json' and (len(parts) < 2 or parts[0] not in ROOTS):
                raise ValueError('Racine de fichier inconnue.')
        meta = archive.getmember('manifest.json')
        if meta.size > 8 * 1024**2:
            raise ValueError('Manifeste trop volumineux.')
        manifest = json.load(archive.extractfile(meta))
        if manifest.get('format') != 'talevyr-backup-v1':
            raise ValueError('Format inconnu.')
        expected = manifest['files']
        if set(expected) != set(names) - {'manifest.json'}:
            raise ValueError('Inventaire incohérent.')
        for name, row in expected.items():
            member = archive.getmember(name)
            if row['size'] != member.size or digest(archive.extractfile(member)) != row['sha256']:
                raise ValueError('Intégrité invalide : ' + name)
    return manifest


def restore_backup(path, roots=ROOTS, *, replace=False):
    verify_backup(path)
    for root in roots.values():
        if root.is_symlink():
            raise ValueError('Racine de restauration invalide.')
        if root.exists() and any(root.iterdir()) and not replace:
            raise ValueError('Destination non vide ; --replace est requis, service arrêté.')
    # Stage validated bytes before touching live files. Disk space must accommodate
    # the archive plus this staging area; an interrupted commit requires a retry.
    with tempfile.TemporaryDirectory(prefix='talevyr-restore-') as temp:
        stage = Path(temp)
        with tarfile.open(path, 'r:gz') as archive:
            for member in archive.getmembers():
                if member.name == 'manifest.json':
                    continue
                target = stage / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as output:
                    shutil.copyfileobj(archive.extractfile(member), output)
                target.chmod(0o600)
        for label, root in roots.items():
            root.mkdir(parents=True, exist_ok=True)
            for old in root.iterdir():
                if old.is_dir() and not old.is_symlink():
                    shutil.rmtree(old)
                else:
                    old.unlink()
            if (stage / label).exists():
                shutil.copytree(stage / label, root, dirs_exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['create', 'verify', 'restore'])
    parser.add_argument('archive', nargs='?')
    parser.add_argument('--replace', action='store_true')
    args = parser.parse_args()
    try:
        if args.operation == 'create':
            create_backup(sys.stdout.buffer)
        elif not args.archive:
            parser.error('Indiquez le chemin de la sauvegarde.')
        elif args.operation == 'verify':
            result = verify_backup(args.archive)
            print(json.dumps({'ok': True, 'files': len(result['files'])}))
        else:
            restore_backup(args.archive, replace=args.replace)
            print('Restauration terminée ; redémarrez le service après vérification.')
    except (ValueError, KeyError, OSError, tarfile.TarError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
