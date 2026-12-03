"""Pinned, hash-verified headless Chromium bootstrap for restricted environments.

When Playwright's CDN is unreachable, this helper provisions `@sparticuz/chromium`
from `registry.npmjs.org` (or a pre-downloaded local tarball), verifies its
pinned SHA-512 digest before unpacking, never executes npm lifecycle scripts,
and outputs ready `PLAYWRIGHT_CHROMIUM_EXECUTABLE` and `LD_LIBRARY_PATH` values.
"""
from __future__ import annotations

import hashlib
import io
import os
import shutil
import stat
import subprocess
import tarfile
import urllib.request
import uuid
from pathlib import Path

from .locked_npm import _NoRedirect

SPARTICUZ_VERSION = '131.0.1'
SPARTICUZ_URL = 'https://registry.npmjs.org/@sparticuz/chromium/-/chromium-131.0.1.tgz'
SPARTICUZ_SHA512 = (
    '55f98791099bfcfc74ce3c1d490c2344cc05c3add07e3fa0e068ae9b3e23880'
    '184a571e021993ac44c25533eb28941d50ef78ad93120311d8c47a237a24384ef'
)
MAX_TARBALL_BYTES = 90_000_000
MAX_DECOMPRESSED_BYTES = 300_000_000


def _brotli_decompress(data: bytes) -> bytes:
    try:
        import brotli  # type: ignore
        out = brotli.decompress(data)
    except ImportError:
        node = shutil.which('node')
        if not node:
            raise ValueError('Для распаковки .br нужен модуль Python brotli или установленный Node.js')
        proc = subprocess.run(
            [
                node,
                '-e',
                'const fs=require("fs"),z=require("zlib");'
                'process.stdout.write(z.brotliDecompressSync(fs.readFileSync(0)));',
            ],
            input=data,
            capture_output=True,
            check=False,
            timeout=90,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode('utf8', 'replace').strip()[:200]
            raise ValueError(f'Ошибка распаковки Brotli через Node.js: {err}')
        out = proc.stdout
    if len(out) > MAX_DECOMPRESSED_BYTES:
        raise ValueError('Распакованный образ Chromium превышает допустимый лимит')
    return out


def _safe_rel_parts(name: str) -> list[str]:
    if (not isinstance(name, str) or not name or name.startswith('/') or '\\' in name
            or any(ord(c) < 32 or ord(c) == 127 for c in name)):
        raise ValueError('Недопустимое имя записи архива Chromium')
    parts = [p for p in name.rstrip('/').split('/') if p]
    if not parts or any(p in ('.', '..') for p in parts):
        raise ValueError('Недопустимый путь записи архива Chromium')
    return parts


def _fetch_pinned_tarball(url: str) -> bytes:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with opener.open(urllib.request.Request(url, method='GET'), timeout=90) as resp:
        if resp.status != 200:
            raise ValueError(f'Неожиданный HTTP-статус при загрузке Chromium: {resp.status}')
        buf = bytearray()
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > MAX_TARBALL_BYTES:
                raise ValueError('Архив Chromium превышает допустимый размер')
    return bytes(buf)


def _extract_lib_tar(raw_tar: bytes, lib_dir: Path) -> int:
    count = 0
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode='r:*') as tf:
        for member in tf.getmembers():
            parts = _safe_rel_parts(member.name)
            if member.isdir():
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise ValueError(f'Небезопасный элемент в библиотечном архиве: {member.name}')
            if parts[0] == 'lib':
                parts = parts[1:]
            if len(parts) != 1 or parts[0].startswith('.'):
                raise ValueError(f'Неожиданный путь библиотеки: {member.name}')
            filename = parts[0]
            extracted = tf.extractfile(member)
            if extracted is None:
                raise ValueError(f'Не удалось прочитать библиотеку: {member.name}')
            payload = extracted.read(MAX_DECOMPRESSED_BYTES + 1)
            if len(payload) > MAX_DECOMPRESSED_BYTES:
                raise ValueError('Слишком большой файл библиотеки')
            target = lib_dir / filename
            target.write_bytes(payload)
            mode = 0o755 if '.so' in filename else 0o644
            os.chmod(target, mode)
            count += 1
    return count


def bootstrap_chromium(
    output='.cache/browser-runtime',
    allow_network: bool = False,
    tarball: str | Path | None = None,
    expected_sha512: str = SPARTICUZ_SHA512,
):
    cwd = Path.cwd().resolve()
    raw_out = Path(output).absolute()
    if raw_out.is_symlink() or any(p.is_symlink() for p in raw_out.parents):
        raise ValueError('Каталог назначения Chromium содержит symlink')
    out_parent = raw_out.parent
    out_parent.mkdir(parents=True, exist_ok=True)
    resolved_out = out_parent.resolve() / raw_out.name
    if not resolved_out.is_relative_to(cwd):
        raise ValueError('Каталог назначения Chromium должен находиться внутри рабочего каталога')

    exe_path = resolved_out / 'chromium'
    lib_path = resolved_out / 'lib'
    if tarball is None and exe_path.is_file() and os.access(exe_path, os.X_OK) and lib_path.is_dir():
        return {
            'status': 'INCOMPLETE',
            'operation': 'reused',
            'package': f'@sparticuz/chromium@{SPARTICUZ_VERSION}',
            'executable': str(exe_path),
            'library_path': str(lib_path),
            'env': {
                'PLAYWRIGHT_CHROMIUM_EXECUTABLE': str(exe_path),
                'LD_LIBRARY_PATH': str(lib_path),
            },
            'issues': [],
            'warnings': ['Использован ранее подготовленный локальный runtime Chromium.'],
            'next': 'Экспортируйте PLAYWRIGHT_CHROMIUM_EXECUTABLE и LD_LIBRARY_PATH перед запуском browser-audit.',
        }

    if tarball is not None:
        tar_path = Path(tarball).absolute()
        if tar_path.is_symlink() or not tar_path.is_file():
            raise ValueError('Указанный tarball Chromium отсутствует или является symlink')
        if tar_path.stat().st_size > MAX_TARBALL_BYTES:
            raise ValueError('Локальный tarball Chromium превышает допустимый размер')
        archive_bytes = tar_path.read_bytes()
    else:
        if not allow_network:
            return {
                'status': 'BLOCKED',
                'operation': 'not_applied',
                'package': f'@sparticuz/chromium@{SPARTICUZ_VERSION}',
                'issues': [
                    'Локальный Chromium не найден в целевом каталоге; передайте --allow-registry-network или --tarball',
                ],
                'warnings': [],
            }
        archive_bytes = _fetch_pinned_tarball(SPARTICUZ_URL)

    actual_sha512 = hashlib.sha512(archive_bytes).hexdigest()
    if actual_sha512.lower() != expected_sha512.lower():
        raise ValueError('Контрольная сумма SHA-512 архива @sparticuz/chromium не совпала с зафиксированной')

    wanted = {
        'bin/chromium.br': None,
        'bin/al2023.tar.br': None,
        'bin/swiftshader.tar.br': None,
    }
    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode='r:gz') as tf:
        root_prefix = None
        for member in tf.getmembers():
            parts = _safe_rel_parts(member.name)
            if root_prefix is None:
                if parts[0].startswith('.'):
                    raise ValueError('Скрытый корень архива запрещён')
                root_prefix = parts[0]
            elif parts[0] != root_prefix:
                raise ValueError('Архив содержит несколько корневых каталогов')
            if member.isdir():
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise ValueError(f'Небезопасный элемент архива: {member.name}')
            rel = '/'.join(parts[1:])
            if rel in wanted:
                extracted = tf.extractfile(member)
                if extracted is None:
                    raise ValueError(f'Не удалось прочитать {rel}')
                wanted[rel] = extracted.read(MAX_TARBALL_BYTES + 1)

    if wanted['bin/chromium.br'] is None:
        raise ValueError('В архиве @sparticuz/chromium отсутствует bin/chromium.br')

    staging = out_parent.resolve() / f'.chromium-bootstrap-{uuid.uuid4().hex}'
    staging_lib = staging / 'lib'
    staging_locales = staging / 'locales'
    try:
        staging.mkdir(mode=0o755)
        staging_lib.mkdir(mode=0o755)
        staging_locales.mkdir(mode=0o700)

        chromium_bin = _brotli_decompress(wanted['bin/chromium.br'])
        staged_exe = staging / 'chromium'
        staged_exe.write_bytes(chromium_bin)
        os.chmod(staged_exe, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)

        libs_extracted = 0
        for archive_key in ('bin/al2023.tar.br', 'bin/swiftshader.tar.br'):
            if wanted[archive_key] is not None:
                libs_extracted += _extract_lib_tar(_brotli_decompress(wanted[archive_key]), staging_lib)

        old_dir = out_parent.resolve() / f'.chromium-old-{uuid.uuid4().hex}'
        if resolved_out.exists():
            os.replace(resolved_out, old_dir)
        try:
            os.replace(staging, resolved_out)
        finally:
            if old_dir.exists() and resolved_out.exists():
                shutil.rmtree(old_dir, ignore_errors=True)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    return {
        'status': 'INCOMPLETE',
        'operation': 'applied',
        'package': f'@sparticuz/chromium@{SPARTICUZ_VERSION}',
        'sha512': actual_sha512,
        'libs_extracted': libs_extracted,
        'executable': str(exe_path),
        'library_path': str(lib_path),
        'env': {
            'PLAYWRIGHT_CHROMIUM_EXECUTABLE': str(exe_path),
            'LD_LIBRARY_PATH': str(lib_path),
        },
        'issues': [],
        'warnings': [
            'Подготовлен локальный runtime @sparticuz/chromium с проверкой SHA-512; задайте PLAYWRIGHT_CHROMIUM_EXECUTABLE и LD_LIBRARY_PATH.',
        ],
        'next': 'Запустите browser-compare или browser-audit с указанными переменными окружения.',
    }
