import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

PING = """#!/bin/bash
echo "$$" >>"$PING_LOG"
exit "${PING_EXIT:-1}"
"""


@pytest.fixture
def online(tmp_path):
    shims = tmp_path / "bin"
    shims.mkdir()
    (shims / "ping").write_text(PING)
    (shims / "sleep").write_text("#!/bin/bash\nexit 0\n")
    for shim in shims.iterdir():
        shim.chmod(0o755)
    log = tmp_path / "pings"

    def run(timeout, ping_exit):
        log.write_text("")
        env = dict(os.environ)
        env.update(
            PATH=f"{shims}{os.pathsep}{env['PATH']}",
            PING_LOG=str(log),
            PING_EXIT=str(ping_exit),
        )
        result = subprocess.run(
            [str(ROOT / "bin/online"), "-q", str(timeout)],
            env=env,
            capture_output=True,
            check=False,
            text=True,
            timeout=30,
        )
        return result.returncode, len(log.read_text().splitlines())

    return run


def test_unreachable_host_times_out_with_exit_1(online):
    code, _ = online(5, ping_exit=1)
    assert code == 1


def test_unreachable_host_is_pinged_until_the_timeout(online):
    _, pings = online(5, ping_exit=1)
    assert pings == 5


def test_reachable_host_exits_0(online):
    code, _ = online(5, ping_exit=0)
    assert code == 0


def test_reachable_host_is_pinged_once(online):
    _, pings = online(5, ping_exit=0)
    assert pings == 1
