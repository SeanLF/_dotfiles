import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CODEX_EVENTS = {
    "SessionStart",
    "SessionEnd",
    "SubagentStart",
    "PreToolUse",
    "PermissionRequest",
    "PostToolUse",
    "PreCompact",
    "PostCompact",
    "UserPromptSubmit",
    "SubagentStop",
    "Stop",
    "Interrupt",
}
CODEX_MARKER = {"CODEX_THREAD_ID": "01a0-test"}


def manifest(root=ROOT):
    return json.loads((root / ".codex/hooks.json").read_text())


def claude_settings():
    return json.loads((ROOT / ".claude/settings.json").read_text())


def expand(cmd, root=ROOT):
    home = os.path.expanduser("~")
    for prefix, target in (
        ("~/.claude/hooks/", f"{root}/.claude/hooks/"),
        ("~/Developer/_dotfiles/", f"{root}/"),
        ("~", home),
    ):
        if cmd.startswith(prefix):
            return target + cmd[len(prefix) :]
    return cmd


def commands(data, event, matcher=None):
    return [
        h["command"]
        for group in data["hooks"].get(event, [])
        if matcher is None or group.get("matcher") == matcher
        for h in group["hooks"]
    ]


def all_handlers():
    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "command":
                yield node["command"]
            for value in node.values():
                yield from walk(value)
        elif isinstance(node, list):
            for value in node:
                yield from walk(value)

    return list(walk(manifest()))


def run_event(repo, event, tool, payload, root=ROOT):
    for group in manifest(root)["hooks"].get(event, []):
        matcher = group.get("matcher", "")
        if matcher and not re.search(matcher, tool):
            continue
        for handler in group["hooks"]:
            out = subprocess.run(
                ["bash", "-c", expand(handler["command"], root)],
                cwd=repo,
                input=json.dumps(payload),
                capture_output=True,
                check=False,
                text=True,
            ).stdout
            try:
                data = json.loads(out)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            specific = data.get("hookSpecificOutput") or {}
            if specific.get("permissionDecision") == "deny":
                return "deny"
            if data.get("decision") == "block":
                return "block"
    return "allow"


def tool_call(repo, tool, command):
    return {
        "hook_event_name": "PreToolUse",
        "session_id": "codex-test",
        "turn_id": "t",
        "cwd": str(repo),
        "tool_name": tool,
        "tool_use_id": "call_x",
        "tool_input": {"command": command},
    }


def turn_end(repo):
    return {
        "hook_event_name": "Stop",
        "session_id": "s",
        "turn_id": "t",
        "cwd": str(repo),
        "stop_hook_active": False,
        "last_assistant_message": "done",
    }


def subagent_stop(repo, role, agent_id):
    return {
        "hook_event_name": "SubagentStop",
        "session_id": "s",
        "turn_id": "t",
        "cwd": str(repo),
        "agent_id": agent_id,
        "agent_type": role,
        "stop_hook_active": False,
        "last_assistant_message": "ok",
    }


def codex_commit(sb, text):
    sb.change(text)
    assert sb.commit(message=f"feat: {text}") == 0


def pending(sb):
    return (sb.repo / ".git/claude-pending-review").exists()


@pytest.fixture
def repo(sandbox):
    sandbox.agent = CODEX_MARKER
    return sandbox


def test_hooks_json_is_valid_json():
    assert isinstance(manifest(), dict)


@pytest.mark.parametrize("event", sorted(manifest()["hooks"]))
def test_every_event_is_one_codex_fires(event):
    assert event in CODEX_EVENTS


@pytest.mark.parametrize("cmd", all_handlers())
def test_every_handler_names_an_executable(cmd):
    assert os.access(expand(cmd.split(" ", 1)[0]), os.X_OK)


def test_bash_guards_are_the_same_set_as_claudes():
    assert sorted(commands(manifest(), "PreToolUse", "^Bash$")) == sorted(
        commands(claude_settings(), "PreToolUse", "Bash")
    )


def test_stop_handlers_match_claudes():
    assert commands(manifest(), "Stop") == commands(claude_settings(), "Stop")


def test_record_review_is_wired_to_subagent_stop():
    assert sum("record-review" in c for c in commands(manifest(), "SubagentStop")) == 1


def test_record_review_is_not_wired_to_post_tool_use():
    assert not any("record-review" in c for c in commands(manifest(), "PostToolUse"))


def test_session_end_handlers_fit_codexs_3s_ceiling():
    handlers = [
        h for g in manifest()["hooks"].get("SessionEnd", []) for h in g["hooks"]
    ]
    assert all(h.get("timeout", 1) <= 3 for h in handlers)


def test_rg_rn_is_denied_by_the_search_guard(repo):
    payload = tool_call(repo.repo, "Bash", "rg -rn foo")
    assert run_event(repo.repo, "PreToolUse", "Bash", payload) == "deny"


def test_git_status_is_allowed(repo):
    payload = tool_call(repo.repo, "Bash", "git status")
    assert run_event(repo.repo, "PreToolUse", "Bash", payload) == "allow"


def test_ending_a_turn_on_a_clean_head_is_allowed(repo):
    assert run_event(repo.repo, "Stop", "", turn_end(repo.repo)) == "allow"


def test_post_commit_marks_a_codex_commit_pending_and_the_turn_may_still_end(repo):
    codex_commit(repo, "agent")
    assert pending(repo)
    assert run_event(repo.repo, "Stop", "", turn_end(repo.repo)) == "allow"


def test_edits_are_never_gated_mid_task(repo):
    codex_commit(repo, "agent")
    payload = tool_call(repo.repo, "apply_patch", "x")
    assert run_event(repo.repo, "PreToolUse", "apply_patch", payload) == "allow"


def test_subagent_stop_for_the_reviewer_clears_the_pending_commit(repo):
    codex_commit(repo, "agent")
    stop = subagent_stop(repo.repo, "reviewer", "a1")
    run_event(repo.repo, "SubagentStop", "reviewer", stop)
    assert not pending(repo)
    assert run_event(repo.repo, "Stop", "", turn_end(repo.repo)) == "allow"


def test_subagent_stop_for_another_role_leaves_the_commit_pending(repo):
    codex_commit(repo, "more")
    stop = subagent_stop(repo.repo, "explorer", "a2")
    run_event(repo.repo, "SubagentStop", "explorer", stop)
    assert pending(repo)


def reviewer_role():
    with (ROOT / ".codex/agents/reviewer.toml").open("rb") as fh:
        return tomllib.load(fh)


def test_the_reviewer_role_parses_as_toml():
    assert isinstance(reviewer_role(), dict)


def test_the_role_is_named_reviewer():
    assert reviewer_role()["name"] == "reviewer"


def test_the_role_pins_a_model():
    assert "model" in reviewer_role()


def test_a_disabled_guard_in_a_copy_fails_there_not_here(repo, tmp_path):
    copy = tmp_path / "copy"
    for part in (".claude/hooks", ".codex", "bin"):
        shutil.copytree(ROOT / part, copy / part, symlinks=True)
    guard = copy / ".claude/hooks/search-tool-guard.sh"
    guard.chmod(0o644)
    payload = tool_call(repo.repo, "Bash", "rg -rn foo")
    assert run_event(repo.repo, "PreToolUse", "Bash", payload, root=copy) == "allow"
    assert not os.access(expand("~/.claude/hooks/search-tool-guard.sh", copy), os.X_OK)
    assert run_event(repo.repo, "PreToolUse", "Bash", payload) == "deny"
