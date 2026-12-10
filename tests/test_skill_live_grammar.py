"""The `live-grammar` skill (live-skills R75 to R92, R124, R97 to R99, R102).

R1 to R15, R119 and R121 are checked by tests/test_shared_rules.py, R76 (R17 to R20 of the
delivery rules) by its delivery checks, and R77 (R16 to R32) by its loop checks, because
`live-grammar` is in NEW_SKILLS, LIVE_SKILLS, LOOP_SKILLS and DELIVERY_SKILLS. This file checks
the rules that only this skill has. Each rule is a sentence in the text of the skill. The checker
is tested with a good sample and with a sample that lacks one rule, so a test cannot pass for the
wrong reason.
"""

from __future__ import annotations

import re

import pytest
from conftest import (
    DELIVERY_SKILLS,
    LIVE_SKILLS,
    LOOP_SKILLS,
    NEGATION,
    NEW_SKILLS,
    SKILLS_DIR,
    has_sentence,
    sentences,
)

SKILL = SKILLS_DIR / "live-grammar" / "SKILL.md"

# Each rule is a list of sentence checks. A check holds regex patterns that one sentence must match.
RULES: dict[str, list[tuple[str, ...]]] = {
    "R78": [(r"only", r"`Me`", r"lines?")],
    "R79": [(r"only", r"\bEnglish\b")],
    "R80": [(r"(no|not|never)[^.\n]*correction", r"(fewer|less) than (four|4) words")],
    "R81": [(r"(maximum|at most|no more than)( of)? one correction", r"each line")],
    "R82": [(r"each correction", r"quote", r"line", r"`start`")],
    "R83": [(r"each correction", r"corrected sentence")],
    "R84": [
        (r"each correction", r"reason", r"(maximum|at most|no more than)( of)? (12|twelve) words")
    ],
    "R85": [(r"each correction", r"transcript", r"\bshows?\b")],
    "R86": [(r"(not|never)[^.\n]*state", r"certain")],
    "R87": [(r"live engine", r"\badd", r"\bdrop", r"\bcorrect", r"words")],
    "R88": [(r"line", r"no correction", r"(not|never)[^.\n]*prove", r"correct speech")],
    "R89": [
        (r"during the meeting", r"(not|never|no)[^.\n]*correction", r"(types|following|five)"),
        (r"\barticle",),
        (r"plural|past[- ]tense", r"suffix"),
        (r"sound the same|homophone",),
        (r"(start|first)[^.\n]*(end|last)[^.\n]*line|word at the start",),
        (r"punctuation", r"end of a line"),
    ],
    "R90": [(r"skip", r"line", r"recognition error")],
    "R91": [(r"(not|never)[^.\n]*give", r"\blevel\b", r"English")],
    "R124": [(r"(not|never)[^.\n]*check", r"lines", r"again", r"after the meeting")],
}


def adapt_section(text: str) -> str:
    match = re.search(r"^## Adapt this skill\s*$(.*?)(?=^## |\Z)", text, re.DOTALL | re.MULTILINE)
    return match.group(1) if match else ""


def live_grammar_violations(text: str) -> list[str]:
    """Return the rule ids that the text of `live-grammar` breaks."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)
    found: list[str] = []
    for rule, checks in RULES.items():
        for patterns in checks:
            if not has_sentence(body, *patterns):
                found.append(f"{rule}: missing sentence {patterns}")
    for sentence in sentences(body):
        if re.search(r"\byou said\b", sentence, re.IGNORECASE) and not NEGATION.search(sentence):
            found.append(f"R85: says 'you said': {sentence.strip()!r}")
        if re.search(
            r"\b(you|the user) (made|make|have) (an? )?(error|mistake)s?\b", sentence, re.I
        ) and not NEGATION.search(sentence):
            found.append(f"R86: states an error with certainty: {sentence.strip()!r}")
        if re.search(r"\b(re-?check|check[^.\n]*again)\b", sentence, re.IGNORECASE) and (
            re.search(r"after the meeting", sentence, re.IGNORECASE)
            and not NEGATION.search(sentence)
        ):
            found.append(f"R124: checks the lines again after the meeting: {sentence.strip()!r}")
    if not has_sentence(adapt_section(body), r"first language", r"\badd|\bwrite|\bchange"):
        found.append("R92: the Adapt section does not tell where to add the first language")
    return found


# Each pair is (rule id, line). A bad sample is the good text without the lines of one rule.
GOOD_LINES: list[tuple[str, str]] = [
    ("R78", "Look only at the `Me` lines. Never look at a `Peers` line."),
    ("R79", "Look only at lines in English."),
    ("R80", "Give no correction for a line of fewer than four words."),
    ("R81", "Give a maximum of one correction for each line."),
    ("R82", "Each correction quotes the line with its `start` time."),
    ("R83", "Each correction gives the corrected sentence."),
    ("R84", "Each correction gives a reason of a maximum of 12 words."),
    ("R85", 'Each correction says what the transcript shows. Do not say "you said".'),
    ("R86", "Do not state with certainty that the user made an error."),
    (
        "R87",
        "At the start, tell the user that the live engine can add, drop or correct words.",
    ),
    (
        "R88",
        "At the start, tell the user that a line with no correction does not prove correct speech.",
    ),
    (
        "R89",
        "During the meeting, give no correction of these types:\n"
        "- An article that is not there, or an extra article.\n"
        "- A plural or past-tense suffix that is not there.\n"
        "- Two words that sound the same.\n"
        "- A word at the start or the end of a line.\n"
        "- The punctuation at the end of a line.",
    ),
    ("R90", "Skip a line that shows a recognition error, for example a word that does not fit."),
    ("R91", "Do not give a level for the English of the user."),
    ("R124", "Do not check the lines again after the meeting."),
    (
        "R92",
        "## Adapt this skill\n\nAdd your first language in the section about the lines.",
    ),
]


def good_text(lines: list[tuple[str, str]] = GOOD_LINES) -> str:
    return "# Live grammar\n\n" + "\n".join(line for _, line in lines) + "\n"


def test_checker_accepts_good_text() -> None:
    assert live_grammar_violations(good_text()) == []


@pytest.mark.parametrize("rule", sorted([*RULES, "R92"]))
def test_checker_flags_a_missing_rule(rule: str) -> None:
    text = good_text([pair for pair in GOOD_LINES if pair[0] != rule])
    assert any(v.startswith(rule + ":") for v in live_grammar_violations(text))


@pytest.mark.parametrize(
    ("good", "bad", "rule"),
    [
        ('Do not say "you said".', 'Start each correction with "you said".', "R85"),
        (
            "Do not state with certainty that the user made an error.",
            "State with certainty that the user made an error. You made an error.",
            "R86",
        ),
        (
            "Do not give a level for the English of the user.",
            "Give a level for the English of the user.",
            "R91",
        ),
        (
            "Do not check the lines again after the meeting.",
            "Check the lines again after the meeting.",
            "R124",
        ),
        (
            "Give no correction for a line of fewer than four words.",
            "Give a correction for a line of fewer than four words.",
            "R80",
        ),
    ],
)
def test_checker_flags_a_rule_that_lost_its_negation(good: str, bad: str, rule: str) -> None:
    assert good in good_text()
    text = good_text().replace(good, bad)
    assert any(v.startswith(rule + ":") for v in live_grammar_violations(text))


@pytest.mark.parametrize(
    "line",
    [
        "- An article that is not there, or an extra article.",
        "- A plural or past-tense suffix that is not there.",
        "- Two words that sound the same.",
        "- A word at the start or the end of a line.",
        "- The punctuation at the end of a line.",
    ],
)
def test_checker_flags_a_missing_error_type_of_r89(line: str) -> None:
    assert line in good_text()
    text = good_text().replace(line + "\n", "")
    assert any(v.startswith("R89:") for v in live_grammar_violations(text))


@pytest.fixture
def text() -> str:
    assert SKILL.is_file(), "skills/live-grammar/SKILL.md does not exist"
    return SKILL.read_text(encoding="utf-8").replace("\r\n", "\n")


# R75
def test_live_grammar_exists_and_is_named_live_grammar(text: str) -> None:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "no frontmatter"
    assert re.search(r"^name:\s*live-grammar\s*$", match.group(1), re.MULTILINE)


# R97, R98, R99
def test_live_grammar_is_in_each_skill_list() -> None:
    assert "live-grammar" in NEW_SKILLS
    assert "live-grammar" in LIVE_SKILLS
    assert "live-grammar" in LOOP_SKILLS
    assert "live-grammar" in DELIVERY_SKILLS


# R76, R77: the delivery checks and the loop checks of tests/test_shared_rules.py run on
# `live-grammar`. Here the skill must exist, be in both lists and name the loop.
def test_live_grammar_follows_the_meeting_in_a_loop(text: str) -> None:
    assert "live-grammar" in LOOP_SKILLS
    assert "live-grammar" in DELIVERY_SKILLS
    assert re.search(r"\bloop\b", text, re.IGNORECASE), "the text does not describe a loop"


@pytest.mark.parametrize("rule", sorted(RULES))
def test_live_grammar_text_follows_rule(text: str, rule: str) -> None:
    violations = [v for v in live_grammar_violations(text) if v.startswith(rule + ":")]
    assert violations == []


# R92
def test_adapt_section_tells_where_to_add_the_first_language(text: str) -> None:
    violations = [v for v in live_grammar_violations(text) if v.startswith("R92:")]
    assert violations == []


# R85, R86, R124: the text has no sentence that breaks these rules in a positive form.
def test_live_grammar_has_no_forbidden_phrase(text: str) -> None:
    forbidden = [
        v for v in live_grammar_violations(text) if v.split(":")[0] in {"R85", "R86", "R124"}
    ]
    assert forbidden == []
