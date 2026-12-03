import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import audit_markdown, chromium_bootstrap, locked_npm, queue_md, sync_vanilla
from tools.cli import main
from tools.queue import check_manifest
from tools.snapshot import take_snapshot


def _brotli_compress(data: bytes) -> bytes:
    node = shutil.which('node')
    if not node:
        raise unittest.SkipTest('Node.js required for synthetic brotli compression')
    proc = subprocess.run(
        [
            node,
            '-e',
            'const fs=require("fs"),z=require("zlib");'
            'process.stdout.write(z.brotliCompressSync(fs.readFileSync(0)));',
        ],
        input=data,
        capture_output=True,
        check=True,
        timeout=30,
    )
    return proc.stdout


def _make_valid_site(root: Path, title: str = 'Test Page', body_extra: str = '') -> Path:
    root.mkdir(parents=True, exist_ok=True)
    header = '<header><a href="index.html">Главная</a></header>\n'
    footer = '<footer><p>© Тест</p></footer>\n'
    (root / 'template').mkdir(exist_ok=True)
    (root / 'template' / 'header.php').write_text(header, encoding='utf8')
    (root / 'template' / 'footer.php').write_text(footer, encoding='utf8')
    (root / 'index.html').write_text(
        f'<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{title}</title></head><body>\n'
        f'<!-- HEADER:START -->\n{header}<!-- HEADER:END -->\n'
        f'<main><h1>{title}</h1>{body_extra}</main>\n'
        f'<!-- FOOTER:START -->\n{footer}<!-- FOOTER:END -->\n'
        f'</body></html>\n',
        encoding='utf8',
    )
    return root


class ExternalPhpWarningTests(unittest.TestCase):
    def test_external_anchor_php_is_warning_while_local_and_actions_fail(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            site = _make_valid_site(
                Path(tmp) / 'site',
                'PHP Check',
                '<a href="https://em-nsk.ru/feedback.php">Обратная связь</a>'
                '<a href="http://portal.example/sahmatka/user.php?id=1">Шахматка</a>',
            )
            manifest = {
                'discovery': {'status': 'confirmed'},
                'unresolved_links': [],
                'pages': [{
                    'id': 'home',
                    'output': 'index.html',
                    'confirmation': 'confirmed',
                    'checks': {'static': 'checked', 'browser': 'checked', 'manual': 'checked'},
                }],
            }
            res = check_manifest(site, manifest)
            self.assertEqual(res['issues'], [])
            self.assertEqual(len([w for w in res['warnings'] if 'внешняя ссылка на PHP' in w]), 2)

            # External form action, resource src, protocol-relative, or local PHP must STILL fail closed!
            for snippet in (
                '<form action="https://em-nsk.ru/send.php"></form>',
                '<button formaction="https://em-nsk.ru/send.php">Send</button>',
                '<img src="https://em-nsk.ru/pixel.php" alt="">',
                '<a href="//em-nsk.ru/feedback.php">Protocol-relative</a>',
                '<a href="local/handler.php">Local</a>',
            ):
                with self.subTest(snippet=snippet):
                    _make_valid_site(site, 'PHP Check', snippet)
                    bad = check_manifest(site, manifest)
                    self.assertEqual(bad['status'], 'FAIL')
                    self.assertTrue(any('ссылка на PHP в статическом HTML' in x for x in bad['issues']))


class TarballRootFlexibilityTests(unittest.TestCase):
    def test_accepts_non_package_single_root_with_spaces_while_verifying_package_json(self):
        # Real-world DefinitelyTyped tarballs (e.g. @types/node@22.19.17) use "node v22.19/"
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w:gz') as tf:
            payload = json.dumps({'name': '@types/node', 'version': '22.19.17'}).encode('utf8')
            info = tarfile.TarInfo('node v22.19/package.json')
            info.size = len(payload)
            tf.addfile(info, io.BytesIO(payload))
            dts = b'declare var process: any;\n'
            info2 = tarfile.TarInfo('node v22.19/index.d.ts')
            info2.size = len(dts)
            tf.addfile(info2, io.BytesIO(dts))
        raw = buf.getvalue()

        with tempfile.TemporaryDirectory(dir='.') as tmp:
            dest = Path(tmp) / 'extracted'
            dest.mkdir()
            locked_npm._extract(raw, dest, '@types/node', '22.19.17', 10_000_000)
            self.assertTrue((dest / 'index.d.ts').is_file())

            # Hidden root directory or multiple roots must still be rejected
            bad_buf = io.BytesIO()
            with tarfile.open(fileobj=bad_buf, mode='w:gz') as tf:
                p = json.dumps({'name': '@types/node', 'version': '22.19.17'}).encode('utf8')
                ti = tarfile.TarInfo('.hidden/package.json')
                ti.size = len(p)
                tf.addfile(ti, io.BytesIO(p))
            bad_dest = Path(tmp) / 'bad1'
            bad_dest.mkdir()
            with self.assertRaisesRegex(ValueError, 'корень tarball'):
                locked_npm._extract(bad_buf.getvalue(), bad_dest, '@types/node', '22.19.17', 10_000_000)


class SyncVanillaTests(unittest.TestCase):
    def test_initial_sync_noop_backup_and_rejection_guards(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            base = Path(tmp)
            src = base / 'source'
            src.mkdir()
            (src / 'index.html').write_text('<h1>src</h1>', encoding='utf8')
            stage1 = _make_valid_site(src / '.work' / 'staging' / 'v1', 'Version 1')
            target = base / 'vanilla'

            # 1. Initial sync into absent target
            res1 = sync_vanilla.sync_vanilla(src, stage1, target)
            self.assertEqual(res1['status'], 'INCOMPLETE')
            self.assertEqual(res1['operation'], 'applied')
            self.assertIsNone(res1['backup'])
            self.assertEqual(res1['target_snapshot'], take_snapshot(stage1, 'delivery')['digest'])

            # 2. Second sync of identical tree is noop without creating duplicate backups
            res_noop = sync_vanilla.sync_vanilla(src, stage1, target)
            self.assertEqual(res_noop['operation'], 'noop')
            self.assertIsNone(res_noop['backup'])

            # 3. Updating with v2 backs up v1 in source/.work/backups/<id>/
            stage2 = _make_valid_site(src / '.work' / 'staging' / 'v2', 'Version 2')
            res2 = sync_vanilla.sync_vanilla(src, stage2, target)
            self.assertEqual(res2['operation'], 'applied')
            self.assertIsNotNone(res2['backup'])
            backup_path = Path(res2['backup'])
            self.assertTrue(backup_path.is_dir())
            self.assertEqual(take_snapshot(backup_path, 'delivery')['digest'], res1['target_snapshot'])
            self.assertEqual(take_snapshot(target, 'delivery')['digest'], take_snapshot(stage2, 'delivery')['digest'])

            # 4. Candidate failing check_site (missing HEADER markers) is rejected without touching target
            broken = src / '.work' / 'staging' / 'broken'
            broken.mkdir(parents=True)
            (broken / 'index.html').write_text('<h1>broken without markers</h1>', encoding='utf8')
            with self.assertRaisesRegex(ValueError, 'не прошёл статическую проверку'):
                sync_vanilla.sync_vanilla(src, broken, target)
            self.assertEqual(take_snapshot(target, 'delivery')['digest'], res2['target_snapshot'])


class ExitZeroOnIncompleteCliTests(unittest.TestCase):
    def test_exit_zero_on_incomplete_preserves_default_and_failures(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            site = _make_valid_site(Path(tmp) / 'site')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                default_code = main(['check', '--site', str(site), '--json'])
            self.assertEqual(default_code, 2)

            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                zero_code = main(['check', '--site', str(site), '--json', '--exit-zero-on-incomplete'])
            self.assertEqual(zero_code, 0)

            # Broken site (FAIL) still returns exit code 1 even with --exit-zero-on-incomplete!
            (site / 'index.html').write_text('<h1>missing markers</h1>', encoding='utf8')
            out3 = io.StringIO()
            with contextlib.redirect_stdout(out3):
                fail_code = main(['check', '--site', str(site), '--json', '--exit-zero-on-incomplete'])
            self.assertEqual(fail_code, 1)


class ChromiumBootstrapTests(unittest.TestCase):
    def test_synthetic_tarball_bootstrap_reuse_and_hash_verification(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            base = Path(tmp)
            out_dir = base / 'runtime'

            # Blocked without --allow-registry-network or --tarball
            blocked = chromium_bootstrap.bootstrap_chromium(out_dir, allow_network=False)
            self.assertEqual(blocked['status'], 'BLOCKED')

            # Build synthetic @sparticuz/chromium tarball
            lib_tar = io.BytesIO()
            with tarfile.open(fileobj=lib_tar, mode='w') as ltf:
                so_bytes = b'FAKE_SHARED_OBJECT'
                ti = tarfile.TarInfo('lib/libnss3.so')
                ti.size = len(so_bytes)
                ltf.addfile(ti, io.BytesIO(so_bytes))

            chromium_br = _brotli_compress(b'#!/bin/sh\necho Chromium 131\n')
            al2023_br = _brotli_compress(lib_tar.getvalue())

            outer = io.BytesIO()
            with tarfile.open(fileobj=outer, mode='w:gz') as tf:
                for name, data in (
                    ('package/bin/chromium.br', chromium_br),
                    ('package/bin/al2023.tar.br', al2023_br),
                ):
                    ti = tarfile.TarInfo(name)
                    ti.size = len(data)
                    tf.addfile(ti, io.BytesIO(data))
            tgz_path = base / 'chromium.tgz'
            tgz_bytes = outer.getvalue()
            tgz_path.write_bytes(tgz_bytes)
            digest = hashlib.sha512(tgz_bytes).hexdigest()

            with self.assertRaisesRegex(ValueError, 'SHA-512'):
                chromium_bootstrap.bootstrap_chromium(out_dir, tarball=tgz_path, expected_sha512='0' * 128)

            applied = chromium_bootstrap.bootstrap_chromium(out_dir, tarball=tgz_path, expected_sha512=digest)
            self.assertEqual(applied['operation'], 'applied')
            self.assertTrue(os.access(applied['executable'], os.X_OK))
            self.assertTrue((Path(applied['library_path']) / 'libnss3.so').is_file())

            reused = chromium_bootstrap.bootstrap_chromium(out_dir, allow_network=False)
            self.assertEqual(reused['operation'], 'reused')


class AuditMarkdownFontCssTests(unittest.TestCase):
    def test_font_css_preflights_and_records_hash_in_config(self):
        with tempfile.TemporaryDirectory(dir='.') as tmp:
            base = Path(tmp)
            src = base / 'source'
            src.mkdir()
            (src / 'index.html').write_text('<h1>Hello</h1>', encoding='utf8')
            site = _make_valid_site(base / 'site', 'Hello')
            fonts_dir = site / 'assets' / 'fonts'
            css_dir = site / 'assets' / 'css'
            fonts_dir.mkdir(parents=True)
            css_dir.mkdir(parents=True)
            font_file = fonts_dir / 'test.woff2'
            font_file.write_bytes(b'WOFF2DATA')
            font_css = css_dir / 'fonts.css'
            font_css.write_text(
                "@font-face { font-family: 'Test'; src: url('../fonts/test.woff2') format('woff2'); }\n",
                encoding='utf8',
            )

            data = queue_md.parse(queue_md.template(src))
            data['pages'] = [dict(zip(queue_md.TABLES['pages'], ['home', 'Home', '/', 'index.html', 'confirmed', 'true', 'built', 'reviewed', '']))]
            data['states'] = []
            for row in data['meta']:
                if row['key'] == 'discovery_status':
                    row['value'] = 'confirmed'
                if row['key'] == 'confirmation_reason':
                    row['value'] = 'reviewed'
            proposal = src / '.work' / 'proposal.md'
            proposal.parent.mkdir(parents=True, exist_ok=True)
            proposal.write_text(queue_md.render(data), encoding='utf8')
            queue_md.commit(src, proposal, 'absent', 'init queue')

            # Invalid font_css rejected BEFORE creating .work/audits-md
            bad_css = css_dir / 'bad.css'
            bad_css.write_text("@import url('https://evil.example/f.css');", encoding='utf8')
            with self.assertRaises(ValueError):
                audit_markdown.audit(src, site, 'http://127.0.0.1:9999', font_css=bad_css)
            self.assertFalse((src / '.work' / 'audits-md').exists())

            # Valid font_css passes font_path to audit_runner.run and records font_override in config
            captured = {}

            def fake_run(source, site_arg, folder, scenarios, route, threshold, f_css, trust, ref_url, cand_url, tol, ref_route, cand_route, work):
                captured['font_css'] = f_css
                folder.mkdir(parents=True, exist_ok=True)
                summary = {
                    'schema_version': 1,
                    'status': 'INCOMPLETE',
                    'issues': [],
                    'warnings': [],
                    'viewports': [
                        {'width': w, 'height': h, 'states': [{'name': 'initial', 'status': 'OK', 'screens': []}]}
                        for w, h in ((390, 844), (768, 1024), (1440, 900))
                    ],
                }
                (folder / 'summary.json').write_text(json.dumps(summary), encoding='utf8')
                return summary

            with patch('tools.audit_markdown.run', side_effect=fake_run):
                res = audit_markdown.audit(src, site, 'http://127.0.0.1:9999', font_css=font_css)
            self.assertEqual(res['status'], 'INCOMPLETE')
            self.assertEqual(captured['font_css'], font_css.resolve())
            summary_data = json.loads((Path(res['artifact_directory']) / 'summary.json').read_text(encoding='utf8'))
            self.assertEqual(
                summary_data['config']['font_override']['css_sha256'],
                hashlib.sha256(font_css.read_bytes()).hexdigest(),
            )


if __name__ == '__main__':
    unittest.main()
