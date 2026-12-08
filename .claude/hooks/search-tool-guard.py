#!/usr/bin/env python3
import re
import shlex
import sys

from hook_lib import drop_heredocs, emit, first_text, read_payload

DENY = (
    "rg: -r is --replace, not --recursive. It swallows the next token and exits 0 with "
    "rewritten text that reads like a real finding. rg already recurses by default, so drop "
    "the r: use 'rg -n' (or 'rg -l', 'rg -i'). If you genuinely want --replace, pass it "
    "unbundled: rg -r 'text' pattern."
)
WARN = (
    "Note: sed/perl/ruby -i rewrite in place and exit 0 even when the pattern matched nothing, "
    "so an edit that never applied looks identical to one that did. Prefer the Edit tool, which "
    "errors on no match. If you need the in-place form (bulk or multi-file), verify it landed -- "
    "re-read or diff the file -- rather than assuming."
)
OPERATORS = "();<>|&\n"
RG_CLUSTER = re.compile(r"-[a-zA-Z]*r[a-zA-Z]*")
RG_VALUE_FLAGS = "AaBCefgmMtT"
EDITOR = re.compile(r"(?:\S*/)?g?(sed|perl|ruby)")
INPLACE_CLUSTER = re.compile(r"-[a-zA-Z0-9.]*i[a-zA-Z0-9.]*")
INPLACE_LONG = re.compile(r"--in-?place(=|$)")
EDITOR_VALUE_FLAGS = {"sed": "ef", "perl": "eEIMmFxCSD", "ruby": "eIrCEFKSxT"}


def segments(command):
    lexer = shlex.shlex(drop_heredocs(command), posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    segment = []
    for token in lexer:
        is_operator = token and all(c in OPERATORS for c in token)
        if is_operator and any(sep in token for sep in (";", "|", "&&", "\n")):
            yield segment
            segment = []
        else:
            segment.append(token)
    yield segment


def replaces(tokens):
    if "rg" not in tokens[:-1]:
        return False
    cluster = next((t for t in tokens if RG_CLUSTER.fullmatch(t)), None)
    if cluster is None or cluster == "-r":
        return False
    return cluster[: cluster.index("r")][-1] not in RG_VALUE_FLAGS


def edits_in_place(tokens):
    editor = next((m.group(1) for m in map(EDITOR.fullmatch, tokens) if m), None)
    if editor is None:
        return False
    for token in tokens:
        if INPLACE_LONG.match(token):
            return True
        cluster = INPLACE_CLUSTER.match(token)
        if cluster is None:
            continue
        before = cluster.group(0)[: cluster.group(0).index("i")]
        if not any(c in EDITOR_VALUE_FLAGS[editor] for c in before):
            return True
    return False


def main():
    command = first_text(read_payload().get("tool_input"), "command")
    if not command:
        return
    try:
        parsed = list(segments(command))
    except ValueError:
        return
    warned = False
    for tokens in parsed:
        if not tokens:
            continue
        if replaces(tokens):
            emit(permissionDecision="deny", permissionDecisionReason=DENY)
            return
        warned = warned or edits_in_place(tokens)
    if warned:
        emit(additionalContext=WARN)
        print(WARN, file=sys.stderr)


if __name__ == "__main__":
    main()
