"""Safe local workspace synchronization of a verified staging candidate into vanilla/.

Unlike `publish` (which remains disabled until cryptographic release gates are
finalized), `sync-vanilla` performs a local workspace sync with strict static
prechecks, verified backup in `source/.work/backups/<id>/`, and snapshot parity.
It always reports `status: INCOMPLETE` so human/agent acceptance stays explicit.
"""
from __future__ import annotations

import os
import shutil
import stat
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .core import check_site
from .lifecycle import MutationUncertainError, _site_root
from .snapshot import take_snapshot


def _validate_clean_tree(root: Path, label: str) -> Path:
    raw = Path(root).absolute()
    if raw.name.startswith('.') or raw.is_symlink() or any(p.is_symlink() for p in raw.parents):
        raise ValueError(f'{label}: путь содержит symlink или скрытое имя')
    if not raw.exists() or not raw.is_dir():
        raise ValueError(f'{label}: каталог не существует')
    cwd = Path.cwd().resolve()
    resolved = raw.resolve()
    if not resolved.is_relative_to(cwd):
        raise ValueError(f'{label}: каталог должен находиться внутри рабочего каталога')
    for item in raw.rglob('*'):
        if item.is_symlink():
            raise ValueError(f'{label}: символические ссылки запрещены ({item.name})')
        info = item.lstat()
        if getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
            raise ValueError(f'{label}: reparse point запрещён')
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            raise ValueError(f'{label}: жёсткие ссылки запрещены ({item.name})')
        if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise ValueError(f'{label}: специальные файлы запрещены ({item.name})')
    return resolved


def _copy_regular_tree(src: Path, dst: Path) -> None:
    dst.mkdir(parents=False, exist_ok=False)
    for item in sorted(src.rglob('*'), key=lambda p: p.relative_to(src).as_posix()):
        rel = item.relative_to(src)
        out = dst / rel
        info = item.lstat()
        if item.is_symlink():
            raise ValueError(f'Символические ссылки запрещены: {rel.as_posix()}')
        if stat.S_ISDIR(info.st_mode):
            out.mkdir(parents=False, exist_ok=False)
        elif stat.S_ISREG(info.st_mode):
            data = item.read_bytes()
            with open(out, 'wb') as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        else:
            raise ValueError(f'Специальные файлы запрещены: {rel.as_posix()}')


def sync_vanilla(source, site, target='vanilla'):
    raw_source = Path(source).absolute()
    if raw_source.is_symlink() or any(p.is_symlink() for p in raw_source.parents) or not raw_source.is_dir():
        raise ValueError('Каталог исходника отсутствует или содержит symlink')
    cwd = Path.cwd().resolve()
    source_root = raw_source.resolve()
    if not source_root.is_relative_to(cwd):
        raise ValueError('Исходник должен находиться внутри рабочего каталога')

    work_raw = raw_source / '.work'
    if work_raw.is_symlink():
        raise ValueError('Symlink рабочей области запрещён')

    site_root = _site_root(site)
    precheck = check_site(site_root)
    if precheck.get('status') in ('BLOCKED', 'FAIL'):
        issues = '; '.join(precheck.get('issues', [])) or precheck.get('status')
        raise ValueError(f'Кандидат не прошёл статическую проверку check: {issues}')

    raw_target = Path(target).absolute()
    if raw_target.name.startswith('.') or raw_target.is_symlink() or any(p.is_symlink() for p in raw_target.parents):
        raise ValueError('Целевой каталог не может быть скрытым или содержать symlink')
    if not raw_target.parent.exists() or not raw_target.parent.is_dir():
        raise ValueError('Родительский каталог цели не существует')
    target_parent = raw_target.parent.resolve()
    if not target_parent.is_relative_to(cwd):
        raise ValueError('Целевой каталог должен находиться внутри рабочего каталога')
    target_root = target_parent / raw_target.name

    for other_label, other_path in (('исходником', source_root), ('кандидатом', site_root)):
        if target_root == other_path or target_root.is_relative_to(other_path) or other_path.is_relative_to(target_root):
            raise ValueError(f'Целевой каталог не должен пересекаться с {other_label}')

    site_snap = take_snapshot(site_root, 'delivery')
    if site_snap.get('excluded'):
        raise ValueError('Кандидат содержит исключённые файлы и не может быть синхронизирован')

    previous_snapshot = None
    backup_rel = None
    if raw_target.exists():
        _validate_clean_tree(raw_target, 'Существующий каталог цели')
        prev_snap = take_snapshot(target_root, 'delivery')
        if prev_snap.get('excluded'):
            raise ValueError('Существующий каталог цели содержит исключённые/скрытые файлы; перенесите их вручную')
        previous_snapshot = prev_snap['digest']
        if previous_snapshot == site_snap['digest']:
            post = check_site(target_root)
            return {
                'status': 'INCOMPLETE',
                'operation': 'noop',
                'target': os.path.relpath(target_root, cwd),
                'site_snapshot': site_snap['digest'],
                'target_snapshot': previous_snapshot,
                'previous_snapshot': previous_snapshot,
                'backup': None,
                'files_synced': sum(e['type'] == 'file' for e in site_snap['entries']),
                'issues': list(post.get('issues', [])),
                'warnings': [
                    *post.get('warnings', []),
                    'Каталог цели уже идентичен кандидату; резервная копия не потребовалась.',
                ],
                'next': 'Проверьте git status и финальную приёмку.',
            }

        backups_root = work_raw / 'backups'
        if backups_root.is_symlink():
            raise ValueError('Каталог резервных копий содержит symlink')
        backups_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
        backup_dir = backups_root / stamp
        _copy_regular_tree(target_root, backup_dir)
        backup_snap = take_snapshot(backup_dir, 'delivery')
        if backup_snap['digest'] != previous_snapshot or backup_snap.get('excluded'):
            shutil.rmtree(backup_dir, ignore_errors=True)
            raise ValueError('Не удалось подтвердить целостность резервной копии существующего каталога')
        backup_rel = os.path.relpath(backup_dir.resolve(), cwd)

    staging_tmp = target_parent / f'.{raw_target.name}-sync-{uuid.uuid4().hex}'
    old_tmp = target_parent / f'.{raw_target.name}-prev-{uuid.uuid4().hex}'
    try:
        _copy_regular_tree(site_root, staging_tmp)
        staged_snap = take_snapshot(staging_tmp, 'delivery')
        if staged_snap['digest'] != site_snap['digest'] or staged_snap.get('excluded'):
            shutil.rmtree(staging_tmp, ignore_errors=True)
            raise ValueError('Снимок подготовленной копии не совпал с кандидатом')
    except Exception:
        shutil.rmtree(staging_tmp, ignore_errors=True)
        raise

    moved_old = False
    try:
        if target_root.exists():
            os.replace(target_root, old_tmp)
            moved_old = True
        os.replace(staging_tmp, target_root)
    except Exception as exc:
        if moved_old and not target_root.exists() and old_tmp.exists():
            try:
                os.replace(old_tmp, target_root)
            except OSError as rollback_exc:
                raise MutationUncertainError(
                    f'Сбой переключения {target_root} и отката ({rollback_exc}); резервная копия: {backup_rel}'
                ) from exc
            shutil.rmtree(staging_tmp, ignore_errors=True)
            raise ValueError(f'Переключение {target_root} отменено, исходное состояние восстановлено: {exc}') from exc
        raise MutationUncertainError(
            f'Состояние целевого каталога {target_root} неопределённо; резервная копия: {backup_rel}: {exc}'
        ) from exc
    finally:
        if old_tmp.exists() and target_root.exists():
            shutil.rmtree(old_tmp, ignore_errors=True)

    postcheck = check_site(target_root)
    final_snap = take_snapshot(target_root, 'delivery')
    if final_snap['digest'] != site_snap['digest'] or postcheck.get('status') in ('BLOCKED', 'FAIL'):
        raise MutationUncertainError('Итоговый каталог цели не прошёл финальную сверку снимка или check')

    warnings = list(dict.fromkeys([
        *precheck.get('warnings', []),
        *postcheck.get('warnings', []),
        'Синхронизация vanilla/ выполнена локально с проверкой снимка; это не заменяет финальную приёмку.',
    ]))
    return {
        'status': 'INCOMPLETE',
        'operation': 'applied',
        'target': os.path.relpath(target_root, cwd),
        'site_snapshot': site_snap['digest'],
        'target_snapshot': final_snap['digest'],
        'previous_snapshot': previous_snapshot,
        'backup': backup_rel,
        'files_synced': sum(e['type'] == 'file' for e in final_snap['entries']),
        'issues': [],
        'warnings': warnings,
        'next': 'Проверьте git status, статическую раздачу vanilla/ и финальную ручную приёмку.',
    }
