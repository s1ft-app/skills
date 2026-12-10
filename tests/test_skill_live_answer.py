"""The `live-answer` skill (live-skills R60 to R74, R97, R99, R102).

R1 to R15, R119 and R121 are checked by tests/test_shared_rules.py, and R61 (R16 to R32) by its
loop checks, because `live-answer` is in NEW_SKILLS, LIVE_SKILLS and LOOP_SKILLS. This file
checks the rules that only this skill has. Each rule is a sentence in the text of the skill. The
checker is tested with a good sample and with a sample that lacks one rule, so a test cannot
pass for the wrong reason.
"""

from __future__ import annotations

import re

import pytest
from conftest import LIVE_SKILLS, LOOP_SKILLS, NEW_SKILLS, SKILLS_DIR, has_sentence

SKILL = SKILLS_DIR / "live-answer" / "SKILL.md"

# Each rule is a list of sentence checks. A check holds regex patterns that one sentence must match.
RULES: dict[str, list[tuple[str, ...]]] = {
    "R62": [(r"\bdraft\b", r"only", r"question", r"`Peers`")],
    "R63": [(r"`Peers`", r'ends with "\?"|ends with a question mark', r"question form")],
    "R64": [(r"lines before", r"context", r"question")],
    "R65": [(r"before each draft", r"quote", r"question", r"`start`")],
    "R66": [(r"draft", r"(maximum|at most|no more than)( of)? (three|3) sentences")],
    "R67": [(r"facts", r"only", r"work folder", r"earlier s1ft meetings")],
    "R68": [(r"earlier meetings", r"`s1ft meetings search`")],
    "R69": [(r"each fact", r"source", r"file path", r"meeting date", r"`start`")],
    "R70": [(r"(not|never)[^.\n]*\bfact", r"without a source")],
    "R71": [(r"no source", r"draft", r"\bsay")],
    "R72": [(r"each draft", r"reply of the agent", r"only")],
    "R73": [(r"(not|never)[^.\n]*\bsend", r"\bpost", r"\bspeak")],
}


def adapt_section(text: str) -> str:
    match = re.search(r"^## Adapt this skill\s*$(.*?)(?=^## |\Z)", text, re.DOTALL | re.MULTILINE)
    return match.group(1) if match else ""


def live_answer_violations(text: str) -> list[str]:
    """Return the rule ids that the text of `live-answer` breaks."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)
    found: list[str] = []
    for rule, checks in RULES.items():
        for patterns in checks:
            if not has_sentence(body, *patterns):
                found.append(f"{rule}: missing sentence {patterns}")
    if not has_sentence(adapt_section(body), r"\bname\b", r"folders?", r"files?"):
        found.append("R74: the Adapt section does not tell how to name the folders and files")
    return found


# Each pair is (rule id, line). A bad sample is the good text without the lines of one rule.
GOOD_LINES: list[tuple[str, str]] = [
    ("R62", "Make a draft only for a question in a `Peers` line."),
    (
        "R63",
        'Take a `Peers` line as a question when it ends with "?" or has a question form.',
    ),
    ("R64", "Use the lines before a question as the context of that question."),
    ("R65", "Before each draft, quote the question with its `start` time."),
    ("R66", "A draft has a maximum of three sentences."),
    (
        "R67",
        "Get facts only from the work folder of the agent and from earlier s1ft meetings.",
    ),
    ("R68", "Find earlier meetings with `s1ft meetings search`."),
    (
        "R69",
        "Each fact gives its source: a file path, or a meeting date and a `start` time.",
    ),
    ("R70", "Do not give a fact without a source."),
    ("R71", "When you find no source, say in the draft that you found no source."),
    ("R72", "Give each draft in the reply of the agent only."),
    ("R73", "Do not send, post or speak a draft."),
    (
        "R74",
        "## Adapt this skill\n\nName the folders and the files that this skill reads.",
    ),
]


def good_text(lines: list[tuple[str, str]] = GOOD_LINES) -> str:
    return "# Live answer\n\n" + "\n".join(line for _, line in lines) + "\n"


def test_checker_accepts_good_text() -> None:
    assert live_answer_violations(good_text()) == []


@pytest.mark.parametrize("rule", sorted([*RULES, "R74"]))
def test_checker_flags_a_missing_rule(rule: str) -> None:
    text = good_text([pair for pair in GOOD_LINES if pair[0] != rule])
    assert any(v.startswith(rule + ":") for v in live_answer_violations(text))


def test_checker_flags_a_fact_rule_that_lost_its_negation() -> None:
    text = good_text().replace(
        "Do not give a fact without a source.", "Give a fact without a source."
    )
    assert any(v.startswith("R70:") for v in live_answer_violations(text))


@pytest.fixture
def text() -> str:
    assert SKILL.is_file(), "skills/live-answer/SKILL.md does not exist"
    return SKILL.read_text(encoding="utf-8").replace("\r\n", "\n")


# R60
def test_live_answer_exists_and_is_named_live_answer(text: str) -> None:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "no frontmatter"
    assert re.search(r"^name:\s*live-answer\s*$", match.group(1), re.MULTILINE)


# R97, R99
def test_live_answer_is_a_new_skill_a_live_skill_and_a_loop_skill() -> None:
    assert "live-answer" in NEW_SKILLS
    assert "live-answer" in LIVE_SKILLS
    assert "live-answer" in LOOP_SKILLS


# R61: the loop checks of R16 to R32 run on `live-answer` in tests/test_shared_rules.py. Here
# the skill must exist and must be in LOOP_SKILLS, and it must name the loop.
def test_live_answer_follows_the_meeting_in_a_loop(text: str) -> None:
    assert "live-answer" in LOOP_SKILLS
    assert re.search(r"\bloop\b", text, re.IGNORECASE), "the text does not describe a loop"


@pytest.mark.parametrize("rule", sorted(RULES))
def test_live_answer_text_follows_rule(text: str, rule: str) -> None:
    violations = [v for v in live_answer_violations(text) if v.startswith(rule + ":")]
    assert violations == []


# R74
def test_adapt_section_tells_how_to_name_folders_and_files(text: str) -> None:
    violations = [v for v in live_answer_violations(text) if v.startswith("R74:")]
    assert violations == []
