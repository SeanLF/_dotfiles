import shutil
import subprocess
import time

import pytest

PROMPT = (
    "Use the Task tool to launch one subagent with subagent_type "
    "'code-simplifier:code-simplifier' and the prompt 'Read f.txt and report its "
    "line count. Do not edit anything.' Wait for it, then report what it said."
)


def git(repo, *args):
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, check=True, text=True
    ).stdout.strip()


@pytest.mark.probe
def test_review_stamp_is_written_at_subagent_completion_not_spawn(
    tmp_path, agent_free_env
):
    if shutil.which("claude") is None:
        pytest.fail("claude CLI not found")
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    (repo / "f.txt").write_text("one\ntwo\nthree\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "chore: base")
    artifact = repo / ".git/claude-reviewed-commits"
    artifact.unlink(missing_ok=True)

    agent = subprocess.Popen(
        ["claude", "-p", PROMPT, "--permission-mode", "acceptEdits"],
        cwd=repo,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    early = False
    for _ in range(3):
        time.sleep(2)
        if artifact.exists():
            early = True
            break
    agent.wait()

    head = git(repo, "rev-parse", "HEAD")
    late = artifact.exists() and head in artifact.read_text().splitlines()
    assert not early, "stamp written while the subagent was still running"
    assert late, "HEAD not stamped after completion; re-read bin/record-review"
