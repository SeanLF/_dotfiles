import hashlib
import importlib.machinery
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CC = ROOT / "bin/codex-config"
LIVE = """model = "old-model"
approvals_reviewer = "user"
notify = ["/some/app/path"]

[projects."/Users/x/Documents/some area"]
trust_level = "trusted"

[hooks.state."/Users/x/.codex/hooks.json:pre_tool_use:0:0"]
trusted_hash = "abc123"

[notice]
hide_full_access_warning = true

[notice.model_migrations]
"gpt-5.3-codex" = "gpt-5.4"

[tui.model_availability_nux]
"gpt-5.5" = 4

[mcp_servers.node_repl]
command = "/Applications/App.app/node"

[mcp_servers.node_repl.env]
APP_VERSION = "26.901"

[mcp_servers.xcode]
command = "xcrun"
args = ["mcpbridge"]

[mcp_servers.xcode.tools.OldTool]
approval_mode = "approve"

[plugins."bundled@openai-bundled"]
enabled = true

[plugins."superpowers@openai-curated"]
enabled = false
"""
TRACKED = """model = "new-model"
approvals_reviewer = "user"

[notice]
hide_full_access_warning = true

[mcp_servers.xcode]
command = "xcrun"
args = ["mcpbridge"]

[mcp_servers.xcode.tools.NewTool]
approval_mode = "approve"

[plugins."superpowers@openai-curated"]
enabled = true
"""
HOOKS = """{
  "hooks": {
    "PreToolUse": [
      { "matcher": "^Bash$", "hooks": [{ "type": "command", "command": "a.sh" }, { "type": "command", "command": "b.sh" }] }
    ],
    "SubagentStop": [{ "hooks": [{ "type": "command", "command": "c.sh" }] }]
  }
}
"""


class Config:
    def __init__(self, tmp):
        self.live = tmp / "config.toml"
        self.tracked = tmp / "tracked.toml"
        self.hooks = tmp / "hooks.json"
        self.bak = tmp / "bak"
        self.live.write_text(LIVE)
        self.tracked.write_text(TRACKED)

    def run(self, *args):
        return subprocess.run(
            [str(CC), *args]
            + ["--live", str(self.live), "--tracked", str(self.tracked)]
            + ["--hooks", str(self.hooks), "--backup-dir", str(self.bak)],
            capture_output=True,
            check=False,
            text=True,
        )

    def data(self):
        with self.live.open("rb") as fh:
            return tomllib.load(fh)

    def backups(self):
        return len(list(self.bak.rglob("config.toml")))

    def digest(self):
        return hashlib.sha256(self.live.read_bytes()).hexdigest()

    def trust(self, *labels):
        with self.live.open("a") as fh:
            for i, label in enumerate(labels):
                fh.write(
                    f'\n[hooks.state."{self.hooks}:{label}"]\ntrusted_hash = "h{i}"\n'
                )


@pytest.fixture
def config(tmp_path):
    return Config(tmp_path)


@pytest.fixture
def applied(config):
    config.run("--apply")
    return config


def test_check_exits_1_when_an_owned_key_differs(config):
    assert config.run("--check").returncode == 1


@pytest.mark.parametrize(
    "pattern",
    [
        r'^model: tracked="new-model" live="old-model"$',
        "OldTool",
        "NewTool",
        "superpowers",
    ],
    ids=["changed-scalar", "stale-subkey", "missing-subkey", "plugin-flag"],
)
def test_check_names_each_drifted_owned_key(config, pattern):
    lines = config.run("--check").stdout.splitlines()
    assert len([line for line in lines if re.search(pattern, line)]) == 1


def test_check_does_not_report_keys_only_the_live_file_has(config):
    out = config.run("--check").stdout
    assert not re.search("projects|node_repl|notify|bundled", out)


def test_check_exits_0_after_apply(applied):
    assert applied.run("--check").returncode == 0


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("model",), "new-model"),
        (
            ("mcp_servers", "xcode", "tools", "NewTool", "approval_mode"),
            "approve",
        ),
        (("plugins", "superpowers@openai-curated", "enabled"), True),
        (("projects", "/Users/x/Documents/some area", "trust_level"), "trusted"),
        (
            (
                "hooks",
                "state",
                "/Users/x/.codex/hooks.json:pre_tool_use:0:0",
                "trusted_hash",
            ),
            "abc123",
        ),
        (("mcp_servers", "node_repl", "env", "APP_VERSION"), "26.901"),
        (("plugins", "bundled@openai-bundled", "enabled"), True),
        (("notice", "model_migrations", "gpt-5.3-codex"), "gpt-5.4"),
        (("tui", "model_availability_nux", "gpt-5.5"), 4),
        (("notify", 0), "/some/app/path"),
    ],
    ids=[
        "owned-scalar-updated",
        "owned-table-new-subkey",
        "owned-plugin-flag-updated",
        "project-trust-preserved",
        "hook-trust-hash-preserved",
        "app-mcp-server-preserved",
        "app-plugin-preserved",
        "codex-notice-subtable-preserved",
        "tui-state-preserved",
        "live-only-top-level-key-preserved",
    ],
)
def test_apply_sets_owned_keys_and_keeps_the_rest(applied, path, value):
    node = applied.data()
    for key in path:
        node = node[key]
    assert node == value


def test_apply_replaces_an_owned_table_whole(applied):
    assert "OldTool" not in applied.data()["mcp_servers"]["xcode"]["tools"]


def test_apply_writes_a_backup_first(applied):
    assert applied.backups() == 1


def test_a_second_apply_is_a_byte_identical_no_op_without_a_second_backup(applied):
    before = applied.digest()
    applied.run("--apply")
    assert applied.digest() == before
    assert applied.backups() == 1


def test_render_agrees_with_the_file_on_disk(applied):
    rendered = applied.run("--render").stdout.encode()
    assert hashlib.sha256(rendered).hexdigest() == applied.digest()


@pytest.mark.parametrize(
    "tracked",
    [
        'model = "x"\n\n[projects."/p"]\ntrust_level = "trusted"\n',
        'model = "x"\n\n[hooks.state."k"]\ntrusted_hash = "h"\n',
    ],
    ids=["projects", "hooks-state"],
)
def test_a_tracked_file_carrying_machine_state_is_refused(config, tmp_path, tracked):
    leak = tmp_path / "leak.toml"
    leak.write_text(tracked)
    rc = subprocess.run(
        [str(CC), "--check", "--live", str(config.live), "--tracked", str(leak)],
        capture_output=True,
        check=False,
    ).returncode
    assert rc == 2


def test_the_real_tracked_file_carries_neither(config):
    tracked = ROOT / ".codex/config.toml"
    rc = subprocess.run(
        [str(CC), "--check", "--live", str(config.live), "--tracked", str(tracked)],
        capture_output=True,
        check=False,
    ).returncode
    assert rc == 1


@pytest.fixture
def hooks(config):
    config.hooks.write_text(HOOKS)
    return config


def test_hooks_trust_exits_1_listing_all_three_untrusted_handlers(hooks):
    result = hooks.run("--hooks-trust")
    assert result.returncode == 1
    assert len(result.stdout.splitlines()) == 3


def test_trust_keys_are_path_event_label_group_handler(hooks):
    hooks.trust("pre_tool_use:0:0", "pre_tool_use:0:1")
    assert hooks.run("--hooks-trust").stdout.splitlines() == ["SubagentStop[0][0] c.sh"]


def test_hooks_trust_exits_0_once_every_handler_is_trusted(hooks):
    hooks.trust("pre_tool_use:0:0", "pre_tool_use:0:1", "subagent_stop:0:0")
    assert hooks.run("--hooks-trust").returncode == 0


class Setup:
    def __init__(self, tmp):
        self.home = tmp / "home"
        self.codex = tmp / "codex"
        self.home.mkdir()
        self.codex.mkdir()
        shutil.copy(ROOT / ".codex/hooks.json", self.codex / "hooks.json")
        (self.codex / "config.toml").write_text('model = "stale"\n')

    def run(self, script, *args):
        env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.codex))
        return subprocess.run(
            ["bash", str(script), *args],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        ).stdout.splitlines()

    def live(self):
        with (self.codex / "config.toml").open("rb") as fh:
            return tomllib.load(fh)


def count(lines, pattern):
    return len([line for line in lines if re.search(pattern, line)])


@pytest.fixture
def setup(tmp_path):
    return Setup(tmp_path)


@pytest.fixture
def dry_run(setup):
    return setup.run(ROOT / "setup.sh", "--dry-run", "codex")


def test_setup_dry_run_reports_the_drift(dry_run):
    assert count(dry_run, "^  model: tracked=") == 1


def test_setup_dry_run_reports_the_untrusted_hooks(dry_run):
    assert count(dry_run, "run /hooks") == 1


def test_setup_dry_run_reaches_the_end_despite_the_drift(dry_run):
    assert count(dry_run, "^Done!$") == 1


def test_setup_dry_run_leaves_the_live_file_alone(setup, dry_run):
    assert (setup.codex / "config.toml").read_text() == 'model = "stale"\n'


def test_control_a_bare_check_assignment_never_reaches_the_end(setup, tmp_path):
    bare = tmp_path / "bare"
    bare.mkdir()
    for entry in [*ROOT.glob("[!.]*"), ROOT / ".codex"]:
        if entry.name != "setup":
            (bare / entry.name).symlink_to(entry)
    shutil.copytree(ROOT / "setup", bare / "setup")
    module = bare / "setup/modules/codex.sh"
    shipped = 'if out=$("$tool" --check 2>&1); then rc=0; else rc=$?; fi'
    text = module.read_text()
    module.write_text(text.replace(shipped, 'out=$("$tool" --check 2>&1); rc=$?'))
    assert module.read_text() != (ROOT / "setup/modules/codex.sh").read_text()
    assert count(setup.run(bare / "setup.sh", "--dry-run", "codex"), "^Done!$") == 0


@pytest.fixture
def applied_setup(setup):
    return setup, setup.run(ROOT / "setup.sh", "codex")


def test_setup_apply_updates_the_owned_key(applied_setup):
    setup, _ = applied_setup
    with (ROOT / ".codex/config.toml").open("rb") as fh:
        assert setup.live()["model"] == tomllib.load(fh)["model"]


def test_setup_apply_backs_up_under_the_temporary_home(applied_setup):
    setup, _ = applied_setup
    assert len(list((setup.home / ".dotfiles-backup").rglob("config.toml"))) == 1


def test_setup_does_not_forge_hook_trust(applied_setup):
    setup, _ = applied_setup
    assert "hooks" not in setup.live()


def test_setup_apply_still_says_to_run_hooks(applied_setup):
    _, out = applied_setup
    assert count(out, "run /hooks") == 1


@pytest.fixture
def symlinks_dry_run(setup):
    return setup.run(ROOT / "setup.sh", "--dry-run", "symlinks")


def test_the_symlink_module_links_hooks_json(symlinks_dry_run):
    assert count(symlinks_dry_run, "codex/hooks.json missing") == 1


def test_the_symlink_module_never_links_config_toml(symlinks_dry_run):
    assert count(symlinks_dry_run, "codex/config.toml") == 0


@pytest.fixture
def codex_config(monkeypatch):
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    loader = importlib.machinery.SourceFileLoader("codex_config", str(CC))
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader("codex_config", loader)
    )
    loader.exec_module(module)
    return module


@pytest.fixture
def real_live(config):
    real = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "config.toml"
    with (real if real.is_file() else config.live).open("rb") as fh:
        return tomllib.load(fh)


def test_render_round_trips_the_live_config(codex_config, real_live):
    assert tomllib.loads(codex_config.render(real_live)) == real_live


def test_control_a_changed_dict_renders_differently(codex_config, real_live):
    mutated = codex_config._deepcopy(real_live)
    mutated["model"] = "zz-negative-control"
    assert tomllib.loads(codex_config.render(mutated)) != real_live


def test_render_refuses_an_unrepresentable_value(codex_config):
    with pytest.raises(TypeError):
        codex_config.render({"bad": object()})
