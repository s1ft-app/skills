"""AC 4-11: the base skill skills/s1ft/SKILL.md."""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from conftest import (
    BASE_SKILL,
    LIVE_COMMANDS,
    NEW_SKILLS,
    REPO,
    VALIDATOR,
    follows_tail,
    has_sentence,
    run_validator,
    shell_commands,
)

APP_HELPER = "/Applications/S1ft.app/Contents/Helpers/s1ft"
LINK = "~/.local/bin/s1ft"


@pytest.fixture
def skill_text() -> str:
    assert BASE_SKILL.is_file(), "skills/s1ft/SKILL.md does not exist"
    return BASE_SKILL.read_text(encoding="utf-8")


def has_all(text: str, words: list[str]) -> list[str]:
    lowered = text.lower()
    return [w for w in words if w.lower() not in lowered]


# AC 4 (R78, R79)
def test_base_skill_exists_in_skill_md_format(skill_text: str) -> None:
    assert skill_text.startswith("---\n")
    assert re.search(r"^name:\s*s1ft\s*$", skill_text, re.MULTILINE)
    assert re.search(r"^description:\s*\S", skill_text, re.MULTILINE)


def test_validator_passes_on_repo_skills() -> None:
    assert VALIDATOR.is_file(), "scripts/validate_skills.py does not exist"
    assert BASE_SKILL.is_file(), "skills/s1ft/SKILL.md does not exist"
    result = run_validator(REPO / "skills")
    assert result.returncode == 0, result.stdout + result.stderr


def test_validator_default_run_is_green() -> None:
    """The issue's test strategy: `python3 scripts/validate_skills.py` with no argument."""
    assert VALIDATOR.is_file(), "scripts/validate_skills.py does not exist"
    result = subprocess.run(
        [sys.executable, str(VALIDATOR)],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


# AC 5 (R80)
def test_describes_meeting_folder_and_data_files(skill_text: str) -> None:
    missing = has_all(
        skill_text,
        ["meeting folder", "meeting.json", "transcript.json", "telemetry.json", "schemaVersion"],
    )
    assert not missing, missing


# pazaletskiy/s1ft-workspace#349: the opt-in live transcript file
def test_describes_live_transcript_file(skill_text: str) -> None:
    missing = has_all(
        skill_text,
        [
            "transcript.live.jsonl",
            '{"schemaVersion":1,"kind":"live"}',
            "`seq`",
            "`Me`",
            "`Peers`",
            "complete sentence",
            "end with a newline",
            "never changes",
        ],
    )
    assert not missing, missing


def test_describes_meeting_json_schema(skill_text: str) -> None:
    fields = [
        "id",
        "name",
        "platform",
        "start",
        "end",
        "calendarEvents",
        "title",
        "isAllDay",
        "attendees",
        "email",
        "usedForName",
    ]
    missing = [f for f in fields if f"`{f}`" not in skill_text]
    assert not missing, missing


def test_describes_transcript_json_schema(skill_text: str) -> None:
    missing = [
        f for f in ["segments", "speaker", "start", "end", "text"] if f"`{f}`" not in skill_text
    ]
    assert not missing, missing


def test_describes_telemetry_json_schema(skill_text: str) -> None:
    fields = ["source", "method", "sampleRateHz", "spans", "pitchHz", "rmsDbfs", "peakDbfs"]
    missing = [f for f in fields if f"`{f}`" not in skill_text]
    assert not missing, missing


def test_names_each_cli_command(skill_text: str) -> None:
    commands = [
        "s1ft meetings list",
        "s1ft meetings search",
        "s1ft meetings show",
        "s1ft voice stats",
        "s1ft --version",
    ]
    missing = [c for c in commands if c not in skill_text]
    assert not missing, missing


def test_names_cli_options(skill_text: str) -> None:
    missing = [o for o in ["--json", "--since", "--until", "--dir"] if o not in skill_text]
    assert not missing, missing


# AC 6 (R81)
def test_has_interpretation_guidance(skill_text: str) -> None:
    missing = has_all(skill_text, ["pauses", "pace", "uptalk", "fillers", "interruptions"])
    assert not missing, missing


# AC 7 (R82)
def test_version_check_and_stop(skill_text: str) -> None:
    lowered = skill_text.lower()
    assert "s1ft --version" in skill_text
    assert "incompatible" in lowered
    assert "stop" in lowered


# AC 8 (R83)
def test_fallback_reads_data_files_directly(skill_text: str) -> None:
    lowered = skill_text.lower()
    assert "directly" in lowered
    assert re.search(r"cannot run|can't run|cannot be run|unable to run|not installed", lowered)


# AC 9 (R168)
def test_install_step_links_cli(skill_text: str) -> None:
    assert LINK in skill_text
    assert APP_HELPER in skill_text
    assert link_lines(skill_text), "no `ln` command in a fenced shell block"


def link_lines(text: str) -> list[str]:
    """Lines of fenced sh/bash blocks that make the link: `mkdir` and `ln` commands."""
    lines: list[str] = []
    for block in re.findall(r"```(?:bash|sh|zsh|shell)\n(.*?)```", text, re.DOTALL):
        for line in block.splitlines():
            stripped = line.strip().lstrip("$ ").strip()
            if re.match(r"(mkdir|ln)\s", stripped):
                lines.append(stripped)
    return lines if any(line.startswith("ln ") for line in lines) else []


# AC 10 (R169)
def test_link_step_runs_as_normal_user_with_temp_home(skill_text: str, tmp_path: Path) -> None:
    lines = link_lines(skill_text)
    assert lines, "no `ln` command in a fenced shell block"
    assert not any(re.search(r"\bsudo\b", line) for line in lines)
    home = tmp_path / "home"
    home.mkdir()
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home)}
    result = subprocess.run(
        ["bash", "-c", "set -e\n" + "\n".join(lines)],
        env=env,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    link = home / ".local" / "bin" / "s1ft"
    assert link.is_symlink()
    assert os.readlink(link) == APP_HELPER
    # Running the step twice must still work.
    again = subprocess.run(
        ["bash", "-c", "set -e\n" + "\n".join(lines)],
        env=env,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert again.returncode == 0, again.stderr
    assert os.readlink(link) == APP_HELPER


def test_skill_does_not_ask_for_administrator_rights(skill_text: str) -> None:
    assert not re.search(r"\bsudo\b", skill_text)


# AC 11 (R84)
def online() -> bool:
    try:
        socket.create_connection(("github.com", 443), timeout=5).close()
    except OSError:
        return False
    return True


@pytest.mark.network
def test_npx_skills_add_installs_into_temp_home(tmp_path: Path) -> None:
    if shutil.which("npx") is None:
        pytest.skip("npx is not installed")
    if not online():
        pytest.skip("github.com is not reachable")
    home = tmp_path / "home"
    home.mkdir()
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "CI": "1",
        "DISABLE_TELEMETRY": "1",
    }
    result = subprocess.run(
        [
            "npx",
            "--yes",
            "skills",
            "add",
            "s1ft-app/skills",
            "--skill",
            "s1ft",
            "-a",
            "claude-code",
            "-y",
        ],
        env=env,
        cwd=home,
        capture_output=True,
        text=True,
        timeout=240,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    installed = [p for p in home.rglob("SKILL.md") if p.parent.name == "s1ft"]
    assert installed, f"no s1ft/SKILL.md under the temp HOME\n{result.stdout}\n{result.stderr}"
    assert "name: s1ft" in installed[0].read_text(encoding="utf-8")


# R13: after the merge, `npx skills add` installs each new skill.
@pytest.mark.network
@pytest.mark.parametrize("name", NEW_SKILLS)
def test_npx_skills_add_installs_each_new_skill(name: str, tmp_path: Path) -> None:
    if shutil.which("npx") is None:
        pytest.skip("npx is not installed")
    if not online():
        pytest.skip("github.com is not reachable")
    home = tmp_path / "home"
    home.mkdir()
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "CI": "1",
        "DISABLE_TELEMETRY": "1",
    }
    result = subprocess.run(
        [
            "npx",
            "--yes",
            "skills",
            "add",
            "s1ft-app/skills",
            "--skill",
            name,
            "-a",
            "claude-code",
            "-y",
        ],
        env=env,
        cwd=home,
        capture_output=True,
        text=True,
        timeout=240,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    installed = [p for p in home.rglob("SKILL.md") if p.parent.name == name]
    assert installed, f"no {name}/SKILL.md under the temp HOME\n{result.stdout}\n{result.stderr}"
    assert f"name: {name}" in installed[0].read_text(encoding="utf-8")


# #208 AC 6: meetings folder resolution, empty result, config dir
def test_documents_folder_order(skill_text: str) -> None:
    assert "meetingsDir" in skill_text
    assert "Application Support/s1ft/cli.json" in skill_text
    order = [
        skill_text.index(k)
        for k in [
            "`--dir <path>`",
            "meetingsDir",
            "the output folder set in the s1ft app",
            "Documents/s1ft Meetings",
        ]
    ]
    assert order == sorted(order)


def test_documents_config_dir_command(skill_text: str) -> None:
    assert "s1ft config dir <path>" in skill_text
    assert "s1ft config dir [--json]" in skill_text
    assert "source:" in skill_text


def test_documents_directory_key_in_json(skill_text: str) -> None:
    assert '{"directory":"<folder>","meetings":[...]}' in skill_text
    assert '{"meetings":[...]}' not in skill_text


def test_empty_result_section(skill_text: str) -> None:
    section = skill_text.split("### Empty result or missing folder", 1)
    assert len(section) == 2, "no empty-result section"
    body = section[1].split("\n## ", 1)[0]
    lowered = body.lower()
    for word in [
        "which folder was searched",
        "1.3",
        "ask the user",
        "s1ft config dir <path>",
        "exits `3`",
    ]:
        assert word.lower() in lowered, word
    assert "retry" in lowered or "again" in lowered


def test_fallback_reads_cli_json_first(skill_text: str) -> None:
    fallback = skill_text.split("## 5.", 1)[1].split("\n## ", 1)[0]
    assert fallback.index("cli.json") < fallback.index("Documents/s1ft Meetings")
    assert "ask for the folder" in fallback


# sl-2-3a AC 1 (R57): the command table names `--attendee` for meetings list and search
def table_row(text: str, command: str) -> str:
    rows = [ln for ln in text.splitlines() if ln.startswith(f"| `{command}")]
    assert len(rows) == 1, f"expected one command table row for `{command}`, found {len(rows)}"
    return rows[0]


def test_command_table_names_attendee_for_meetings_list(skill_text: str) -> None:
    assert "--attendee" in table_row(skill_text, "s1ft meetings list")


def test_command_table_names_attendee_for_meetings_search(skill_text: str) -> None:
    assert "--attendee" in table_row(skill_text, "s1ft meetings search")


def test_attendee_only_in_list_and_search_rows(skill_text: str) -> None:
    for command in ["s1ft meetings show", "s1ft voice stats", "s1ft config dir", "s1ft --version"]:
        for line in skill_text.splitlines():
            if line.startswith(f"| `{command}"):
                assert "--attendee" not in line, line


# sl-2-3a AC 2 (R57, R58): the skill states the first S1ft version that has `--attendee`.
# The CLI of S1ft 1.2.0 has no `--attendee`; 1.3.0 is the first release with it.
def test_states_first_version_with_attendee(skill_text: str) -> None:
    lines = [ln for ln in skill_text.splitlines() if "--attendee" in ln]
    assert lines, "the skill does not mention --attendee"
    assert any("1.3.0" in ln for ln in lines), (
        "no line names --attendee together with the first S1ft version (1.3.0)"
    )


# live-skills ls-1-1 (R33 to R47, R100, R122): the section "Follow a meeting live".
# Conventions the section follows, so that the tests can run its commands:
# - The commands are in fenced code blocks of the section.
# - The wait command is one line with `sleep <seconds>` and `tail`.
# - In a command, a placeholder is `<...>`. A placeholder with "file" or "path" in it stands for
#   the live file. A placeholder with "line", "seq", "next", "offset" or "byte" in it stands for
#   the number after `tail -n +` (the first line that the agent has not read) or after
#   `tail -c +` (the first byte that the agent has not read).
def live_section(text: str) -> str:
    match = re.search(r"^(#{2,3})\s+(?:\d+\.\s*)?Follow a meeting live\s*$", text, re.MULTILINE)
    assert match, 'the base skill has no section "Follow a meeting live"'
    rest = text[match.end() :]
    following = re.search(rf"^#{{1,{len(match.group(1))}}}\s", rest, re.MULTILINE)
    return rest[: following.start()] if following else rest


def code_lines(section: str) -> list[str]:
    lines: list[str] = []
    for block in re.findall(r"```[^\n]*\n(.*?)```", section, re.DOTALL):
        lines += [ln.strip() for ln in block.splitlines() if ln.strip() and ln.strip()[0] != "#"]
    return lines


def wait_commands(section: str) -> list[str]:
    return [ln for ln in code_lines(section) if "sleep" in ln and "tail" in ln]


def frontmatter_value(text: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.+)$", text, re.MULTILINE)
    assert match, f"no {key} line"
    return match.group(1)


# R33
def test_r33_has_section_follow_a_meeting_live(skill_text: str) -> None:
    assert live_section(skill_text).strip()


# R34, R16, R17
def test_r34_finds_the_current_meeting(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"newest folder", r"transcript\.live\.jsonl", r"meeting\.json")
    assert has_sentence(live_text, r"mic\.wav", r"system\.wav", r"60 seconds", r"chang")
    assert has_sentence(live_text, r"failed transcription|old folder")


# R35
def test_r35_gives_commands_that_list_folders_with_change_times(skill_text: str) -> None:
    live_text = live_section(skill_text)
    lines = code_lines(live_text)
    assert any(re.match(r"stat\b", ln) and "%m" in ln for ln in lines) or any(
        re.match(r"ls\b", ln) and re.search(r"\s-\w*l", ln) for ln in lines
    ), "no command lists the folders with their change times (stat -f %m, or ls -l)"
    assert any("s1ft config dir" in ln for ln in lines)


# R36
def test_r36_peers_is_all_other_people_together(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"`Peers`", r"all other people")


# R37
def test_r37_says_what_ends_a_line(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"1\.2 seconds", r"15 seconds")


# R38, R39
def test_r38_r39_live_engine_adds_seconds_and_a_local_model_falls_behind(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"live engine", r"\bseconds\b", r"\badds?\b")
    assert has_sentence(live_text, r"local model", r"fall behind")


# R40
def test_r40_gives_one_wait_command_of_60_seconds_or_less(skill_text: str) -> None:
    live_text = live_section(skill_text)
    commands = wait_commands(live_text)
    assert len(commands) == 1, f"need one command with sleep and tail: {commands}"
    waits = [int(n) for n in re.findall(r"\bsleep\s+(\d+)", commands[0])]
    assert len(waits) == 1
    assert 0 < waits[0] <= 60
    assert re.search(r"\btail\s+-[nc]\s*\+", commands[0]), "tail needs -n + or -c + and a start"
    assert has_sentence(live_text, r"newline")


# R41: the end rules of R18 to R21
def test_r41_gives_the_end_rules(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"\bstop", r"`meeting\.json` exists")
    assert has_sentence(live_text, r"\bstop", r"\bpath\b", r"folder", r"live file")
    assert has_sentence(live_text, r"\bstop", r"\bWAV\b|mic\.wav", r"60 seconds")
    assert has_sentence(live_text, r"wait 20 seconds", r"last batch")


# R42
def test_r42_folder_can_get_a_new_name(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"new name", r"before `meeting\.json`")


# R43
def test_r43_uses_meetings_show_after_the_end(skill_text: str) -> None:
    live_text = live_section(skill_text)
    assert has_sentence(live_text, r"s1ft meetings show", r"\bend\b|\bstop")


# R44: no `tail -f` without a time limit. Line 122 of main has an open `tail -f`.
def test_r44_does_not_tell_the_agent_to_follow_with_tail(skill_text: str) -> None:
    assert follows_tail(skill_text) == []


# R45
def test_r45_allowed_tools_permits_the_commands_of_the_section(skill_text: str) -> None:
    live_text = live_section(skill_text)
    allowed = frontmatter_value(skill_text.split("\n---\n", 1)[0], "allowed-tools").split()
    used = {c.split()[0] for c in shell_commands(live_text)}
    assert {"stat", "sleep", "tail"} <= used, used
    for command in used:
        assert f"Bash({command}:*)" in allowed, f"allowed-tools lacks Bash({command}:*)"


# R46
def test_r46_compatibility_names_the_version_of_the_live_section(skill_text: str) -> None:
    line = frontmatter_value(skill_text.split("\n---\n", 1)[0], "compatibility")
    assert "1.4.0" in line
    assert "live" in line.lower()


# R122
def test_r122_commands_use_only_r119_commands(skill_text: str) -> None:
    live_text = live_section(skill_text)
    commands = shell_commands(live_text)
    assert commands, "the section has no command"
    bad = [c for c in commands if c.split()[0] not in LIVE_COMMANDS]
    assert not bad, bad


# R47: one test for each of R33 to R46
def test_r47_has_a_test_for_each_of_r33_to_r46() -> None:
    names = " ".join(n for n in globals() if n.startswith("test_r"))
    for rule in list(range(33, 47)) + [100, 122]:
        assert re.search(rf"test_r(\d+_)*{rule}\b|test_r{rule}_|_r{rule}_", names), f"R{rule}"


# R100, R13, R28: run the wait command on a temporary live file while lines come in.
def live_line(seq: int) -> str:
    return f'{{"seq":{seq},"speaker":"Peers","start":1.0,"end":2.0,"text":"line {seq}"}}'


def test_r100_wait_command_prints_only_the_new_complete_lines(
    skill_text: str, tmp_path: Path
) -> None:
    live_text = live_section(skill_text)
    commands = wait_commands(live_text)
    assert len(commands) == 1, f"need one command with sleep and tail: {commands}"
    live = tmp_path / "transcript.live.jsonl"
    old = '{"schemaVersion":1,"kind":"live"}\n' + live_line(1) + "\n" + live_line(2) + "\n"
    live.write_text(old, encoding="utf-8")
    by_bytes = bool(re.search(r"\btail\s+-c", commands[0]))
    first_unread = len(old.encode()) + 1 if by_bytes else 4

    def fill(match: re.Match[str]) -> str:
        name = match.group(0).lower()
        if re.search(r"file|path", name):
            return str(live)
        if re.search(r"line|seq|next|offset|byte", name):
            return str(first_unread)
        raise AssertionError(f"unknown placeholder {name}")

    command = re.sub(r"<[^>]+>", fill, re.sub(r"\bsleep\s+\d+", "sleep 2", commands[0]))

    def add_lines() -> None:
        time.sleep(0.5)
        with live.open("a", encoding="utf-8") as handle:
            handle.write(live_line(3) + "\n")
        time.sleep(0.5)
        with live.open("a", encoding="utf-8") as handle:
            handle.write(live_line(4))  # no newline: the line is still in progress (R13)

    writer = threading.Thread(target=add_lines)
    started = time.monotonic()
    writer.start()
    result = subprocess.run(
        ["/bin/sh", "-c", command],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=70,
        check=False,
    )
    elapsed = time.monotonic() - started
    writer.join()
    assert result.returncode == 0, result.stderr
    assert elapsed <= 60, elapsed
    complete = [ln for ln in result.stdout.splitlines(keepends=True) if ln.endswith("\n")]
    assert [ln.strip() for ln in complete] == [live_line(3)], result.stdout
    assert "line 1" not in result.stdout and "line 2" not in result.stdout, result.stdout
