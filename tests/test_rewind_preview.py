"""The confirmation previews only the files that the existing ownership-checked rewind can restore."""
import json
import threading

import pytest

from fakes import FakeResponses, call, say
from freehand import session
from freehand.runtime.agent import Agent
from test_server import project as project_fixture

project = project_fixture


def conversation(client):
    session.set_trust(client.hub.cwd, True)
    sid = client.request('/api/sessions', {})[1]['id']
    return client.hub.controller(sid)


def message(c, text):
    commit = c.snaps.checkpoint(text)
    c.save_messages([*c.messages(), {'text': text, 'commit': commit, 'items': len(c.agent.items)}])
    c.agent.items.append(c.agent.provider.user([{'type': 'input_text', 'text': text}]))
    c.agent.journal('user', text=text)
    c.agent.save_transcript()
    c.mine()  # Fixture setup is not an external edit that should redraw the page during a click.
    return commit


def finish(c, commit):
    c.snaps.finish(commit, c.snaps.diff(commit, max_chars=0)['to'])


def preview(client, c, n=0):
    status, data = client.request(f'/api/sessions/{c.dir.name}/rewind-preview?n={n}')
    assert status == 200, data
    return data


def test_preview_lists_owned_files_and_counts_without_changing_anything(project):
    c = conversation(project)
    (c.cwd / 'notes.md').write_text('keep\nold\n')
    (c.cwd / 'removed.py').write_text('restore me\n')
    (c.cwd / 'personal.txt').write_text('before\n')
    commit = message(c, 'Revise the files')
    (c.cwd / 'notes.md').write_text('keep\nnew\n')
    (c.cwd / 'removed.py').unlink()
    (c.cwd / 'new.py').write_text('created\n')
    finish(c, commit)
    (c.cwd / 'personal.txt').write_text('my later edit\n')
    before = {path.name: path.read_bytes() for path in c.cwd.iterdir() if path.is_file()}
    checkpoints, items = c.snaps.entries(), list(c.agent.items)
    data = preview(project, c)
    files = {f['path']: f for f in data['files']}
    assert set(files) == {'notes.md', 'removed.py', 'new.py'}
    assert (files['notes.md']['added'], files['notes.md']['deleted']) == (1, 1)
    assert files['new.py']['status'] == 'A' and files['removed.py']['status'] == 'D'
    assert {path.name: path.read_bytes() for path in c.cwd.iterdir() if path.is_file()} == before
    assert c.snaps.entries() == checkpoints and c.agent.items == items
    status, data = project.request(f'/api/sessions/{c.dir.name}/rewind', {'n': 0, 'what': 'both'})
    assert status == 200 and data['files'] == 3
    assert (c.cwd / 'notes.md').read_text() == 'keep\nold\n'
    assert (c.cwd / 'removed.py').read_text() == 'restore me\n'
    assert not (c.cwd / 'new.py').exists()
    assert (c.cwd / 'personal.txt').read_text() == 'my later edit\n'


def test_preview_uses_the_selected_message_not_just_the_latest_turn(project):
    c = conversation(project)
    first = message(c, 'First')
    (c.cwd / 'first.txt').write_text('first\n')
    finish(c, first)
    second = message(c, 'Second')
    (c.cwd / 'second.txt').write_text('second\n')
    finish(c, second)
    assert {f['path'] for f in preview(project, c, 0)['files']} == {'first.txt', 'second.txt'}
    assert {f['path'] for f in preview(project, c, 1)['files']} == {'second.txt'}
    assert project.request(f'/api/sessions/{c.dir.name}/rewind-preview?n=2')[0] == 409


def test_preview_conflict_still_allows_conversation_only(project):
    c = conversation(project)
    commit = message(c, 'Change a file')
    (c.cwd / 'changed.txt').write_text('model edit\n')
    finish(c, commit)
    (c.cwd / 'changed.txt').write_text('my later edit\n')
    data = preview(project, c)
    assert [(f['path'], f['conflict']) for f in data['files']] == [('changed.txt', True)] and not data.get('off')
    status, _ = project.request(f'/api/sessions/{c.dir.name}/rewind', {'n': 0, 'what': 'conversation'})
    assert status == 200
    assert (c.cwd / 'changed.txt').read_text() == 'my later edit\n'


def test_a_conflict_stops_the_rewind_until_forced_and_the_change_can_be_put_back(project):
    c = conversation(project)
    (c.cwd / 'changed.txt').write_text('start\n')
    message(c, 'Before')
    commit = message(c, 'Change a file')
    (c.cwd / 'changed.txt').write_text('model edit\n')
    finish(c, commit)
    (c.cwd / 'changed.txt').write_text('my later edit\n')
    at = f'/api/sessions/{c.dir.name}'
    status, data = project.request(at + '/rewind', {'n': 1, 'what': 'code'})
    assert status == 409 and 'changed after the agent edited it' in data['error']
    assert (c.cwd / 'changed.txt').read_text() == 'my later edit\n'
    assert project.request(at + '/put-back', {})[0] == 409
    status, data = project.request(at + '/rewind', {'n': 1, 'what': 'code', 'force': True})
    assert status == 200 and data['overwritten'] == ['changed.txt']
    assert (c.cwd / 'changed.txt').read_text() == 'start\n'
    status, data = project.request(at + '/put-back', {})
    assert status == 200 and [f['path'] for f in data['files']] == ['changed.txt']
    assert (c.cwd / 'changed.txt').read_text() == 'my later edit\n'
    assert 'put back their own changes to these files: changed.txt' in c.agent.notes[-1]


def test_preview_reports_missing_unfinished_and_busy_checkpoints(project):
    c = conversation(project)
    commit = message(c, 'Change a file')
    (c.cwd / 'changed.txt').write_text('edit\n')
    assert 'no recorded turn end' in preview(project, c)['off']
    c._last_snap = threading.Event()
    assert 'still being saved' in preview(project, c)['off']
    c._last_snap.set()
    finish(c, commit)
    other = conversation(project)
    other.busy = True
    try:
        data = preview(project, c)
        assert data['files'] == [] and 'Another conversation' in data['off']
    finally:
        other.busy = False
    c.save_messages([])
    assert 'No saved file checkpoint' in preview(project, c)['off']


@pytest.mark.parametrize('save_meta', [True, False], ids=['another-client', 'manual-edit'])
def test_rewind_uses_the_repaired_disk_prefix_even_without_a_watcher_notification(project, save_meta):
    c = conversation(project)
    message(c, 'First')
    tool = call('bash', 1, command='echo template')
    c.agent.items.extend([tool, c.agent.provider.tool_result(tool['call_id'], 'old diagnostic')])
    message(c, 'Continue')
    c.agent.save_meta()
    path = c.dir / 'transcript.json'
    repaired = json.loads(path.read_bytes())
    repaired['items'][2]['output'] = 'repaired diagnostic'
    if save_meta:
        other = Agent(c.dir)
        other.start()
        other.items = repaired['items']
        other.save_transcript()
        other.save_meta()
    else:
        path.write_text(json.dumps(repaired), encoding='utf-8')
    assert c.agent.items[2]['output'] == 'old diagnostic'
    status, data = project.request(f'/api/sessions/{c.dir.name}/rewind', {'n': 1, 'what': 'conversation'})
    assert status == 200, data
    assert c.agent.items == repaired['items'][:3] == json.loads(path.read_bytes())['items']


def test_rewind_never_overwrites_another_clients_active_turn(project):
    c = conversation(project)
    message(c, 'Continue')
    path = c.dir / 'transcript.json'
    original = path.read_bytes()
    with c.agent._session_lock():
        status, _ = project.request(f'/api/sessions/{c.dir.name}/rewind', {'n': 0, 'what': 'conversation'})
    assert status == 409 and path.read_bytes() == original


def test_continue_after_rewind_replays_an_old_deepseek_diagnostic_without_modifying_it(project):
    marker = '<\uff5cdeepseek_image\uff5c>'
    srv = FakeResponses([[say('OK')]])
    try:
        session.save_setting('api_base', srv.url)
        session.save_setting('model', 'runai/DeepSeek-V4.1-Flash-1214-AD-Q2_K')
        c = conversation(project)
        message(c, 'Inspect template')
        tool = call('bash', 1, command='echo template')
        c.agent.items.extend([tool, c.agent.provider.tool_result(tool['call_id'], 'IMG = ' + marker)])
        message(c, 'Continue')
        c.agent.save_meta()
        route = f'/api/sessions/{c.dir.name}'
        assert project.request(route + '/rewind', {'n': 1, 'what': 'conversation'})[0] == 200
        assert project.request(route + '/message', {'text': 'Continue'}) == (200, {'result': 'started'})
        c.worker.join(30)
        assert not c.busy and c.agent.meta['status'] == 'idle'
        request, = srv.requests
        assert request['input'][2]['output'] == 'IMG = [deepseek_image]'
        saved = json.loads((c.dir / 'transcript.json').read_bytes())['items']
        assert saved[2]['output'] == 'IMG = ' + marker
        assert any(it.get('role') == 'assistant' and it['content'][0]['text'] == 'OK' for it in saved)
    finally:
        srv.close()
