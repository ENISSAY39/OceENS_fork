"""UserPromptSubmit hook: remind the main session to delegate work to parallel sub-agents.

The text is added to the model's context with each message the user sends. It keeps the
main session's context small: the agents do the work, the main session coordinates,
checks and reports once.
"""

import json
import sys

REMINDER = """\
Standing instruction from the user for this repo: delegate work to sub-agents.
- Launch them directly, without asking permission to create them. This covers creating
  agents only: anything that would need the user's approval still does.
- Split the request into tasks. Independent tasks: one background agent each, all launched
  in the same message, each with isolation: "worktree".
- When a task needs another's result, or two would edit the same files, work in waves:
  launch the next wave once the one it depends on has finished and been checked.
- Do it yourself when an agent would bring nothing: a question, a quick read, a one-line
  change, or an edit to the main checkout itself (such as .claude/).
- Keep the main session light: ask agents for short reports, do not redo their work.
- When every agent of every wave has finished, give ONE summary covering ALL of them: what
  each did, its result (PR, checks), and what is left or failed.
"""


def main() -> None:
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": REMINDER,
            }
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
