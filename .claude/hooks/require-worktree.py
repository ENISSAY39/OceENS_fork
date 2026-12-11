"""PreToolUse hook for the Agent tool: isolate sub-agents, and ask before launching one.

A sub-agent that can write must run in its own git worktree (isolation = "worktree"),
otherwise several parallel agents edit the same checkout and the same branch.
- not isolated: deny, with the message telling the model to retry with isolation;
- isolated: ask the user (permission prompt) before the agent starts;
- read-only agent types (and an unreadable payload): no prompt, no block.
"""

import json
import sys

READ_ONLY_TYPES = {"Explore", "Plan", "claude-code-guide", "web-fetch", "statusline-setup"}


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return  # unreadable payload: do not block the session

    tool_input = payload.get("tool_input") or {}
    subagent_type = tool_input.get("subagent_type") or "general-purpose"
    if subagent_type in READ_ONLY_TYPES:
        return
    if tool_input.get("isolation") == "worktree":
        # Isolated: still ask the user before the agent starts.
        summary = (
            f"Launch a sub-agent in its own worktree?\n"
            f"- task: {tool_input.get('description') or '(no description)'}\n"
            f"- type: {subagent_type}\n"
            f"- model: {tool_input.get('model') or 'default'}, "
            f"effort: {tool_input.get('effort') or 'default'}\n"
            f"- background: {bool(tool_input.get('run_in_background'))}"
        )
        json.dump(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": summary,
                }
            },
            sys.stdout,
        )
        return

    reason = (
        'This repo requires parallel sub-agents to run in their own git worktree. '
        'Call the Agent tool again with isolation: "worktree" (the agent then works on '
        "its own branch, e.g. feat/<ticket>-<topic>, never on the default branch). "
        "Read-only types (" + ", ".join(sorted(READ_ONLY_TYPES)) + ") are exempt."
    )
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
