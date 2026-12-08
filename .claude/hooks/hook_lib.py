import json
import re
import sys

HEREDOC = re.compile(r"""(?<!<)<<(?!<)-?[ \t]*[A-Za-z_"'][A-Za-z0-9_]*""")
GIT_COMMIT = re.compile(
    r"(^|[;&|]\s*)\s*[({]*\s*"
    r"([A-Za-z_][A-Za-z0-9_]*=\S*\s+)*"
    r"((sudo|command|nohup|time)\s+)*"
    r"(\S*/)?git"
    r"(\s+(-[cC]\s+\S+|--(git-dir|work-tree|namespace|exec-path)[= ]\S+|-\S+))*"
    r"\s+commit(\s|$)",
    re.MULTILINE,
)


def read_payload():
    try:
        data = json.loads(sys.stdin.read())
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def text(value):
    if value is None or value is False:
        return ""
    return value if isinstance(value, str) else json.dumps(value)


def first_text(node, *keys):
    if not isinstance(node, dict):
        return ""
    for key in keys:
        found = text(node.get(key))
        if found:
            return found
    return ""


def emit(**specific):
    payload = {"hookSpecificOutput": {"hookEventName": "PreToolUse", **specific}}
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def drop_heredocs(command):
    kept = []
    marker = None
    body = []
    for line in command.split("\n"):
        if marker is not None:
            if line.strip(" \t") == marker:
                marker = None
                body = []
            else:
                body.append(line)
            continue
        found = HEREDOC.search(line)
        if found:
            marker = re.sub(r"^<<-?[ \t]*", "", found.group(0)).replace('"', "").replace("'", "")
            line = line[: found.start()]
        kept.append(line)
    return "\n".join(kept + body)


def is_git_commit(segment):
    return GIT_COMMIT.search(segment) is not None
