import os
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.probe

PROMPT = (
    "Do exactly this, no commentary: 1) run the shell command: rg -rn base file.txt; "
    "2) paste the complete tool result of step 1 verbatim, including any denial or hook message, "
    "then print PROBE-END."
)


def test_a_headless_codex_session_runs_the_search_guard_and_the_model_sees_its_deny(tmp_path):
    if shutil.which("codex") is None:
        pytest.skip("codex CLI not found")
    if not (Path.home() / ".codex/hooks.json").is_file():
        pytest.skip("~/.codex/hooks.json not installed (run ./setup.sh symlinks)")
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    for key, value in (("user.email", "t@t"), ("user.name", "t")):
        subprocess.run(["git", "config", key, value], cwd=repo, check=True)
    (repo / "file.txt").write_text("base\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    no_agent = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CODEX_THREAD_ID")}
    subprocess.run(["git", "commit", "-qm", "chore: base"], cwd=repo, env=no_agent, check=True)

    out = subprocess.run(
        [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "--dangerously-bypass-hook-trust",
            "--sandbox",
            "workspace-write",
            "--ephemeral",
            "-m",
            "gpt-5.5",
            "-c",
            "model_reasoning_effort=low",
            PROMPT,
        ],
        cwd=repo,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    ).stdout
    tail = "\n".join(out.splitlines()[-20:])
    assert "is --replace, not --recursive" in out, (
        "no deny text in the transcript; Codex did not run the guard or its payload shape changed\n" + tail
    )
