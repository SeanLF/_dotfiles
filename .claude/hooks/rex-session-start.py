#!/usr/bin/env python3
import os
import subprocess

from hook_lib import read_payload


def nested_claude():
    try:
        table = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,comm="], capture_output=True, text=True, check=False
        ).stdout
    except OSError:
        return False
    parent, comm = {}, {}
    for line in table.splitlines():
        fields = line.split(None, 2)
        if len(fields) >= 2:
            parent[int(fields[0])] = int(fields[1])
            comm[int(fields[0])] = fields[2].rstrip() if len(fields) > 2 else ""
    seen = 0
    pid = os.getppid()
    for _ in range(len(parent) + 1):
        if pid <= 1:
            break
        if os.path.basename(comm.get(pid, "")) == "claude":
            seen += 1
            if seen >= 2:
                return True
        pid = parent.get(pid, 0)
    return False


def main():
    data = read_payload()
    naming = data.get("source") in (None, "", "startup") and data.get("agent_id") is None
    if naming and nested_claude():
        naming = False
    flag = "true" if naming else "false"
    try:
        subprocess.run(
            ["rex", "__internal", "session-start", "--agent", "claude", f"--feature-session-naming={flag}"],
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass


if __name__ == "__main__":
    main()
