"""Claude Code hook: refuse merges, destructive Git and skipped locks; ask before golden rules change.

Exit code 2 refuses the action and tells Claude why. It stops mistakes, not a determined agent.
block_dangerous_git.py comes from the git-guardrails-claude-code skill.
"""
import json
import re
import subprocess
import sys

from block_dangerous_git import check as destructive

GIT = r"\bgit(?:\.exe)?(?:\s+-[cC]\s+\S+|\s+--\S+)*\s+"
MERGE = GIT + r"merge\b(?!-)(?!\s+--(?:abort|quit|continue))"
TO_MAIN = GIT + r"(?:switch|checkout)\s+main\b"
HOOKS_PATH = "core.hookspath"


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd or None, capture_output=True,
                          text=True).stdout.strip()


def refuse_command(command, cwd):
    """Return why the command is refused, or None."""
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", command)  # ignore words inside messages
    if hit := destructive(command):
        return f"{hit} destroys work"
    if re.search(r"\bgh\b.*\bpr\b.*\bmerge\b", bare) or re.search(
            r"\bgh\b.*\bapi\b.*(/merge\b|mergePullRequest|enablePullRequestAutoMerge)", command, re.S):
        return "only Luc merges"
    if re.search(MERGE, bare) and (
            git(cwd, "branch", "--show-current") == "main" or re.search(TO_MAIN, bare)):
        return "only Luc merges into main"
    if re.search(GIT + r".*--no-verify\b", bare) or re.search(
            GIT + r"commit\b[^;&|]*\s-[a-zA-Z]*n", bare):
        return "skipping the hooks turns the locks off"
    if re.search(GIT + r"push\b[^;&|]*(\s--delete\b|\s-d\b|\s:\S)", bare):
        return "it deletes a branch online"
    if HOOKS_PATH in command.lower():
        if not re.fullmatch(r"\s*git config core\.hooksPath \.githooks\s*", command):
            return "it changes where the locks live"
    elif re.search(GIT + r"(commit|push)\b", bare) and not git(cwd, "config", "core.hooksPath"):
        return "the locks are off in this copy. Run: git config core.hooksPath .githooks"
    return None


def main():
    data = json.load(sys.stdin)
    tool, given = data.get("tool_name", ""), data.get("tool_input", {})
    command = given.get("command") or ""
    path = str(given.get("file_path") or given.get("notebook_path") or "").replace("\\", "/")
    reason = "only Luc merges" if tool.startswith("mcp__") else refuse_command(command, data.get("cwd"))
    if reason:
        print(f"REFUSED: {reason}. Do not work around this: tell Luc.", file=sys.stderr)
        return 2
    if "/docs/golden/" in f"/{path}".lower() or "luc.goldenok" in command.lower():
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            "permissionDecisionReason": "This changes the golden rules. Only Luc can approve it."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
