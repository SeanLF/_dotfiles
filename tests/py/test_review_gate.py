import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MARKERS = {
    "claude": {"CLAUDECODE": "1"},
    "codex": {"CODEX_THREAD_ID": "01a0-test-thread"},
}
REVIEWER = "adversarial-reviewer"


@pytest.fixture(params=sorted(MARKERS))
def gated(request, sandbox):
    sandbox.agent = MARKERS[request.param]
    return sandbox


def committed(sb, text):
    sb.change(text)
    assert sb.commit() == 0


def unreviewed_push(sb):
    committed(sb, "agent")
    return sb.push()


def non_reviewer_push(sb):
    committed(sb, "more")
    sb.review("Explore")
    return sb.push()


def push_from_another_cwd(sb):
    committed(sb, "y")
    return sb.git("-C", str(sb.repo), "push", "-q", "origin", "HEAD", cwd="/")


def push_after_a_spent_hatch(sb):
    sb.hatch()
    committed(sb, "z")
    assert sb.push() == 0
    committed(sb, "z2")
    return sb.push()


def push_of_an_unreviewed_commit_under_a_hatched_one(sb):
    committed(sb, "z")
    sb.hatch()
    committed(sb, "z3")
    return sb.push()


def push_of_a_commit_made_after_the_review(sb):
    committed(sb, "p1")
    sb.review(REVIEWER)
    committed(sb, "p2")
    return sb.push()


REFUSED_PUSHES = {
    "unreviewed": unreviewed_push,
    "non-reviewer": non_reviewer_push,
    "another-cwd": push_from_another_cwd,
    "spent-hatch": push_after_a_spent_hatch,
    "hatch-over-unreviewed": push_of_an_unreviewed_commit_under_a_hatched_one,
    "after-review": push_of_a_commit_made_after_the_review,
}


@pytest.mark.parametrize("scenario", REFUSED_PUSHES)
def test_unplugging_the_gate_lets_every_refused_push_through(
    sandbox, monkeypatch, scenario
):
    sandbox.agent = MARKERS["claude"]
    monkeypatch.setenv("REVIEW_GATE_BIN", "/nonexistent")
    assert REFUSED_PUSHES[scenario](sandbox) == 0


def test_hand_typed_push_is_untouched(gated):
    gated.change("human")
    assert gated.commit(agent=False) == 0
    assert gated.push(agent=False) == 0


def test_unreviewed_agent_commit_is_allowed_and_pending(gated):
    gated.change("agent")
    assert gated.commit() == 0
    assert gated.pending() == 1


def test_ending_the_turn_is_blocked_once_while_head_is_pending(gated):
    committed(gated, "agent")
    assert gated.stop() == "block"
    assert gated.stop(active=True) == "allow"
    assert gated.stop() == "allow"


def test_unreviewed_push_is_refused(gated):
    assert unreviewed_push(gated) == 1


def test_a_review_of_head_clears_pending_the_stop_and_the_push(gated):
    committed(gated, "agent")
    gated.review(REVIEWER)
    assert gated.pending() == 0
    assert gated.stop() == "allow"
    assert gated.push() == 0


def test_a_codex_subagent_stop_for_the_reviewer_role_clears_pending(gated):
    committed(gated, "codex-reviewed")
    assert gated.pending() == 1
    gated.record_review(
        {
            "hook_event_name": "SubagentStop",
            "agent_type": "reviewer",
            "agent_id": "a1",
            "cwd": str(gated.repo),
        }
    )
    assert gated.pending() == 0
    assert gated.push() == 0


def test_a_general_purpose_fork_that_is_not_code_review_does_not_clear(gated):
    committed(gated, "fork-reviewed")
    gated.fork_review("Explore the repo")
    assert gated.pending() == 1


@pytest.mark.parametrize(
    ("task", "decision"),
    [
        (
            {
                "id": "r1",
                "type": "subagent",
                "status": "running",
                "agent_type": REVIEWER,
            },
            "allow",
        ),
        (
            {
                "id": "f1",
                "type": "subagent",
                "status": "running",
                "agent_type": "general-purpose",
                "description": "/code-review medium",
            },
            "allow",
        ),
        (
            {
                "id": "x1",
                "type": "subagent",
                "status": "running",
                "agent_type": "general-purpose",
                "description": "Explore",
            },
            "block",
        ),
    ],
    ids=["reviewer-running", "code-review-running", "only-non-reviewer-running"],
)
def test_a_stop_while_a_reviewer_runs_in_the_background_is_let_through(
    gated, task, decision
):
    committed(gated, "fork-reviewed")
    gated.unnudge()
    assert gated.stop(tasks=[task]) == decision


def test_a_forked_code_review_clears_pending_and_its_push(gated):
    committed(gated, "fork-reviewed")
    gated.fork_review("/code-review medium")
    assert gated.pending() == 0
    assert gated.push() == 0


def test_two_commits_each_reviewed_in_turn_push_without_a_range_review(gated):
    committed(gated, "c1")
    gated.review(REVIEWER)
    committed(gated, "c2")
    gated.review(REVIEWER)
    assert gated.push() == 0


def test_a_hatch_before_a_commit_is_consumed_by_that_commit(gated):
    gated.hatch()
    committed(gated, "trivial")
    assert gated.pending() == 0
    committed(gated, "trivial-next")
    assert gated.pending() == 1
    gated.review(REVIEWER)
    assert gated.push() == 0


def test_a_hatch_after_an_unreviewed_commit_clears_and_stamps_it(gated):
    committed(gated, "trivial2")
    assert gated.pending() == 1
    gated.hatch()
    assert gated.pending() == 0
    assert gated.push() == 0


def test_a_hatch_lets_the_turn_end_and_is_consumed(gated):
    committed(gated, "stop-hatch")
    gated.hatch()
    assert gated.stop() == "allow"
    assert not gated.hatch_left()
    assert gated.push() == 0


def test_a_human_commit_on_top_ends_the_pending_state(gated):
    committed(gated, "claude again")
    gated.change("human on top")
    assert gated.commit(agent=False, message="feat: human") == 0
    assert gated.pending() == 0


def test_a_non_reviewer_agent_does_not_clear_the_gate(gated):
    assert non_reviewer_push(gated) == 1


def test_a_lefthook_failure_aborts_the_commit_and_leaves_nothing_pending(gated):
    gated.change("x")
    assert gated.commit(LEFTHOOK_FAILS="1") == 1
    assert gated.pending() == 0


def test_git_dash_c_from_another_cwd_is_still_gated(gated):
    assert push_from_another_cwd(gated) == 1


def test_adversarial_reviewer_clears_the_gate(gated):
    committed(gated, "y")
    gated.review("adversarial-reviewer")
    assert gated.push() == 0


def test_force_hatch_lets_a_mechanical_change_through_once(gated):
    assert push_after_a_spent_hatch(gated) == 1


def test_a_hatch_covers_the_commit_it_met_not_the_earlier_unreviewed_one(gated):
    assert push_of_an_unreviewed_commit_under_a_hatched_one(gated) == 1
    gated.review(REVIEWER)
    assert gated.push() == 0


def test_a_review_does_not_cover_a_commit_made_after_it(gated):
    assert push_of_a_commit_made_after_the_review(gated) == 1
    gated.review(REVIEWER)
    assert gated.push() == 0


def test_one_review_covers_several_unpushed_commits(gated):
    committed(gated, "q1")
    committed(gated, "q2")
    gated.review(REVIEWER)
    assert gated.push() == 0


def test_a_hatched_follow_up_keeps_the_range_review_before_it(gated):
    committed(gated, "r1")
    committed(gated, "r2")
    gated.review(REVIEWER)
    gated.hatch()
    committed(gated, "r3")
    assert gated.push() == 0


def test_a_commit_in_another_worktree_leaves_this_one_pending(gated):
    wt = gated.repo.parent / "wt2"
    assert gated.git("worktree", "add", "-q", str(wt), "-b", "wt2-branch") == 0
    committed(gated, "main pending")
    gated.change("wt2 change", cwd=wt)
    assert gated.commit(cwd=wt, message="feat: in wt2") == 0
    assert gated.pending() == 1


def test_the_first_push_of_main_with_no_remote_refs_is_gated(gated, tmp_path):
    first = tmp_path / "first"
    assert gated.git("init", "-q", "-b", "main", str(first)) == 0
    gated.git("config", "user.email", "t@t", cwd=first)
    gated.git("config", "user.name", "t", cwd=first)
    for text, message in (("one\n", "chore: base"), ("two\n", "feat: more")):
        with (first / "a.txt").open("a") as fh:
            fh.write(text)
        gated.git("add", "-A", cwd=first)
        assert gated.commit(cwd=first, message=message) == 0
    head = gated.run("git", "rev-parse", "HEAD", cwd=first).stdout.strip()
    zero = "0" * 40
    assert (
        gated.run(str(ROOT / "bin/review-gate"), "--push", head, zero, cwd=first)
    ).returncode == 1


def test_a_review_in_a_linked_worktree_clears_it_and_its_push_passes(gated):
    wt = gated.repo.parent / "wt"
    assert gated.git("worktree", "add", "-q", str(wt), "-b", "wt-branch") == 0
    committed(gated, "main advances")
    gated.hatch()
    assert gated.push() == 0
    gated.change("worktree change", cwd=wt)
    assert gated.commit(cwd=wt, message="feat: inside a worktree") == 0
    gated.review(REVIEWER, cwd=wt)
    assert gated.pending(cwd=wt) == 0
    assert gated.git("push", "-qu", "origin", "wt-branch", cwd=wt) == 0


def gate_message_reviewers():
    text = (ROOT / "bin/review-gate").read_text()
    block = text.split("Running any ONE of these", 1)[1].split("\n\n", 1)[0]
    return [
        re.sub(r"\s*<-.*$", "", line).strip()
        for line in block.splitlines()[1:]
        if line.startswith("  ") and line.strip()
    ]


@pytest.fixture
def roster_repo(tmp_path, agent_free_env):
    repo = tmp_path / "roster"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    for key, value in (("user.email", "t@t"), ("user.name", "t")):
        subprocess.run(["git", "config", key, value], cwd=repo, check=True)
    (repo / "f.txt").write_text("one\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "chore: base"], cwd=repo, check=True)
    with (repo / "f.txt").open("a") as fh:
        fh.write("two\n")
    return repo


def clears(repo, agent):
    if agent.startswith("/"):
        payload = {
            "agent_id": "f",
            "agent_type": "general-purpose",
            "cwd": str(repo),
            "background_tasks": [
                {
                    "id": "f",
                    "status": "running",
                    "agent_type": "general-purpose",
                    "description": agent,
                }
            ],
        }
    else:
        payload = {"agent_type": agent, "cwd": str(repo)}
    subprocess.run(
        [str(ROOT / "bin/record-review")],
        input=json.dumps(payload),
        capture_output=True,
        check=False,
        text=True,
    )
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    stamps = repo / ".git/claude-reviewed-commits"
    return stamps.exists() and head in stamps.read_text().splitlines()


def test_the_scrape_found_the_reviewer_list():
    assert len(gate_message_reviewers()) >= 5


@pytest.mark.parametrize("agent", gate_message_reviewers())
def test_every_reviewer_the_gate_message_names_clears_it(roster_repo, agent):
    assert clears(roster_repo, agent)


@pytest.mark.parametrize(
    "agent",
    [
        "superpowers:code-reviewer",
        "feature-dev:code-reviewer",
        "pr-review-toolkit:code-reviewer",
        "general-purpose",
        "Explore",
    ],
)
def test_an_agent_the_message_does_not_name_does_not_clear(roster_repo, agent):
    assert not clears(roster_repo, agent)


def handlers(manifest, event):
    data = json.loads((ROOT / manifest).read_text())
    return [
        h.get("command", "")
        for group in data.get("hooks", {}).get(event, [])
        for h in group.get("hooks", [])
    ]


def test_record_review_is_wired_to_subagent_stop():
    hits = handlers(".claude/settings.json", "SubagentStop")
    assert sum("record-review" in c for c in hits) == 1


def test_record_review_is_not_wired_to_post_tool_use():
    hits = handlers(".claude/settings.json", "PostToolUse")
    assert not any("record-review" in c for c in hits)


def test_review_gate_stop_is_not_wired_to_stop():
    hits = handlers(".claude/settings.json", "Stop") + handlers(
        ".codex/hooks.json", "Stop"
    )
    assert not any("review-gate --stop" in c for c in hits)


def test_nothing_gates_edits_mid_task():
    hits = handlers(".claude/settings.json", "PreToolUse")
    assert not any("pending-review-guard" in c for c in hits)


def test_git_push_no_verify_is_denied_in_both_flag_positions():
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    deny = settings.get("permissions", {}).get("deny", [])
    assert len([d for d in deny if re.match(r"Bash\(git push .*--no-verify", d)]) == 2


@pytest.fixture
def no_lefthook(sandbox, monkeypatch):
    assert sandbox.git("checkout", "-qb", "side", agent=False) == 0
    sandbox.change("side")
    assert sandbox.commit(agent=False, message="feat: side") == 0
    assert sandbox.git("checkout", "-q", "-", agent=False) == 0
    (sandbox.repo / "side.txt").write_text("main\n")
    sandbox.git("add", "-A")
    assert sandbox.commit(agent=False, message="feat: main") == 0
    path = [
        d
        for d in os.environ["PATH"].split(os.pathsep)
        if not os.access(os.path.join(d, "lefthook"), os.X_OK)
    ]
    monkeypatch.setenv("PATH", os.pathsep.join(path))
    return sandbox


def test_no_lefthook_is_left_on_path(no_lefthook):
    assert shutil.which("lefthook") is None


def test_without_lefthook_the_merge_is_refused(no_lefthook):
    assert (
        no_lefthook.git("merge", "-q", "--no-ff", "--no-edit", "side", agent=False) == 1
    )


def test_without_lefthook_the_push_is_refused(no_lefthook):
    assert no_lefthook.push(agent=False) == 1


def test_without_lefthook_the_commit_is_refused(no_lefthook):
    no_lefthook.change("x")
    assert no_lefthook.commit(agent=False, message="feat: x") == 1
