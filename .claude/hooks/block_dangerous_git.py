"""Claude Code PreToolUse hook: block destructive git commands.

Plain `git push` stays allowed (projects ask agents to push).
Exit code 2 blocks the command and shows the message to Claude.
"""
import json
import re
import sys

DANGEROUS = [
    (r"\bgit\b.*\bpush\b.*(--force\b|--force-with-lease\b|\s-f\b|\s\+\S)", "force push"),
    (r"\bgit\b.*\breset\b.*--hard\b", "reset --hard"),
    (r"\bgit\b.*\bclean\b.*\s-[a-zA-Z]*f", "clean -f"),
    (r"\bgit\b.*\bbranch\b.*\s-D\b", "branch -D"),
    (r"\bgit\b.*\bcheckout\b\s+(--\s+)?\.(\s|$)", "checkout ."),
    (r"\bgit\b.*\brestore\b.*\s\.(\s|$)", "restore ."),
]


def check(command: str):
    for pattern, name in DANGEROUS:
        if re.search(pattern, command):
            return name
    return None


def main() -> int:
    data = json.load(sys.stdin)
    command = data.get("tool_input", {}).get("command", "") or ""
    hit = check(command)
    if hit:
        print(f"BLOCKED: '{command}' is a {hit}. The user has blocked destructive git "
              "commands. Ask the user to run it themselves if it is really needed.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
