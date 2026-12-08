import json
import os
import shlex
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".claude/hooks"
SYSTEM_PYTHON = Path("/usr/bin/python3")
HOME = Path.home()


@pytest.fixture(params=["shebang", "system-python"])
def launch(request):
    if request.param == "shebang":
        return lambda hook, *args: [str(HOOKS / hook), *args]
    if not SYSTEM_PYTHON.exists():
        pytest.skip("no /usr/bin/python3 on this machine")
    return lambda hook, *args: [str(SYSTEM_PYTHON), str(HOOKS / hook), *args]


def guard(launch, hook, command):
    if command.startswith("URL "):
        tool, tool_input = "WebFetch", {"url": command[4:]}
    else:
        tool, tool_input = "Bash", {"command": command}
    payload = json.dumps({"session_id": "tst", "tool_name": tool, "tool_input": tool_input})
    return guard_raw(launch, hook, payload)


def guard_raw(launch, hook, payload):
    result = subprocess.run(
        launch(hook),
        input=payload,
        env={**os.environ, "EMAIL_GUARD_DOMAIN": "example.com"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    if not result.stdout.strip():
        return "allow", ""
    specific = json.loads(result.stdout)["hookSpecificOutput"]
    assert specific["hookEventName"] == "PreToolUse"
    decision = specific.get("permissionDecision")
    if decision in ("deny", "ask"):
        return decision, specific["permissionDecisionReason"]
    if specific.get("additionalContext"):
        assert specific["additionalContext"] in result.stderr
        return "warn", specific["additionalContext"]
    return "allow", ""


SEARCH = [
    ("echo \"don't worry\" && rg -rn 'foo' bar", "deny", "apostrophe no longer blinds guard"),
    ("rg -tr -n pattern", "allow", "rg --type r is valid"),
    ("rg -n foo $(fd -tr .)", "allow", "fd cluster in substitution"),
    ("rg -rn foo", "deny", "real replace bundle"),
    ("grep -n foo f.txt", "allow", "grep untouched"),
    ("cat <<EOF\nnever run rg -rn foo\nEOF", "allow", "heredoc mention not denied"),
    ("sed -i '' 's/a/b/' f.txt", "warn", "in-place sed warns"),
    ("perl -pi -e 's/a/b/' f.txt", "warn", "in-place perl warns"),
    ("ruby -i -pe 'gsub(/a/,\"b\")' f.txt", "warn", "in-place ruby warns"),
    ("sed -in 's/a/b/' f.txt", "warn", "-i not last in cluster"),
    ("sed -iE 's/a/b/' f.txt", "warn", "-i before another toggle"),
    ("perl -0pi -e 's/a/b/' f.txt", "warn", "digit in the flag cluster"),
    ("perl -Ilib -pi -e 's/a/b/' f.txt", "warn", "real -pi after a value flag"),
    ("sed -ri 's/a/b/' f.txt", "warn", "sed -ri: r is a sed toggle"),
    ("ruby -rnokogiri -e 'puts 1'", "allow", "ruby -r takes a value"),
    ("gsed -i '' 's/a/b/' f.txt", "warn", "gsed reached"),
    ("/usr/bin/sed -i '' 's/a/b/' f.txt", "warn", "absolute path reached"),
    ("perl -MList::Util -e 'print 1'", "allow", "the i in -MList is a value"),
    ("sed -n '1,5p' f.txt", "allow", "sed -n untouched"),
    ("sed 's/#.*//' f.txt", "allow", "read-only sed untouched"),
    ("perl -e 'print time'", "allow", "perl without -i untouched"),
    ("ruby -Ilib -e 'puts 1'", "allow", "-Ilib is not -i"),
    ("python3 -c 'print(s.replace(1,2))'", "allow", "read-only python replace untouched"),
    ('echo "<<EOF"\nrg -rn foo src', "deny", "an unclosed heredoc keeps its lines"),
    ('grep -q x <<<"$v"\nrg -rn foo src', "deny", "a here-string is not a heredoc"),
    ("rg -rn foo && sed -i '' 's/a/b/' f", "deny", "deny beats a later warn"),
    ("sed -i '' 's/a/b/' f; rg -rn foo", "deny", "warn must not preempt deny"),
]
EMAIL = [
    ("curl -s 'https://packages.ecosyste.ms/api/v1/x?mailto=someone@example.com'", "ask", "ecosyste.ms mailto"),
    ('UA="A Person someone@example.com"\necho x; curl -s -A "$UA" https://efts.sec.gov', "ask", "UA set in one segment, sent later"),
    ("python3 -c 'urllib.request.Request(u, headers={\"User-Agent\": \"x (someone@example.com)\"})'", "ask", "python urllib UA"),
    ("curl -s https://jobs.example/apply -F email=railway+someone@example.com", "ask", "plus-addressed variant"),
    ("URL https://api.example/x?mailto=someone@example.com", "ask", "WebFetch url"),
    ("curl -s -A 'steer/1.0 (bots@example.com)' https://commons.wikimedia.org", "allow", "bot address passes"),
    ("curl -s -A 'steer/1.0 (BOTS@example.com)' https://commons.wikimedia.org", "allow", "bot address any case"),
    ('git -c user.email="someone@example.com" commit -m "see https://example.com"', "allow", "git author is not a send"),
    ('git -c user.email="someone@example.com" commit -m x && curl -s https://x.dev', "allow", "address only in git segment"),
    ("git commit -m x && curl -s 'https://x.dev/?m=someone@example.com'", "ask", "git exemption is per segment"),
    ("rg -n someone@example.com ~/.claude/projects", "allow", "local search is not a send"),
    ("curl -s https://example.com", "allow", "no address"),
]
MALFORMED = ["notjson", "[]", '{"tool_input": "rg -rn foo"}', '{"tool_input": {"command": null}}']


@pytest.mark.parametrize(("command", "want"), [pytest.param(c, w, id=label) for c, w, label in SEARCH])
def test_search_guard(launch, command, want):
    verdict, reason = guard(launch, "search-tool-guard.py", command)
    assert verdict == want
    if want == "deny":
        assert reason.startswith("rg: -r is --replace, not --recursive.")
    if want == "warn":
        assert reason.startswith("Note: sed/perl/ruby -i rewrite in place")


@pytest.mark.parametrize(("command", "want"), [pytest.param(c, w, id=label) for c, w, label in EMAIL])
def test_email_guard(launch, command, want):
    verdict, reason = guard(launch, "email-guard.py", command)
    assert verdict == want
    if want == "ask":
        assert "use bots@example.com instead" in reason


@pytest.mark.parametrize("hook", ["search-tool-guard.py", "email-guard.py"])
@pytest.mark.parametrize("payload", MALFORMED)
def test_a_malformed_payload_is_let_through_silently(launch, hook, payload):
    assert guard_raw(launch, hook, payload) == ("allow", "")


def shim(bindir, name, body):
    path = bindir / name
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(0o755)


def run_steer(launch, tmp_path, event, payload):
    env = dict(
        os.environ,
        PATH=f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}",
        STEER_STATE_DIR=str(tmp_path / "state"),
    )
    result = subprocess.run(
        launch("steer.py", event), input=json.dumps(payload), env=env, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def steer_state(launch, tmp_path, event, tasks):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    for tool in ("pgrep", "open", "osascript", "logger"):
        shim(bindir, tool, "exit 1")
    run_steer(launch, tmp_path, event, {"session_id": "tst", "cwd": str(tmp_path), "background_tasks": tasks})
    state = tmp_path / "state/tst"
    return state.read_text().split("\t")[0] if state.exists() else "none"


@pytest.mark.parametrize(
    ("event", "tasks", "want"),
    [
        pytest.param("done", [], "done", id="done with nothing running"),
        pytest.param("done", [{"id": "t", "type": "subagent", "status": "running"}], "working", id="done with a subagent running"),
        pytest.param("idle", [{"id": "t", "type": "subagent", "status": "running"}], "idle", id="idle with a subagent running"),
        pytest.param("approval", [{"id": "t", "type": "subagent", "status": "running"}], "approval", id="approval with a subagent running"),
        pytest.param("done", [{"id": "t", "type": "shell", "status": "running"}], "done", id="done with a shell running"),
        pytest.param("idle", [{"id": "t", "type": "shell", "status": "running"}], "idle", id="idle with a shell running"),
    ],
)
def test_stop_with_a_subagent_running_is_not_done(launch, tmp_path, event, tasks, want):
    assert steer_state(launch, tmp_path, event, tasks) == want


def test_session_end_clears_the_session(launch, tmp_path):
    assert steer_state(launch, tmp_path, "approval", []) == "approval"
    run_steer(launch, tmp_path, "end", {"session_id": "tst", "cwd": str(tmp_path)})
    assert not (tmp_path / "state/tst").exists()


@pytest.mark.parametrize("session_id", ["../escape", "a/b", ""])
def test_a_session_id_that_is_not_a_plain_name_writes_nothing(launch, tmp_path, session_id):
    run_steer(launch, tmp_path, "done", {"session_id": session_id, "cwd": str(tmp_path)})
    assert sorted(p.name for p in (tmp_path / "state").iterdir()) == []
    assert not (tmp_path / "escape").exists()


def steer_sends(launch, tmp_path, comm, event="done", sessions=None):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    opens, sender = tmp_path / "open.log", tmp_path / "sender.pid"
    shim(bindir, "pgrep", f'echo "$PPID" >>{sender}\necho 4242')
    shim(
        bindir,
        "ps",
        f"case \"$*\" in *'-p 4242'*) printf '%s\\n' {shlex.quote(comm)} ;; *) exec /bin/ps \"$@\" ;; esac",
    )
    shim(bindir, "open", f"printf '%s|' \"$@\" >>{opens}\necho >>{opens}")
    state = tmp_path / "state"
    state.mkdir()
    for name, line in (sessions or {}).items():
        (state / name).write_text(line)
    run_steer(launch, tmp_path, event, {"session_id": "tst", "cwd": str(tmp_path)})
    deadline = time.monotonic() + 10
    while not sender.exists():
        if time.monotonic() > deadline:
            pytest.fail("steer never looked for a running Steer")
        time.sleep(0.02)
    pid = int(sender.read_text().split()[0])
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.02)
    else:
        pytest.fail("steer's detached sender never finished")
    return opens.read_text().splitlines() if opens.exists() else []


@pytest.mark.parametrize(
    ("comm", "bundle"),
    [
        pytest.param("/Applications/Steer.app/Contents/MacOS/Steer", "/Applications/Steer.app", id="installed"),
        pytest.param(
            f"{HOME}/Developer/steer/Steer Dev.app/Contents/MacOS/Steer", f"{HOME}/Developer/steer/Steer Dev.app", id="Dev"
        ),
        pytest.param(
            f"{HOME}/Developer/steer/Steer.app/Contents/MacOS/Steer", f"{HOME}/Developer/steer/Steer.app", id="release build"
        ),
        pytest.param("", None, id="exiting"),
        pytest.param("/usr/local/bin/Steer", None, id="not a bundle"),
        pytest.param("/tmp/evil.app/Contents/MacOS/Steer", None, id="foreign bundle"),
    ],
)
def test_sends_go_to_the_running_steers_own_bundle(launch, tmp_path, comm, bundle):
    calls = steer_sends(launch, tmp_path, comm)
    if bundle is None:
        assert calls == []
        return
    assert all(c.startswith(f"-g|-a|{bundle}|steer://") for c in calls), calls
    assert sorted(c.split("|steer://", 1)[1].rstrip("|") for c in calls) == [
        "haptic/double",
        "mute-light/off",
        "player-lights/1",
    ]


def test_player_lights_count_waiting_sessions_and_drop_dead_ones(launch, tmp_path):
    now = int(time.time())
    sessions = {
        "asking": f"approval\t/x\t0\t{now - 10}\n",
        "long-done": f"done\t/x\t0\t{now - 4000}\n",
        "crashed": f"idle\t/x\t99999999\t{now}\n",
        "abandoned": f"done\t/x\t0\t{now - 50000}\n",
    }
    calls = steer_sends(
        launch, tmp_path, "/Applications/Steer.app/Contents/MacOS/Steer", event="working", sessions=sessions
    )
    assert [c.split("|steer://", 1)[1].rstrip("|") for c in calls] == ["player-lights/1", "mute-light/pulse"]
    assert sorted(p.name for p in (tmp_path / "state").iterdir()) == ["asking", "long-done", "tst"]


def rex_flag(launch, tmp_path, payload, claudes):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    shim(bindir, "rex", 'echo "rex $*"')
    claude = tmp_path / "claude"
    claude.symlink_to("/bin/bash")
    stdin, out, go, done = (tmp_path / n for n in ("in.json", "out", "go", "done"))
    stdin.write_text(payload)
    command = f"{shlex.join(launch('rex-session-start.py'))} <{stdin} >{out}"
    for _ in range(claudes):
        command = f"{claude} -c {shlex.quote(command + '; true')}"
    orphan = f"(while [ ! -e {go} ]; do sleep 0.01; done; {command}; touch {done}) &"
    env = dict(os.environ, PATH=f"{bindir}{os.pathsep}{os.environ['PATH']}")
    subprocess.run(["/bin/sh", "-c", orphan], env=env, check=True)
    go.touch()
    deadline = time.monotonic() + 10
    while not done.exists():
        if time.monotonic() > deadline:
            pytest.fail("rex-session-start never finished")
        time.sleep(0.02)
    lines = out.read_text().splitlines()
    assert len(lines) == 1, lines
    assert lines[0].startswith("rex __internal session-start --agent claude --feature-session-naming=")
    return lines[0].rsplit("=", 1)[1]


@pytest.mark.parametrize(
    ("payload", "claudes", "want"),
    [
        pytest.param('{"source": "startup"}', 1, "true", id="fresh top-level claude names the session"),
        pytest.param("{}", 1, "true", id="no source reads as a fresh start"),
        pytest.param("not json", 1, "true", id="malformed input still gets rex's context"),
        pytest.param('{"source": "resume"}', 1, "false", id="resume keeps the label"),
        pytest.param('{"source": "compact"}', 1, "false", id="compact keeps the label"),
        pytest.param('{"source": "startup", "agent_id": "a1"}', 1, "false", id="a subagent never renames"),
        pytest.param('{"source": "startup"}', 2, "false", id="claude nested in claude never renames"),
    ],
)
def test_only_a_fresh_top_level_claude_renames_the_rex_session(launch, tmp_path, payload, claudes, want):
    assert rex_flag(launch, tmp_path, payload, claudes) == want
