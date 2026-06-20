"""
DEPRECATED — Agent 3 (Action Planner) has been absorbed into Agent 2's final() pass.

The recruiter action (action_type, priority, follow_up_weeks, recruiter_message,
coordinator_notes, next_steps) is now produced by judge_agent.final().
This file is retained only to avoid breaking any external imports.
"""


def run(*args, **kwargs):
    raise DeprecationWarning(
        "action_agent.run() is deprecated. "
        "Use judge_agent.final() — the 2-agent pipeline handles action planning in Agent 2."
    )
