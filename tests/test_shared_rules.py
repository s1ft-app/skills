"""Shared skill rules (skills-library R1 to R27) applied to each name in NEW_SKILLS.

A later skill feature adds its name to NEW_SKILLS (and DELIVERY_SKILLS) in conftest.py.
"""

from __future__ import annotations

import re
import tempfile
from pathlib import Path

import pytest
from conftest import (
    DELIVERY_SKILLS,
    LIVE_COMMANDS,
    LIVE_SKILLS,
    LOOP_SKILLS,
    NEGATION,
    NEW_SKILLS,
    REAL_SUPPORT_DIR,
    REPO,
    SKILLS_DIR,
    follows_tail,
    has_sentence,
    list_files,
    run_validator,
    shell_commands,
)

README = REPO / "README.md"
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


def skill_text(name: str) -> str:
    path = SKILLS_DIR / name / "SKILL.md"
    assert path.is_file(), f"skills/{name}/SKILL.md does not exist"
    return path.read_text(encoding="utf-8")


def frontmatter(text: str) -> str:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "no frontmatter"
    return match.group(1)


def paragraphs(text: str) -> list[str]:
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


# R1
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_skill_exists_and_name_equals_folder(name: str) -> None:
    fm = frontmatter(skill_text(name))
    assert re.search(rf"^name:\s*{re.escape(name)}\s*$", fm, re.MULTILINE)


# R2
def test_validator_passes_on_all_skills() -> None:
    for name in NEW_SKILLS:
        skill_text(name)
    result = run_validator(SKILLS_DIR)
    assert result.returncode == 0, result.stdout + result.stderr


# R4
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_gets_data_through_base_skill_and_cli(name: str) -> None:
    text = skill_text(name)
    assert "`s1ft` skill" in text
    assert "s1ft meetings" in text


# R5
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_reads_data_files_directly_when_cli_cannot_run(name: str) -> None:
    lowered = skill_text(name).lower()
    assert re.search(r"cannot run|can't run|cannot be run|unable to run", lowered)
    assert "directly" in lowered


# R6
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_has_adapt_section(name: str) -> None:
    assert re.search(r"^## Adapt this skill\s*$", skill_text(name), re.MULTILINE)


# R7: allowed-tools names no write tool and runs only the s1ft CLI in Bash.
# live-skills R120: a name in LIVE_SKILLS may also run ls, stat, sleep and tail, and nothing else.
def allowed_tools_violations(allowed: str, live: bool) -> list[str]:
    found: list[str] = []
    tokens = re.findall(r"[A-Za-z]+(?:\([^)]*\))?", allowed)
    if not tokens:
        found.append("no tool")
    permitted = {f"Bash({c}:*)" for c in (LIVE_COMMANDS if live else ("s1ft",))}
    for token in tokens:
        if token.split("(")[0] in WRITE_TOOLS:
            found.append(f"write tool: {token}")
        if token.startswith("Bash") and token not in permitted:
            found.append(f"Bash may run only {sorted(permitted)}: {token}")
    return found


@pytest.mark.parametrize("name", NEW_SKILLS)
def test_allowed_tools_has_no_write_tool(name: str) -> None:
    match = re.search(r"^allowed-tools:\s*(.+)$", frontmatter(skill_text(name)), re.MULTILINE)
    assert match, "no allowed-tools line"
    assert allowed_tools_violations(match.group(1), live=name in LIVE_SKILLS) == []


LIVE_ALLOWED = "Bash(s1ft:*) Read Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*)"


def test_r7_checker_accepts_s1ft_only_for_a_normal_skill() -> None:
    assert allowed_tools_violations("Bash(s1ft:*) Read", live=False) == []


@pytest.mark.parametrize("command", ["ls", "stat", "sleep", "tail"])
def test_r7_checker_rejects_live_commands_for_a_normal_skill(command: str) -> None:
    assert allowed_tools_violations(f"Bash(s1ft:*) Read Bash({command}:*)", live=False)


def test_r7_checker_permits_the_four_live_commands_for_a_live_skill() -> None:
    assert allowed_tools_violations(LIVE_ALLOWED, live=True) == []


@pytest.mark.parametrize(
    "allowed",
    [
        LIVE_ALLOWED + " Bash(cat:*)",
        LIVE_ALLOWED + " Bash(date:*)",
        LIVE_ALLOWED + " Bash(rm:*)",
        LIVE_ALLOWED + " Bash",
        LIVE_ALLOWED + " Write",
        "Bash(s1ft:*) Read Bash(ls:*) Bash(find:*)",
    ],
)
def test_r7_checker_still_rejects_other_commands_for_a_live_skill(allowed: str) -> None:
    assert allowed_tools_violations(allowed, live=True)


# R8: no instruction to read transcript.md. A line may name it only to forbid it.
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_does_not_read_transcript_md(name: str) -> None:
    for line in skill_text(name).splitlines():
        if "transcript.md" in line:
            assert NEGATION.search(line), f"line tells the agent about transcript.md: {line!r}"


# R9: a meeting is read only through meeting.json or the CLI.
# live-skills R2 to R4: a name in LIVE_SKILLS may list the meetings folder with `ls` and read the
# change time of mic.wav and system.wav with `stat`. In a folder without meeting.json it opens
# no file other than the live file.
def meeting_read_violations(text: str, live: bool) -> list[str]:
    found: list[str] = []
    if "`meeting.json`" not in text:
        found.append("does not name `meeting.json`")
    if "s1ft meetings show" not in text:
        found.append("does not name `s1ft meetings show`")
    if "history.json" in text:
        found.append("names history.json")
    banned = r"(find|cat)" if live else r"(ls|find|cat)"
    if re.search(rf"\b{banned}\s+\S*meetings?\b", text):
        found.append("shell listing of folders")
    if live:
        found += live_file_open_violations(text)
    return found


def live_file_open_violations(text: str) -> list[str]:
    """R2, R3: a live skill opens only the live file. It runs `stat` on the WAV files only."""
    found: list[str] = []
    for command in shell_commands(text):
        if command.split()[0] == "tail" and "live" not in command:
            found.append(f"R2: tail opens a file other than the live file: {command!r}")
    for line in text.splitlines():
        if re.search(r"\bRead\b[^.\n]*\.wav", line) and not NEGATION.search(line):
            found.append(f"R3: opens a WAV file: {line.strip()!r}")
    return found


@pytest.mark.parametrize("name", NEW_SKILLS)
def test_reads_meeting_only_through_meeting_json_or_cli(name: str) -> None:
    assert meeting_read_violations(skill_text(name), live=name in LIVE_SKILLS) == []


R9_BASE = "Use `meeting.json`. Run `s1ft meetings show <id>`.\n"
R9_LIST = R9_BASE + '```bash\nls -t "<meetings folder>"\n```\n'
R9_STAT = R9_BASE + '```bash\nstat -f %m "<folder>/mic.wav" "<folder>/system.wav"\n```\n'


def test_r9_checker_permits_a_list_of_the_meetings_folder_for_a_live_skill() -> None:
    text = R9_BASE + "Run `ls ~/Documents/meetings` to list the meetings folder.\n"
    assert meeting_read_violations(text, live=True) == []
    assert meeting_read_violations(R9_LIST, live=True) == []


def test_r9_checker_rejects_a_list_of_the_meetings_folder_for_a_normal_skill() -> None:
    text = R9_BASE + "Run `ls ~/Documents/meetings` to list the meetings folder.\n"
    assert meeting_read_violations(text, live=False)


def test_r9_checker_permits_stat_on_the_wav_files_for_a_live_skill() -> None:
    assert meeting_read_violations(R9_STAT, live=True) == []


@pytest.mark.parametrize(
    "extra",
    [
        '```bash\ntail -n 5 "<folder>/transcript.json"\n```\n',
        '```bash\ntail -n 5 "<folder>/mic.wav"\n```\n',
        "Read `<folder>/system.wav` with the Read tool.\n",
        "Run `cat ~/Documents/meetings/transcript.json`.\n",
        "Run `find ~/Documents/meetings -name meeting.json`.\n",
    ],
)
def test_r9_checker_still_rejects_a_file_other_than_the_live_file(extra: str) -> None:
    assert meeting_read_violations(R9_BASE + extra, live=True)


def test_r9_checker_permits_tail_on_the_live_file() -> None:
    text = R9_BASE + '```bash\ntail -n +3 "<meeting folder>/transcript.live.jsonl"\n```\n'
    assert meeting_read_violations(text, live=True) == []


# R10: an empty result follows the rule of the base skill.
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_empty_result_uses_base_skill_rule(name: str) -> None:
    hits = [
        p
        for p in paragraphs(skill_text(name))
        if re.search(r"\bempty\b|no meetings", p, re.IGNORECASE) and "`s1ft` skill" in p
    ]
    assert hits, "no paragraph sends an empty result to the rule of the `s1ft` skill"


# R11: no path in the folder of another skill.
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_names_no_path_in_another_skill_folder(name: str) -> None:
    text = skill_text(name)
    others = [p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and p.name != name]
    assert others
    for other in others:
        assert not re.search(rf"skills/{re.escape(other)}/", text), other
    assert "../" not in text


# R16
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_readme_table_lists_skill_with_one_sentence(name: str) -> None:
    rows = re.findall(
        rf"^\|\s*`{re.escape(name)}`\s*\|\s*(.+?)\s*\|\s*$",
        README.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert len(rows) == 1, f"README table needs exactly one row for `{name}`"
    sentence = rows[0]
    assert sentence.endswith("."), sentence
    assert not re.search(r"[.!?]\s+\S", sentence), f"more than one sentence: {sentence!r}"


# R22: a skill that reads a period reads one meeting at a time and keeps only its results.
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_period_is_read_one_meeting_at_a_time(name: str) -> None:
    text = skill_text(name)
    lowered = text.lower()
    if "--since" not in text and "period" not in lowered:
        return
    assert "one meeting at a time" in lowered
    assert re.search(r"keep only|keep just", lowered)


# R27: the session fixture in conftest.py guards the real Application Support folder.
def test_real_support_dir_is_not_under_the_repo_or_a_temp_dir() -> None:
    assert REAL_SUPPORT_DIR.parts[-3:] == ("Library", "Application Support", "s1ft")
    assert not REAL_SUPPORT_DIR.is_relative_to(Path(tempfile.gettempdir()))


def test_list_files_sees_a_write(tmp_path: Path) -> None:
    root = tmp_path / "support"
    assert list_files(root) == []
    (root / "skills" / "summary").mkdir(parents=True)
    before = list_files(root)
    (root / "skills" / "summary" / "SKILL.md").write_text("x", encoding="utf-8")
    assert list_files(root) != before
    assert list_files(root) == [str(Path("skills") / "summary" / "SKILL.md")]


# R17 to R20: text rules of a delivery skill. DELIVERY_SKILLS is empty in this feature.
def delivery_violations(text: str) -> list[str]:
    """Return the rule ids that the text of a delivery skill breaks."""
    found: list[str] = []
    lowered = text.lower()
    if not re.search(r"\b(do not|does not|never) judge\b", lowered):
        found.append("R17: must say that it describes the data and does not judge")
    for line in text.splitlines():
        negated = bool(NEGATION.search(line))
        if re.search(r"\b(score|grade|rating|label)\b", line, re.IGNORECASE) and not negated:
            found.append(f"R18: gives a score, grade or label: {line.strip()!r}")
        if re.search(r"\b(ideal|perfect|optimal|target of)\b", line, re.IGNORECASE) and not negated:
            found.append(f"R19: states an ideal number: {line.strip()!r}")
    if not re.search(r"(do not|never|not) (comment|judge|give).*(other|another) speaker", lowered):
        found.append("R20: must forbid comments on the delivery of another speaker")
    return found


GOOD_DELIVERY = (
    "Describe the numbers. Do not judge the user.\n"
    "Never give a score, a grade or a label about the person.\n"
    "Do not state an ideal number as a rule.\n"
    "Do not comment on the delivery of another speaker.\n"
)


def test_delivery_checker_accepts_good_text() -> None:
    assert delivery_violations(GOOD_DELIVERY) == []


@pytest.mark.parametrize(
    ("bad", "rule"),
    [
        ("Give the user a score from 1 to 10.\n", "R18"),
        ("The ideal pace is 150 words per minute.\n", "R19"),
        ("Describe the numbers.\n", "R17"),
        ("Describe the numbers. Do not judge the user.\n", "R20"),
    ],
)
def test_delivery_checker_flags_bad_text(bad: str, rule: str) -> None:
    assert any(v.startswith(rule) for v in delivery_violations(bad))


@pytest.mark.parametrize("name", DELIVERY_SKILLS)
def test_delivery_skill_follows_text_rules(name: str) -> None:
    assert delivery_violations(skill_text(name)) == []


# live-skills R1 to R15, R119, R121: text rules of a live skill. LIVE_SKILLS lists the names.
def live_violations(text: str) -> list[str]:
    """Return the rule ids that the text of a live skill breaks (live-skills R1 to R15)."""
    found: list[str] = []
    body = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)
    fm = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    front = fm.group(1) if fm else ""
    if not has_sentence(body, r"without `meeting\.json`", r"no file other than the live file"):
        found.append("R2: must open no file other than the live file without meeting.json")
    if not has_sentence(body, r"`mic\.wav`", r"`system\.wav`", r"change time", r"not open"):
        found.append("R3: must read only the change times of the WAV files and not open them")
    allowed = re.search(r"^allowed-tools:\s*(.+)$", front, re.MULTILINE)
    if not allowed:
        found.append("R5: no allowed-tools line")
    else:
        found += [f"R5: {v}" for v in allowed_tools_violations(allowed.group(1), live=True)]
    if not has_sentence(body, r"(not|never) create, change or delete a file"):
        found.append("R6: must say that it creates, changes and deletes no file")
    if not has_sentence(body, r"`s1ft config dir`"):
        found.append("R7: must get the meetings folder with `s1ft config dir`")
    if not has_sentence(body, r"`s1ft --version`", r"1\.4\.0", r"stop"):
        found.append("R8: must stop when `s1ft --version` is lower than 1.4.0")
    uses = re.search(r'^\s*s1ft-uses:\s*"?([^"\n]*)"?\s*$', front, re.MULTILINE)
    if not uses or "live" not in [u.strip() for u in uses.group(1).split(",")]:
        found.append("R9: metadata.s1ft-uses must hold `live`")
    if not has_sentence(body, r"no current meeting", r"\bstop"):
        found.append("R10: must say so and stop when no current meeting exists")
    if not has_sentence(body, r"Settings\s*[›>]\s*Live", r"turn on"):
        found.append("R11: must tell the user to turn on Settings › Live")
    if not has_sentence(body, r"(not|never) turn on the live transcript", r"setting"):
        found.append("R12: must not turn on the live transcript or change a setting")
    if not has_sentence(body, r"only lines that end with a newline"):
        found.append("R13: must use only lines that end with a newline")
    if not has_sentence(body, r"(not|never)[^.\n]*name of a person[^.\n]*`Peers`"):
        found.append("R14: must not give a name of a person to a `Peers` line")
    if not has_sentence(body, r"quote[^.\n]*line", r"`start` time"):
        found.append("R15: must give the `start` time of a quoted line")
    for command in shell_commands(body):
        word = command.split()[0]
        if word not in LIVE_COMMANDS:
            found.append(f"R119: shell command other than {LIVE_COMMANDS}: {command!r}")
        if word == "tail" and not re.search(r"\s-[nc]", command):
            found.append(f"R121: tail has no line number or byte count: {command!r}")
    found += [f"R121: {v}" for v in follows_tail(body)]
    return found


# Each pair is (rule id, line). A bad sample is the good text without the lines of one rule.
GOOD_LIVE_FRONT = (
    "---\n"
    "name: demo-live\n"
    "description: Use when the user asks about a meeting that goes on now.\n"
    "allowed-tools: Bash(s1ft:*) Read Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*)\n"
    "metadata:\n"
    '  s1ft-uses: "transcript,live"\n'
    "---\n\n"
)
GOOD_LIVE_LINES: list[tuple[str, str]] = [
    ("R2", "In a folder without `meeting.json`, open no file other than the live file."),
    ("R3", "Read only the change times of `mic.wav` and `system.wav`, and do not open them."),
    ("R6", "Do not create, change or delete a file."),
    ("R7", "Get the meetings folder with `s1ft config dir`."),
    ("R8", "Run `s1ft --version`; when it is lower than 1.4.0, stop with a message."),
    ("R10", "When no current meeting exists, say so and stop."),
    ("R11", "When the folder has no live file, tell the user to turn on Settings › Live."),
    ("R12", "Do not turn on the live transcript and do not change a setting of the app."),
    ("R13", "Use only lines that end with a newline."),
    ("R14", "Never give the name of a person to a `Peers` line."),
    ("R15", "When you quote a line, give the `start` time of that line."),
    ("R121", "Use `tail` only with a line number or a byte count. Do not use `tail -f`."),
    ("R119", "```bash\nstat -f '%m %N' \"<meetings folder>\"/*/\n```"),
    ("R121", '```bash\ntail -n +<next line> "<live file>"\n```'),
]


def good_live(lines: list[tuple[str, str]] = GOOD_LIVE_LINES) -> str:
    return GOOD_LIVE_FRONT + "# Demo\n\n" + "\n".join(line for _, line in lines) + "\n"


def drop(rule: str) -> str:
    return good_live([pair for pair in GOOD_LIVE_LINES if pair[0] != rule])


def test_live_checker_accepts_good_text() -> None:
    assert live_violations(good_live()) == []


@pytest.mark.parametrize(
    "rule", ["R2", "R3", "R6", "R7", "R8", "R10", "R11", "R12", "R13", "R14", "R15"]
)
def test_live_checker_flags_a_missing_rule(rule: str) -> None:
    assert any(v.startswith(rule + ":") for v in live_violations(drop(rule)))


def test_live_checker_flags_an_allowed_tools_line_with_another_command() -> None:
    bad = good_live().replace("Bash(tail:*)", "Bash(tail:*) Bash(cat:*)")
    assert any(v.startswith("R5:") for v in live_violations(bad))


def test_live_checker_flags_a_write_tool() -> None:
    bad = good_live().replace("Read Bash", "Read Write Bash", 1)
    assert any(v.startswith("R5:") for v in live_violations(bad))


def test_live_checker_flags_a_missing_live_value() -> None:
    bad = good_live().replace('"transcript,live"', '"transcript"')
    assert any(v.startswith("R9:") for v in live_violations(bad))


@pytest.mark.parametrize(
    "command", ["cat <live file>", "date +%s", "grep Peers <live file>", "head -n 3 <live file>"]
)
def test_live_checker_flags_a_shell_command_other_than_r119(command: str) -> None:
    bad = good_live() + f"```bash\n{command}\n```\n"
    assert any(v.startswith("R119:") for v in live_violations(bad))


def test_live_checker_flags_a_pipe_into_another_command() -> None:
    bad = good_live() + '```bash\ntail -n 3 "<live file>" | grep Peers\n```\n'
    assert any(v.startswith("R119:") for v in live_violations(bad))


@pytest.mark.parametrize(
    "extra",
    [
        '```bash\ntail -f "<live file>"\n```\n',
        '```bash\ntail "<live file>"\n```\n',
        "Follow the file with `tail -f`.\n",
    ],
)
def test_live_checker_flags_tail_without_a_count_or_with_follow(extra: str) -> None:
    assert any(v.startswith("R121:") for v in live_violations(good_live() + extra))


@pytest.mark.parametrize("name", LIVE_SKILLS)
def test_live_skill_follows_live_rules(name: str) -> None:
    assert live_violations(skill_text(name)) == []


# live-skills R18 to R32 (R99): text rules of a loop skill.
def loop_violations(text: str) -> list[str]:
    """Return the rule ids that the text of a loop skill breaks (live-skills R18 to R32)."""
    found: list[str] = []
    checks: list[tuple[str, tuple[str, ...]]] = [
        ("R18", (r"\bstop", r"`meeting\.json` exists")),
        ("R19", (r"\bstop", r"\bpath\b", r"folder", r"live file")),
        ("R20", (r"\bstop", r"\bWAV\b", r"60 seconds")),
        ("R21", (r"wait 20 seconds", r"last batch")),
        ("R22", (r"\bstop", r"user tells")),
        ("R23", (r"tell the user the reason",)),
        ("R24", (r"one folder only",)),
        ("R24", (r"(not|never)[^.\n]*next meeting",)),
        ("R25", (r"10 minutes", r"(one time|once)")),
        ("R26", (r"shell command", r"file read")),
        ("R28", (r"shell command", r"60 seconds or less")),
        ("R30", (r"last `seq`", r"only the lines after")),
        ("R31", (r"ignore", r"`seq`", r"before")),
        ("R32", (r"no text", r"batch")),
    ]
    for rule, patterns in checks:
        if not has_sentence(text, *patterns):
            found.append(f"{rule}: missing sentence {patterns}")
    for line in text.splitlines():
        if re.search(
            r"background task|run_in_background|\bMonitor\b|sub-?agent|\bTask tool",
            line,
            re.IGNORECASE,
        ) and not NEGATION.search(line):
            found.append(f"R27: needs a tool that only one agent has: {line.strip()!r}")
    for command in shell_commands(text):
        for seconds in re.findall(r"\bsleep\s+(\d+)", command):
            if int(seconds) > 60:
                found.append(f"R28: a command waits more than 60 seconds: {command!r}")
    found += [f"R29: {v}" for v in follows_tail(text)]
    return found


GOOD_LOOP_LINES: list[tuple[str, str]] = [
    ("R18", "Stop when `meeting.json` exists in your folder."),
    ("R19", "Stop when the folder or its live file is not at its path."),
    ("R20", "Stop when no WAV file of the folder changed in the last 60 seconds."),
    ("R21", "Before it stops for that reason, wait 20 seconds and read one last batch."),
    ("R22", "Stop when the user tells you to stop."),
    ("R23", "When you stop, tell the user the reason."),
    ("R24", "Follow one folder only."),
    ("R24", "Do not go on to the next meeting."),
    ("R25", "When the live file gets no new line for 10 minutes, tell the user one time."),
    ("R26", "Use only a shell command and a file read."),
    ("R28", "Each shell command must end in 60 seconds or less."),
    ("R29", "Do not run `tail -f`."),
    ("R30", "Keep the last `seq` that you used and read only the lines after it."),
    ("R31", "Ignore a line with a `seq` that you used before."),
    ("R32", "Give no text for a batch that gives no result."),
    ("R28", '```bash\nsleep 30; tail -n +<next line> "<live file>"\n```'),
]
GOOD_LOOP = "\n".join(line for _, line in GOOD_LOOP_LINES) + "\n"


def test_loop_checker_accepts_good_text() -> None:
    assert loop_violations(GOOD_LOOP) == []


@pytest.mark.parametrize(
    "rule",
    ["R18", "R19", "R20", "R21", "R22", "R23", "R24", "R25", "R26", "R30", "R31", "R32"],
)
def test_loop_checker_flags_a_missing_rule(rule: str) -> None:
    text = "\n".join(line for r, line in GOOD_LOOP_LINES if r != rule) + "\n"
    assert any(v.startswith(rule + ":") for v in loop_violations(text))


def test_loop_checker_flags_each_half_of_r24() -> None:
    for dropped in ("Follow one folder only.", "Do not go on to the next meeting."):
        text = GOOD_LOOP.replace(dropped, "")
        assert any(v.startswith("R24:") for v in loop_violations(text)), dropped


def test_loop_checker_flags_a_missing_command_limit() -> None:
    text = GOOD_LOOP.replace("Each shell command must end in 60 seconds or less.", "")
    assert any(v.startswith("R28:") for v in loop_violations(text))


@pytest.mark.parametrize("seconds", ["61", "300"])
def test_loop_checker_flags_a_long_sleep(seconds: str) -> None:
    text = GOOD_LOOP + f"```bash\nsleep {seconds}\n```\n"
    assert any(v.startswith("R28:") for v in loop_violations(text))


@pytest.mark.parametrize(
    "extra",
    [
        "Start a background task that reads the file.\n",
        "Use the Monitor tool to watch the file.\n",
        "Start a subagent for the loop.\n",
    ],
)
def test_loop_checker_flags_a_tool_that_only_one_agent_has(extra: str) -> None:
    assert any(v.startswith("R27:") for v in loop_violations(GOOD_LOOP + extra))


@pytest.mark.parametrize(
    "extra", ['```bash\ntail -f "<live file>"\n```\n', "Run `tail -f` on the live file.\n"]
)
def test_loop_checker_flags_tail_follow(extra: str) -> None:
    assert any(v.startswith("R29:") for v in loop_violations(GOOD_LOOP + extra))


@pytest.mark.parametrize("name", LOOP_SKILLS)
def test_loop_skill_follows_loop_rules(name: str) -> None:
    assert loop_violations(skill_text(name)) == []


def test_loop_skills_are_live_skills_and_new_skills() -> None:
    assert set(LOOP_SKILLS) <= set(LIVE_SKILLS)
    assert set(LIVE_SKILLS) <= set(NEW_SKILLS)
