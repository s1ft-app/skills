"""The `catch-me-up` skill (live-skills R16, R17, R48 to R59, R123).

R1 to R15, R119 and R121 are checked by tests/test_shared_rules.py, because `catch-me-up` is in
NEW_SKILLS and LIVE_SKILLS. This file checks the rules that only this skill has. Each rule is a
sentence in the text of the skill. The checker is tested with a good sample and with a sample
that lacks one rule, so a test cannot pass for the wrong reason.
"""

from __future__ import annotations

import re

import pytest
from conftest import LIVE_SKILLS, LOOP_SKILLS, NEW_SKILLS, SKILLS_DIR, has_sentence, shell_commands

SKILL = SKILLS_DIR / "catch-me-up" / "SKILL.md"

# Each rule is a list of sentence checks. A check holds regex patterns that one sentence must match.
RULES: dict[str, list[tuple[str, ...]]] = {
    "R16": [(r"newest folder", r"`transcript\.live\.jsonl`", r"no `meeting\.json`")],
    "R17": [(r"`mic\.wav`", r"`system\.wav`", r"changed in the last 60 seconds")],
    "R49": [
        (r"\bone time\b", r"live file"),
        (r"(not|never)[^.\n]*\bloop", r"."),
    ],
    "R50": [(r"number of minutes", r"\buser\b")],
    "R51": [(r"\b5 minutes\b", r"no number|not give a number|without a number")],
    "R52": [
        (r"recording time now", r"time since the app (made|created)[^.\n]*live file"),
    ],
    "R123": [(r"largest `end`", r"cannot|can't|unable|not get")],
    "R53": [(r"each line", r"`end`", r"window")],
    "R54": [(r"(maximum|at most|no more than)( of)? (five|5) points",)],
    "R55": [(r"questions", r"requests", r"`Peers`", r"window")],
    "R56": [(r"decisions", r"action items", r"window")],
    "R57": [(r"\bowner\b", r"only (when|if)", r"text of (a|the) line")],
    "R58": [
        (r"window has no line", r"\bsay\b"),
        (r"`end`", r"last line"),
    ],
    "R59": [(r"window starts before the recording", r"whole live file", r"\bsay\b")],
}


def catch_me_up_violations(text: str) -> list[str]:
    """Return the rule ids that the text of `catch-me-up` breaks."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)
    found: list[str] = []
    for rule, checks in RULES.items():
        for patterns in checks:
            if not has_sentence(body, *patterns):
                found.append(f"{rule}: missing sentence {patterns}")
    if re.search(r"^\s*(repeat|loop)\b", body, re.IGNORECASE | re.MULTILINE):
        found.append("R49: tells the agent to loop")
    for command in shell_commands(body):
        if command.split()[0] == "sleep" and re.search(
            r"\bsleep\s+(\d{3,}|[7-9]\d|6[1-9])", command
        ):
            found.append(f"R49: waits more than 60 seconds: {command!r}")
    return found


# Each pair is (rule id, line). A bad sample is the good text without the lines of one rule.
GOOD_LINES: list[tuple[str, str]] = [
    (
        "R16",
        "The current meeting is the newest folder that has `transcript.live.jsonl` "
        "and no `meeting.json`.",
    ),
    (
        "R17",
        "It must have a `mic.wav` or a `system.wav` that changed in the last 60 seconds.",
    ),
    ("R49", "Read the live file one time. Do not loop."),
    ("R50", "Accept a number of minutes from the user."),
    ("R51", "When the user gives no number, use a window of 5 minutes."),
    (
        "R52",
        "Use the time since the app made the live file as the recording time now.",
    ),
    ("R123", "When you cannot get that time, use the largest `end` in the live file."),
    ("R53", "Use each line that has its `end` in the window."),
    ("R54", "The recap has a maximum of five points."),
    ("R55", "List the questions and the requests in `Peers` lines of the window."),
    ("R56", "List the decisions and the action items of the window."),
    ("R57", "Give an owner only when the text of a line names the owner."),
    ("R58", "When the window has no line, say so and give the `end` of the last line."),
    (
        "R59",
        "When the window starts before the recording, use the whole live file and say so.",
    ),
]


def good_text(lines: list[tuple[str, str]] = GOOD_LINES) -> str:
    return "# Catch me up\n\n" + "\n".join(line for _, line in lines) + "\n"


def test_checker_accepts_good_text() -> None:
    assert catch_me_up_violations(good_text()) == []


@pytest.mark.parametrize("rule", sorted(RULES))
def test_checker_flags_a_missing_rule(rule: str) -> None:
    text = good_text([pair for pair in GOOD_LINES if pair[0] != rule])
    assert any(v.startswith(rule + ":") for v in catch_me_up_violations(text))


def test_checker_flags_each_half_of_r58() -> None:
    full = "When the window has no line, say so and give the `end` of the last line."
    for kept in ("When the window has no line, say so.", "Give the `end` of the line."):
        text = good_text().replace(full, kept)
        assert any(v.startswith("R58:") for v in catch_me_up_violations(text)), kept


def test_checker_flags_a_long_sleep() -> None:
    text = good_text() + "```bash\nsleep 90\n```\n"
    assert any(v.startswith("R49:") for v in catch_me_up_violations(text))


@pytest.fixture
def text() -> str:
    assert SKILL.is_file(), "skills/catch-me-up/SKILL.md does not exist"
    return SKILL.read_text(encoding="utf-8").replace("\r\n", "\n")


# R48
def test_catch_me_up_exists_and_is_named_catch_me_up(text: str) -> None:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "no frontmatter"
    assert re.search(r"^name:\s*catch-me-up\s*$", match.group(1), re.MULTILINE)


# R97
def test_catch_me_up_is_a_new_skill_and_a_live_skill() -> None:
    assert "catch-me-up" in NEW_SKILLS
    assert "catch-me-up" in LIVE_SKILLS


# R49: `catch-me-up` reads one time. It is not a loop skill.
def test_catch_me_up_is_not_a_loop_skill() -> None:
    assert "catch-me-up" not in LOOP_SKILLS


@pytest.mark.parametrize("rule", sorted(RULES))
def test_catch_me_up_text_follows_rule(text: str, rule: str) -> None:
    violations = [v for v in catch_me_up_violations(text) if v.startswith(rule + ":")]
    assert violations == []
