"""Verify selected vendored ECC skills; --native also queries Codex's skills/list API."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
source = root / '.agents/skills'
manifest = json.loads((source / 'ecc-source.json').read_text())
expected = {'python-patterns', 'python-testing', *manifest['adapted']}
for path, digest in manifest['unmodified'].items():
    local = source / Path(path).relative_to('skills')
    assert hashlib.sha256(local.read_bytes()).hexdigest() == digest, local
for name in expected:
    text = (source / name / 'SKILL.md').read_text()
    assert text.startswith('---\n') and f'\nname: {name}\n' in text, name
assert (source / 'ECC-LICENSE').is_file()
print('PASS: 6 skill files, frontmatter, original ECC hashes and MIT license')
for vendored in ('karpathy-source.json', 'caveman-source.json'):
    pinned = json.loads((source / vendored).read_text())
    for path, digest in pinned['unmodified'].items():
        local = source / Path(path).relative_to('skills')
        assert hashlib.sha256(local.read_bytes()).hexdigest() == digest, local
        claude_link = root / '.claude/skills' / local.parent.name / 'SKILL.md'
        assert claude_link.read_bytes() == local.read_bytes(), claude_link
    print(f"PASS: {len(pinned['unmodified'])} skill(s) from {vendored} match upstream hashes and are visible to Claude Code")
assert (source / 'caveman-licenses/LICENSE').is_file() and (source / 'caveman-licenses/NOTICE').is_file()
if '--native' in sys.argv:
    requests = [
        {'id': 1, 'method': 'initialize', 'params': {'clientInfo': {'name': 'jewelos-skill-check', 'version': '1.0'}}},
        {'method': 'initialized', 'params': {}},
        {'id': 2, 'method': 'skills/list', 'params': {'cwds': [str(root)], 'forceReload': True}},
    ]
    import queue
    import threading
    process = subprocess.Popen(['codex', 'app-server', '--stdio'], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    messages = queue.Queue()
    def receive():
        for line in process.stdout:
            if line.startswith('{'):
                messages.put(json.loads(line))
        messages.put(None)
    threading.Thread(target=receive, daemon=True).start()
    def send(request):
        process.stdin.write(json.dumps(request) + '\n')
        process.stdin.flush()
    def reply(identifier):
        while True:
            message = messages.get(timeout=30)
            if message is None:
                return None
            if message.get('id') == identifier:
                return message
    try:
        send(requests[0])
        assert reply(1), 'Initialization failed'
        send(requests[1])
        send(requests[2])
        response = reply(2)
    except queue.Empty:
        raise SystemExit('FAIL: Codex skills/list timed out')
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    if not response or 'result' not in response:
        raise SystemExit('FAIL: Codex skills/list unavailable; inspect runtime permissions/config')
    data = response['result']['data']
    entry = next(x for x in data if x['cwd'] == str(root))
    assert not entry['errors'], entry['errors']
    found = {x['name'] for x in entry['skills'] if x['scope'] == 'repo' and x['enabled']}
    assert expected <= found, expected - found
    print('PASS: Codex skills/list discovered 6 enabled repository skills, no discovery errors')
