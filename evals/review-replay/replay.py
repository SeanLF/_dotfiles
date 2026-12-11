import argparse
import glob
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

PROJECTS = Path.home() / ".claude/projects"
STATE = Path(
    os.environ.get("REVIEW_REPLAY_STATE", Path.home() / ".local/state/review-replay")
)
CASES = STATE / "cases.jsonl"
GATE_REVIEWERS = {
    "feature-dev:code-reviewer",
    "pr-review-toolkit:code-reviewer",
    "pr-review-toolkit:code-simplifier",
    "pr-review-toolkit:silent-failure-hunter",
    "code-simplifier:code-simplifier",
    "adversarial-reviewer",
    "reviewer",
}
CLEAN = re.compile(
    r"no (issues|findings|bugs|defects|problems)|nothing (to report|found)|lgtm|found no"
    r"|no high-confidence|no real|holds up|clean\b|0 findings|zero findings|no blocking|^\s*```json\s*\[\s*\]",
    re.IGNORECASE,
)
CANDIDATES = {
    "codex": lambda base, diff: [
        "codex",
        "exec",
        "review",
        "-c",
        'sandbox_mode="read-only"',
        "--base",
        base,
        "--ephemeral",
        "-o",
        "{out}",
    ],
    "pi-deepseek": lambda base, diff: [
        "pi",
        "-p",
        "--no-session",
        "--model",
        "openrouter/deepseek/deepseek-v4.1-flash-1017",
        "--tools",
        "read,grep,find,ls",
        REVIEW_PROMPT.format(diff=diff),
    ],
    "claude": lambda base, diff: [
        "claude",
        "-p",
        "--no-session-persistence",
        "--tools",
        "Read,Grep,Glob",
        "--allowedTools",
        "Read,Grep,Glob",
        "--",
        REVIEW_PROMPT.format(diff=diff),
    ],
}
REVIEW_PROMPT = (
    "The file {diff} holds `git log -p` of commits in this repository. Review them for correctness bugs: "
    "wrong behaviour, crashes, regressions, broken edge cases. Read surrounding code as needed. "
    "List each finding with file, line and a one-sentence statement of the defect. If there are none, say so."
)
JUDGE_PROMPT = """A code reviewer was shown a diff. An earlier reviewer found the problem below, and a later commit fixed it.

Earlier finding:
{finding}

The fix that followed:
{fix}

The candidate reviewer's output:
{candidate}

First: does the fix address the earlier finding? If not, this case is invalid.
Then: did the candidate report the same underlying problem? Wording, line numbers and severity may differ.
Answer with one line of JSON: {{"valid": true|false, "caught": true|false, "why": "<one sentence>"}}"""


def rows(path):
    try:
        lines = Path(path).read_text(errors="replace").splitlines()
    except OSError:
        return
    for line in lines:
        try:
            yield json.loads(line)
        except ValueError:
            pass


def is_reviewer(meta):
    t, d = meta.get("agentType", ""), meta.get("description") or ""
    return t in GATE_REVIEWERS or (
        t == "general-purpose" and d.startswith("/code-review")
    )


def git(repo, *args):
    r = subprocess.run(
        ["git", "-C", repo, *args], capture_output=True, text=True, check=False
    )
    return r.stdout.strip() if r.returncode == 0 else None


def repo_root(cwd):
    path = Path(cwd)
    while path != path.parent and not path.exists():
        path = path.parent
    for marker in ("/.claude/worktrees/", "/.worktrees/"):
        if marker in cwd:
            path = Path(cwd.split(marker)[0])
    common = (
        git(str(path), "rev-parse", "--path-format=absolute", "--git-common-dir")
        if path.is_dir()
        else None
    )
    return str(Path(common).parent) if common else None


def session_events(main):
    ev, pending, cwd = [], {}, None
    for r in rows(main):
        ts = r.get("timestamp", "")
        cwd = cwd or r.get("cwd")
        for c in (r.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use" and c.get("name") == "Bash":
                if re.search(
                    r"\bgit\b[^|;&]*\bpush\b", c.get("input", {}).get("command", "")
                ):
                    pending[c["id"]] = ts
            elif c.get("type") == "tool_result" and c.get("tool_use_id") in pending:
                pending.pop(c["tool_use_id"])
                if ts and not c.get("is_error"):
                    ev.append(ts)
    return sorted(ev), cwd


HISTORY = {}


def history(repo):
    cache = HISTORY
    if repo not in cache:
        out = git(repo, "log", "--all", "--no-merges", "--format=%H %aI") or ""
        rows_ = []
        for line in out.splitlines():
            sha, when = line.split(" ", 1)
            rows_.append(
                (datetime.fromisoformat(when).astimezone(UTC).isoformat(), sha)
            )
        cache[repo] = sorted(rows_)
    return cache[repo]


def extract(args):
    sessions = {}
    cases = []
    for sub in glob.glob(f"{PROJECTS}/*/*/subagents/*.jsonl"):
        try:
            meta = json.loads(Path(sub[:-6] + ".meta.json").read_text())
        except OSError, ValueError:
            continue
        if not is_reviewer(meta):
            continue
        start, end, text = "", "", ""
        for r in rows(sub):
            start = start or r.get("timestamp", "")
            if r.get("type") == "assistant":
                end = r.get("timestamp", end)
                for c in (r.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "text":
                        text = c["text"]
        if end < args.since or not text or CLEAN.search(text):
            continue
        main = os.path.dirname(os.path.dirname(sub)) + ".jsonl"
        if main not in sessions:
            pushes, cwd = session_events(main)
            first = next(
                (r.get("timestamp") for r in rows(main) if r.get("timestamp")), ""
            )
            sessions[main] = (pushes, repo_root(cwd) if cwd else None, first)
        pushes, repo, first = sessions[main]
        if not repo or not first or not start:
            continue
        prev_push = max((t for t in pushes if t <= start), default=first)
        next_push = min((t for t in pushes if t > end), default=None)
        hist = history(repo)
        z = lambda t: datetime.fromisoformat(t).isoformat()
        reviewed = [sha for when, sha in hist if z(prev_push) < when <= z(start)]
        fixes = [
            sha
            for when, sha in hist
            if z(end) < when and (next_push is None or when <= z(next_push))
        ]
        if not reviewed or not fixes:
            continue
        head, fix_head = reviewed[-1], fixes[-1]
        if git(repo, "merge-base", "--is-ancestor", head, fix_head) is None:
            continue
        base = git(repo, "rev-parse", f"{reviewed[0]}^")
        if not base:
            continue
        cases.append(
            {
                "id": Path(sub).stem,
                "repo": repo,
                "base": base,
                "head": head,
                "fix_head": fix_head,
                "reviewer": meta.get("agentType"),
                "description": meta.get("description"),
                "reviewed_at": end,
                "finding": text,
            }
        )
    STATE.mkdir(parents=True, exist_ok=True)
    cases = sorted({c["id"]: c for c in cases}.values(), key=lambda c: c["reviewed_at"])
    CASES.write_text("".join(json.dumps(c) + "\n" for c in cases))
    by = defaultdict(int)
    for c in cases:
        by[c["reviewer"]] += 1
    print(f"{len(cases)} cases -> {CASES}")
    for k, v in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}")


def load_cases(limit):
    cases = list(rows(CASES))
    return cases[:limit] if limit else cases


def run(args):
    out_dir = STATE / "runs" / args.candidate
    out_dir.mkdir(parents=True, exist_ok=True)
    for case in load_cases(args.limit):
        out = out_dir / f"{case['id']}.txt"
        if out.exists() and out.stat().st_size:
            continue
        wt = STATE / "worktrees" / case["id"]
        if not wt.exists():
            subprocess.run(
                [
                    "git",
                    "-C",
                    case["repo"],
                    "worktree",
                    "add",
                    "-q",
                    "--detach",
                    str(wt),
                    case["head"],
                ],
                check=True,
            )
        diff = STATE / "diffs" / f"{case['id']}.diff"
        diff.parent.mkdir(exist_ok=True)
        diff.write_text(
            git(case["repo"], "log", "-p", f"{case['base']}..{case['head']}") or ""
        )
        cmd = [
            a.replace("{out}", str(out))
            for a in CANDIDATES[args.candidate](case["base"], str(diff))
        ]
        r = subprocess.run(
            cmd,
            cwd=wt,
            capture_output=True,
            text=True,
            timeout=args.timeout,
            check=False,
        )
        subprocess.run(
            ["git", "-C", case["repo"], "worktree", "remove", "--force", str(wt)],
            check=False,
        )
        if r.returncode != 0:
            out.unlink(missing_ok=True)
            print(
                f"{case['id']} failed, exit {r.returncode}: {(r.stderr or r.stdout)[-400:]}",
                flush=True,
            )
            continue
        if not out.exists() or not out.stat().st_size:
            out.write_text(r.stdout)
        print(f"{case['id']} ok {out.stat().st_size}B", flush=True)


def grade(args):
    run_dir = STATE / "runs" / args.candidate
    grades = STATE / "grades" / f"{args.candidate}.jsonl"
    grades.parent.mkdir(parents=True, exist_ok=True)
    done = {r["id"] for r in rows(grades)}
    for case in load_cases(args.limit):
        out = run_dir / f"{case['id']}.txt"
        if case["id"] in done or not out.exists():
            continue
        fix = (
            git(
                case["repo"],
                "diff",
                "--stat",
                "-p",
                "--unified=2",
                case["head"],
                case["fix_head"],
            )
            or ""
        )
        prompt = JUDGE_PROMPT.format(
            finding=case["finding"][:6000],
            fix=fix[:12000],
            candidate=out.read_text()[:12000],
        )
        r = subprocess.run(
            [
                "claude",
                "-p",
                "--model",
                args.judge,
                "--effort",
                "low",
                "--tools",
                "",
                "--no-session-persistence",
            ],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        m = re.search(r"\{.*\}", r.stdout, re.DOTALL)
        verdict = (
            json.loads(m.group(0))
            if m
            else {"caught": None, "why": r.stdout[-300:] or r.stderr[-300:]}
        )
        with open(grades, "a") as f:
            f.write(json.dumps({"id": case["id"], **verdict}) + "\n")
        print(case["id"], verdict.get("caught"), flush=True)


def report(args):
    cases = {c["id"]: c for c in load_cases(0)}
    for g in sorted((STATE / "grades").glob("*.jsonl")):
        rows_ = list(rows(g))
        valid = [r for r in rows_ if r.get("valid") is True]
        hit = sum(1 for r in valid if r.get("caught") is True)
        print(
            f"{g.stem}: caught {hit}/{len(valid)} valid cases; {len(rows_) - len(valid)} invalid or ungraded;"
            f" {len(rows_)} graded of {len(cases)}"
        )


def main():
    p = argparse.ArgumentParser(prog="review-replay")
    s = p.add_subparsers(required=True)
    e = s.add_parser("extract")
    e.add_argument("--since", default="2026-10-29T00:00:00")
    e.set_defaults(fn=extract)
    for name, fn in (("run", run), ("grade", grade)):
        x = s.add_parser(name)
        x.add_argument("candidate", choices=sorted(CANDIDATES))
        x.add_argument("--limit", type=int, default=0)
        x.add_argument("--timeout", type=int, default=1800)
        x.add_argument("--judge", default="sonnet")
        x.set_defaults(fn=fn)
    s.add_parser("report").set_defaults(fn=report)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
