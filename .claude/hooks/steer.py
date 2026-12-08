#!/usr/bin/env python3
import json
import os
import re
import subprocess
import sys
import time

from hook_lib import text

HAPTICS = {"approval": "haptic/warning", "done": "haptic/double", "idle": "haptic/pulse"}
TSV_ESCAPES = str.maketrans({"\\": "\\\\", "\t": "\\t", "\n": "\\n", "\r": "\\r"})


def running_subagents(tasks):
    if isinstance(tasks, dict):
        tasks = list(tasks.values())
    if not isinstance(tasks, list):
        return 0
    return sum(
        1
        for t in tasks
        if isinstance(t, dict) and t.get("status") == "running" and t.get("type") == "subagent"
    )


def shell_pwd():
    pwd = os.environ.get("PWD", "")
    try:
        if pwd and os.path.samefile(pwd, "."):
            return pwd
    except OSError:
        pass
    return os.getcwd()


def owner_pid():
    try:
        table = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,comm="], capture_output=True, text=True, check=False
        ).stdout
    except OSError:
        return "0"
    parent, comm = {}, {}
    for line in table.splitlines():
        fields = line.split()
        if fields:
            parent[fields[0]] = fields[1] if len(fields) > 1 else ""
            comm[fields[0]] = fields[2] if len(fields) > 2 else ""
    pid = str(os.getpid())
    for _ in range(63):
        if not pid.isdigit() or int(pid) <= 1:
            break
        if os.path.basename(comm.get(pid, "")) in ("claude", "codex"):
            return pid
        if pid not in parent:
            break
        pid = parent[pid]
    return "0"


def field(path, n):
    try:
        with open(path, errors="replace") as fh:
            line = fh.readline().rstrip("\n")
    except OSError:
        return ""
    parts = line.split("\t")
    if len(parts) == 1:
        return line
    return parts[n - 1] if len(parts) >= n else ""


def sessions(state_dir):
    try:
        names = os.listdir(state_dir)
    except OSError:
        return []
    paths = [os.path.join(state_dir, n) for n in sorted(names) if not n.startswith(".")]
    return [p for p in paths if os.path.exists(p)]


def remove(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def alive(pid):
    try:
        os.kill(int(pid), 0)
    except (OSError, OverflowError):
        return False
    return True


def first_line(argv):
    try:
        out = subprocess.run(
            argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False
        ).stdout
    except OSError:
        return ""
    return out.split("\n", 1)[0]


def known_bundle(app):
    home = os.environ.get("HOME", "")
    steer_builds = f"{home}/Developer/steer/"
    return app == "/Applications/Steer.app" or (
        app.startswith(steer_builds) and app.endswith(".app") and len(app) >= len(steer_builds) + 4
    )


def send(steer_pid, route):
    try:
        exe = subprocess.run(
            ["ps", "-o", "comm=", "-p", steer_pid],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.rstrip("\n")
    except OSError:
        return
    cut = exe.rfind("/Contents/MacOS/")
    app = exe[:cut] if cut >= 0 else exe
    if not known_bundle(app):
        return
    try:
        subprocess.run(
            ["open", "-g", "-a", app, f"steer://{route}"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass


def update_controller(state_dir, event):
    now = int(time.time())

    def age(path):
        stamp = field(path, 4)
        return now - int(stamp) if re.fullmatch(r"[0-9]+", stamp) else 999999

    for path in sessions(state_dir):
        pid = field(path, 3)
        if pid in ("", "0") or not re.fullmatch(r"[0-9]+", pid):
            if age(path) > 43200:
                remove(path)
        elif not alive(pid):
            remove(path)

    waiting = approvals = 0
    for path in sessions(state_dir):
        state, waited = field(path, 1), age(path)
        if state == "approval":
            waiting += waited < 1800
            approvals += waited < 300
        elif state in ("done", "idle"):
            waiting += waited < 1800
    waiting = min(waiting, 5)

    steer_pid = first_line(["pgrep", "-x", "Steer"])
    if not steer_pid:
        return
    send(steer_pid, f"player-lights/{waiting}")
    send(steer_pid, "mute-light/pulse" if approvals > 0 else "mute-light/off")
    if event in HAPTICS:
        send(steer_pid, HAPTICS[event])


def detach():
    if os.fork() > 0:
        return False
    null = os.open(os.devnull, os.O_RDWR)
    for fd in (0, 1, 2):
        os.dup2(null, fd)
    return True


def main():
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    state_dir = os.environ.get("STEER_STATE_DIR") or os.path.join(
        os.environ.get("HOME", ""), ".cache/claude-steer-sessions"
    )
    try:
        os.makedirs(state_dir, exist_ok=True)
    except OSError:
        pass
    if not os.access(state_dir, os.W_OK):
        return

    try:
        payload = json.loads(sys.stdin.read())
    except ValueError:
        return
    if not isinstance(payload, dict):
        return
    session_id = text(payload.get("session_id"))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", session_id):
        return
    cwd = text(payload.get("cwd")).translate(TSV_ESCAPES)

    if event == "done" and running_subagents(payload.get("background_tasks")) > 0:
        event = "working"

    claude_pid = owner_pid()
    state_file = os.path.join(state_dir, session_id)
    if event in ("working", "approval", "idle", "done"):
        try:
            with open(state_file, "w") as fh:
                fh.write(f"{event}\t{cwd or shell_pwd()}\t{claude_pid}\t{int(time.time())}\n")
        except OSError:
            return
    elif event == "end":
        remove(state_file)
    else:
        return

    if detach():
        try:
            update_controller(state_dir, event)
        finally:
            os._exit(0)


if __name__ == "__main__":
    main()
