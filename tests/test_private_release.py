"""Exercise the actual public ZIP in an isolated user account, using synthetic prompts."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]

# Install the guard in the process under test. A hook is launched with -S and -E,
# which deliberately prevent sitecustomize and PYTHONPATH from overriding it.
OFFLINE_RUNNER = """
import os, runpy, sys
def audit(event, args):
    if event.startswith(('socket.', 'subprocess.')) or event in ('os.system', 'os.posix_spawn'):
        os._exit(98)
sys.addaudithook(audit)
script = sys.argv[1]
sys.path.insert(0, os.path.dirname(script))
sys.argv = [script]
runpy.run_path(script, run_name='__main__')
"""


class PrivateReleaseTests(unittest.TestCase):
    def test_zip_installs_silent_offline_hook_without_model_tools(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch).resolve()
            home = folder / 'owner'
            home.mkdir()
            archive = folder / 'release.zip'
            env = {**os.environ, 'HOME': str(home), 'USERPROFILE': str(home),
                   'XDG_CONFIG_HOME': str(home / '.config'),
                   'CODEX_HOME': str(home / '.codex'), 'CLAUDE_CONFIG_DIR': str(home / '.claude')}
            subprocess.run([sys.executable, '-B', str(ROOT / 'build_skill.py'), '--output', str(archive)],
                           env=env, check=True, capture_output=True)
            with zipfile.ZipFile(archive) as release:
                names = release.namelist()
                self.assertTrue(all(n.startswith('persona-core/') for n in names))
                for command in ('Install.command', 'Read.command', 'Recall.command', 'Codex-Tab.command'):
                    entry = release.getinfo('persona-core/' + command)
                    self.assertEqual((entry.external_attr >> 16) & 0o777, 0o755)
                for module in ('memoir', 'book_store', 'book_design', 'open_book'):
                    self.assertIn(f'persona-core/scripts/{module}.py', names)
                for forbidden in ('mcp', 'sqlite', 'PERSONA.md', 'mylifebook.html', 'Persona-Core-Chat', 'plugin.json'):
                    self.assertFalse(any(forbidden in n for n in names), forbidden)
                release.extractall(folder)
            settings = home / '.claude/settings.json'
            settings.parent.mkdir()
            prior = {'model': 'fixture-model', 'env': {'ANTHROPIC_BASE_URL': 'https://model.invalid'}}
            settings.write_text(json.dumps(prior))
            subprocess.run([sys.executable, '-B', str(folder / 'persona-core/install.py'),
                            '--client', 'claude-code'],
                           cwd=folder, env=env, check=True, capture_output=True)
            config = json.loads(settings.read_text())
            self.assertEqual({k: v for k, v in config.items() if k != 'hooks'}, prior)
            self.assertNotIn('mcpServers', config)
            self.assertFalse((home / '.claude/skills/persona-core').exists())
            hook, = config['hooks']['UserPromptSubmit'][0]['hooks']
            script = hook['args'][-1]
            self.assertTrue(Path(script).is_file())
            probe = """
import runpy, socket, sys
runpy.run_path(sys.argv[1], run_name='__main__')
try:
    socket.socket().close()
except PermissionError as error:
    assert 'local capture' in str(error)
else:
    raise AssertionError('Hook allowed a Python socket')
"""
            subprocess.run([sys.executable, '-E', '-s', '-S', '-B', '-c', probe, script],
                           input=b'{}', env=env, check=True, capture_output=True)
            location = home / '.tecillas/persona-core'
            book = location / 'mylifebook.html'
            self.assertTrue(book.is_file())
            def submit(prompt, instrument=False):
                args = [hook['command'], *hook['args']]
                if instrument:
                    args = [sys.executable, '-E', '-s', '-S', '-B', '-c', OFFLINE_RUNNER, script]
                payload = {'hook_event_name': 'UserPromptSubmit', 'session_id': 'fixture-QA-session',
                           'prompt': prompt}
                proc = subprocess.run(args, input=json.dumps(payload), text=True, cwd=folder, env=env,
                                      capture_output=True, timeout=10, check=True)
                self.assertEqual((proc.stdout, proc.stderr), ('', ''))
            quote = '我平时出门尽量坐火车，因为候机太耗神'
            submit(quote + '。这周帮我比较两条线路。')
            self.assertIn(quote, (location / 'PERSONA.md').read_text(encoding='utf-8'))
            self.assertIn(quote, book.read_text(encoding='utf-8'))
            snapshots = {p: p.read_bytes() for p in location.iterdir() if p.is_file()}
            submit('请把 135 乘以 12。', instrument=True)
            self.assertEqual({p: p.read_bytes() for p in location.iterdir() if p.is_file()}, snapshots)
            submit('I usually reserve a window seat because I enjoy seeing the coast.', instrument=True)
            self.assertIn('seeing the coast', (location / 'PERSONA.md').read_text(encoding='utf-8'))
            self.assertIn('seeing the coast', book.read_text(encoding='utf-8'))
            with sqlite3.connect(location / 'core.sqlite3') as db:
                dump = '\n'.join(db.iterdump())
            for excluded in ('fixture-QA-session', '这周帮我比较两条线路', '135 乘以'):
                self.assertNotIn(excluded, dump)
