import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GIT_HOOKS = ("pre-commit", "post-commit", "pre-push", "pre-merge-commit", "commit-msg")
FAKE_LEFTHOOK = """#!/bin/bash
[ "${LEFTHOOK_FAILS:-0}" = "1" ] && { echo "lefthook: lint failed" >&2; exit 1; }
exit 0
"""


class Sandbox:
    def __init__(self, repo, remote):
        self.repo = repo
        self.remote = remote
        self.agent = {}

    def env(self, agent, extra):
        env = dict(os.environ)
        if agent:
            env.update(self.agent)
        env.update(extra)
        return env

    def run(self, *cmd, agent=True, cwd=None, stdin=None, **extra):
        return subprocess.run(
            cmd,
            cwd=cwd or self.repo,
            env=self.env(agent, extra),
            input=stdin,
            capture_output=True,
            check=False,
            text=True,
        )

    def git(self, *args, agent=True, cwd=None, **extra):
        return self.run("git", *args, agent=agent, cwd=cwd, **extra).returncode

    def change(self, text, cwd=None):
        where = Path(cwd or self.repo)
        with (where / "file.txt").open("a") as fh:
            fh.write(text + "\n")
        self.git("add", "-A", cwd=where)

    def commit(self, agent=True, cwd=None, message="feat: change", **extra):
        return self.git("commit", "-qm", message, agent=agent, cwd=cwd, **extra)

    def push(self, agent=True, cwd=None):
        return self.git("push", "-q", "origin", "HEAD", agent=agent, cwd=cwd)

    def gate(self, *args, cwd=None, stdin=None):
        return self.run(os.environ["REVIEW_GATE_BIN"], *args, cwd=cwd, stdin=stdin)

    def pending(self, cwd=None):
        return self.gate("--pending", cwd=cwd).returncode

    def stop(self, active=False, tasks=()):
        payload = {
            "hook_event_name": "Stop",
            "cwd": str(self.repo),
            "stop_hook_active": active,
            "background_tasks": list(tasks),
        }
        out = self.gate("--stop", cwd="/", stdin=json.dumps(payload)).stdout
        if not out.strip():
            return "allow"
        return json.loads(out).get("decision") or "allow"

    def record_review(self, payload, cwd=None):
        self.run(str(ROOT / "bin/record-review"), cwd=cwd, stdin=json.dumps(payload))

    def review(self, agent_type, cwd=None):
        self.record_review(
            {"agent_type": agent_type, "cwd": str(cwd or self.repo)}, cwd=cwd
        )

    def fork_review(self, description):
        self.record_review(
            {
                "hook_event_name": "SubagentStop",
                "agent_id": "f1",
                "agent_type": "general-purpose",
                "cwd": str(self.repo),
                "background_tasks": [
                    {
                        "id": "f1",
                        "type": "subagent",
                        "status": "running",
                        "description": description,
                        "agent_type": "general-purpose",
                    }
                ],
            }
        )

    def git_path(self, flag, name):
        out = self.run("git", "rev-parse", flag).stdout.strip()
        return (self.repo / out / name).resolve()

    def hatch(self):
        self.git_path("--git-common-dir", "claude-review-force").touch()

    def hatch_left(self):
        return self.git_path("--git-common-dir", "claude-review-force").exists()

    def unnudge(self):
        self.git_path("--git-dir", "claude-stop-nudged").unlink(missing_ok=True)


@pytest.fixture
def agent_free_env(monkeypatch):
    for name in list(os.environ):
        if name in ("CLAUDECODE", "CODEX_THREAD_ID") or name in (
            "GIT_DIR",
            "GIT_WORK_TREE",
            "GIT_INDEX_FILE",
            "GIT_COMMON_DIR",
            "GIT_OBJECT_DIRECTORY",
        ):
            monkeypatch.delenv(name)
    monkeypatch.setenv("REVIEW_GATE_BIN", str(ROOT / "bin/review-gate"))


@pytest.fixture
def sandbox(tmp_path, monkeypatch, agent_free_env):
    repo, remote = tmp_path / "repo", tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    hooks, fakebin = repo / ".githooks", repo / "fakebin"
    hooks.mkdir()
    fakebin.mkdir()
    for name in GIT_HOOKS:
        (hooks / name).write_bytes((ROOT / "git/hooks" / name).read_bytes())
        (hooks / name).chmod(0o755)
    (fakebin / "lefthook").write_text(FAKE_LEFTHOOK)
    (fakebin / "lefthook").chmod(0o755)
    (repo / "lefthook.yml").touch()
    (repo / "file.txt").write_text("base\n")
    monkeypatch.setenv("PATH", f"{fakebin}{os.pathsep}{os.environ['PATH']}")

    sb = Sandbox(repo, remote)
    for key, value in (
        ("user.email", "t@t"),
        ("user.name", "t"),
        ("hooks.lefthook", "true"),
        ("core.hooksPath", ".githooks"),
    ):
        sb.git("config", "--local", key, value)
    sb.git("add", "-A")
    assert sb.commit(agent=False, message="chore: base") == 0
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    sb.git("remote", "add", "origin", str(remote))
    assert sb.git("push", "-qu", "origin", "HEAD", agent=False) == 0
    return sb
