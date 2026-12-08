#!/usr/bin/env python3
import os
import re

from hook_lib import emit, first_text, is_git_commit, read_payload

SEND = re.compile(r"curl|wget|https?://|requests\.|urllib|httpx|fetch\(|Net::HTTP|gh api", re.IGNORECASE)
SEGMENT_BREAK = re.compile(r"&&|\|\||[;|\n]")


def main():
    payload = read_payload()
    command = first_text(payload.get("tool_input"), "command", "url")
    if not command:
        return
    domain = os.environ.get("EMAIL_GUARD_DOMAIN") or "seanfloyd.dev"
    bot = f"bots@{domain}"
    personal = re.compile(r"[A-Za-z0-9._%+-]+@" + re.escape(domain), re.IGNORECASE)

    def personal_in(text):
        return any(found.lower() != bot.lower() for found in personal.findall(text))

    if not personal_in(command):
        return
    if first_text(payload, "tool_name") != "WebFetch":
        segments = (s.strip(" \t\n") for s in SEGMENT_BREAK.split(command))
        if not any(personal_in(s) and not is_git_commit(s) for s in segments):
            return
        if not SEND.search(command):
            return
    emit(
        permissionDecision="ask",
        permissionDecisionReason=(
            "This sends Sean's personal address to a network service. For a User-Agent or "
            f"mailto contact, use {bot} instead. Only send the personal address if Sean asked "
            "for it in this session."
        ),
    )


if __name__ == "__main__":
    main()
