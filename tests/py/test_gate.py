import pytest
from conftest import ROOT

GATE = str(ROOT / "bin/gate")


@pytest.fixture
def gated(sandbox, monkeypatch):
    monkeypatch.setenv("GATE_BIN", GATE)
    sandbox.git("config", "--local", "gate.command", "test ! -e fail")
    sandbox.git("config", "--local", "gate.protect", "lefthook.yml")
    return sandbox


def run_gate(sb, **env):
    return sb.run(GATE, agent=False, **env)


def passed(sb, rev="HEAD"):
    sha = sb.run("git", "rev-parse", rev, agent=False).stdout.strip()
    return sb.run(GATE, "--passed", sha, agent=False).returncode == 0


def test_a_pass_stamps_the_commit(gated):
    first = run_gate(gated, GATE_EDIT="lefthook.yml")
    assert first.returncode == 1
    gated.change("x")
    gated.commit(agent=False, message="chore: x\n\nGate-Edit: first gate on this repo")
    assert run_gate(gated, GATE_EDIT="lefthook.yml").returncode == 0
    assert passed(gated)
    gated.change("y")
    gated.commit(agent=False)
    assert run_gate(gated).returncode == 0


def test_a_failing_command_leaves_no_note(gated):
    gated.change("x")
    gated.commit(agent=False, message="chore: x\n\nGate-Edit: first gate")
    (gated.repo / "fail").touch()
    gated.git("add", "fail")
    gated.commit(agent=False)
    assert run_gate(gated, GATE_EDIT="lefthook.yml").returncode != 0
    assert not passed(gated)


def test_a_dirty_tree_is_refused(gated):
    (gated.repo / "file.txt").write_text("changed\n")
    result = run_gate(gated, GATE_EDIT="lefthook.yml")
    assert result.returncode == 1
    assert "commit first" in result.stderr


def stamped_base(sb):
    sb.change("x")
    sb.commit(agent=False, message="chore: x\n\nGate-Edit: first gate")
    assert run_gate(sb, GATE_EDIT="lefthook.yml").returncode == 0


def test_an_edit_to_a_protected_path_needs_its_name_and_a_reason(gated):
    stamped_base(gated)
    (gated.repo / "lefthook.yml").write_text("pre-commit: {}\n")
    gated.git("add", "-A")
    gated.commit(agent=False, message="chore: weaken the hook")
    unnamed = run_gate(gated)
    assert unnamed.returncode == 1
    assert "lefthook.yml" in unnamed.stderr
    no_reason = run_gate(gated, GATE_EDIT="lefthook.yml")
    assert no_reason.returncode == 1
    assert "Gate-Edit" in no_reason.stderr
    gated.change("z")
    gated.commit(agent=False, message="chore: z\n\nGate-Edit: the hook moved to mise")
    assert run_gate(gated, GATE_EDIT="lefthook.yml").returncode == 0
    note = gated.run("git", "notes", "--ref=gate", "show", "HEAD", agent=False).stdout
    assert "gate edited: lefthook.yml" in note


def test_without_a_command_the_gate_refuses(sandbox):
    result = sandbox.run(GATE, agent=False)
    assert result.returncode == 2


def test_push_to_main_needs_a_gate_pass_when_required(gated):
    gated.git("config", "--local", "gate.required", "true")
    gated.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    branch = gated.run("git", "branch", "--show-current", agent=False).stdout.strip()
    gated.git("branch", "-m", branch, "main")
    gated.change("x")
    gated.commit(agent=False, message="chore: x\n\nGate-Edit: first gate")
    refused = gated.run("git", "push", "-q", "origin", "HEAD:main", agent=False)
    assert refused.returncode != 0
    assert "has not passed the gate" in refused.stderr
    assert (
        gated.run(
            "git",
            "push",
            "-q",
            "origin",
            "HEAD:main",
            agent=False,
            GATE_UNGATED="hotfix",
        ).returncode
        == 0
    )
    gated.change("y")
    gated.commit(agent=False)
    assert run_gate(gated, GATE_EDIT="lefthook.yml").returncode == 0
    assert (
        gated.run("git", "push", "-q", "origin", "HEAD:main", agent=False).returncode
        == 0
    )
    assert (
        gated.run("git", "push", "-q", "origin", "HEAD:side", agent=False).returncode
        == 0
    )


def test_from_a_subdirectory_it_checks_the_whole_repo(gated):
    stamped_base(gated)
    (gated.repo / "sub").mkdir()
    (gated.repo / "sub" / "x").write_text("x\n")
    (gated.repo / "lefthook.yml").write_text("pre-commit: {}\n")
    gated.git("add", "-A")
    gated.commit(agent=False, message="chore: weaken")
    result = gated.run(GATE, agent=False, cwd=gated.repo / "sub")
    assert result.returncode == 1
    assert "lefthook.yml" in result.stderr


def test_merging_a_gated_main_is_not_the_branch_s_edit(gated):
    stamped_base(gated)
    main = gated.run("git", "branch", "--show-current", agent=False).stdout.strip()
    gated.git("switch", "-qc", "feat")
    gated.change("feat")
    gated.commit(agent=False)
    gated.git("switch", "-q", main)
    (gated.repo / "lefthook.yml").write_text("pre-commit: {}\n")
    gated.git("add", "-A")
    gated.commit(agent=False, message="chore: hook\n\nGate-Edit: the hook moved")
    assert run_gate(gated, GATE_EDIT="lefthook.yml").returncode == 0
    gated.git("switch", "-q", "feat")
    assert gated.git("merge", "-q", "--no-edit", main) == 0
    assert run_gate(gated).returncode == 0


def test_a_note_for_another_command_does_not_count(gated):
    stamped_base(gated)
    assert passed(gated)
    gated.git("config", "--local", "gate.command", "test ! -e fail && true")
    assert not passed(gated)


def test_a_hand_written_note_does_not_count(gated):
    gated.git("notes", "--ref=gate", "add", "-m", "ok", "HEAD")
    assert not passed(gated)


def test_overriding_the_gate_on_push_says_so(gated):
    gated.git("config", "--local", "gate.required", "true")
    gated.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
    stamped_base(gated)
    pushed = gated.run("git", "push", "-q", "origin", "HEAD:main", agent=False)
    assert pushed.returncode == 0
    assert "gate overridden: GATE_BIN=" in pushed.stderr
