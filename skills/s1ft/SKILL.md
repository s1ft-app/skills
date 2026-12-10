---
name: s1ft
description: Use when the user asks about their recorded meetings, what was said in a call, a transcript, a meeting summary, or how they spoke (pauses, pace, uptalk, fillers, interruptions). Reads the local s1ft meeting folders through the s1ft command line.
compatibility: Needs the s1ft macOS app (S1ft.app) with at least one recorded meeting. The live section (Follow a meeting live) needs S1ft 1.4.0 or later.
allowed-tools: Bash(s1ft:*) Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*) Read
metadata:
  s1ft-uses: "transcript,meeting,voice"
---

# s1ft meetings

s1ft records meetings on the user's Mac and keeps every meeting in its own folder. This skill reads that data. It never changes it. Everything stays on the device.

## 1. Set up the command line (once)

The app ships the command line inside `S1ft.app`. Link it into the user's own bin folder. Run this as the normal user. It is safe to run again.

```bash
mkdir -p ~/.local/bin
ln -sf /Applications/S1ft.app/Contents/Helpers/s1ft ~/.local/bin/s1ft
```

If `~/.local/bin` is not on the `PATH`, call `~/.local/bin/s1ft` by its full path.

## 2. Check the version, then stop if it is incompatible

Run `s1ft --version`. It prints `s1ft <version>`, for example `s1ft 1.3.0`. The command line ships with the app, so this is the app version.

- A version from 1.3.0 upward writes the files in this document.
- Each data file also carries a `schemaVersion`. This skill knows `meeting.json` 1, `transcript.json` 1, `telemetry.json` 2 and `transcript.live.jsonl` 1.
- If the version is lower, or a file has another `schemaVersion`, treat it as incompatible. Stop and tell the user to update S1ft. Do not guess at the format.

## 3. The commands

No command changes a meeting. Only `s1ft config dir <path>` writes, and it writes only the folder setting. Add `--json` to get JSON on stdout. Add `--dir <path>` to read another meetings folder.

The command line picks the meetings folder in this order:

1. `--dir <path>`
2. the `meetingsDir` key in `~/Library/Application Support/s1ft/cli.json`
3. the output folder set in the s1ft app
4. `~/Documents/s1ft Meetings`

| Command | What it does |
|---|---|
| `s1ft meetings list [--since D] [--until D] [--attendee X]` | One meeting per line, newest first: `id`, tab, `start`, tab, `name`. `--attendee` keeps only meetings with that attendee. It needs S1ft 1.3.0 or later; S1ft 1.2.0 has no `--attendee`. |
| `s1ft meetings search <text> [--since D] [--until D] [--attendee X]` | The same, only for meetings whose name or transcript text contains `<text>`. Case and accents are ignored. `--attendee` works as for `meetings list` (S1ft 1.3.0 or later). |
| `s1ft meetings show <id>` | Meeting details and the transcript. |
| `s1ft voice stats <id>` | Numbers per span from `telemetry.json`. Options: `--silence-threshold-dbfs` (default -50), `--min-silence-ms` (default 300), `--percentiles` (default 10,50,90). |
| `s1ft config dir [--json]` | Prints the folder in use: the path, then `source: <--dir\|config\|app setting\|default>`. With `--json`: `{"directory":..,"source":..}`. |
| `s1ft config dir <path>` | Saves `<path>` as the meetings folder (`meetingsDir` in `cli.json`). Exit `3` if `<path>` is not an existing folder. This is the only command that writes, and it writes only that setting. |
| `s1ft --version` | `s1ft <version>`. |

Details:

- `<id>` is the `id` UUID from `meeting.json` (first column of `meetings list`), in any letter case. It is not the folder name.
- `--since` and `--until` take `YYYY-MM-DD` (the whole local day, inclusive) or a full ISO 8601 instant such as `2026-10-12T09:30:00Z`.
- `meetings list --json` and `meetings search --json` print `{"directory":"<folder>","meetings":[...]}`. `directory` is the meetings folder that was searched. Each row has `id`, `name`, `platform`, `start`, `end` and `directory` (the meeting folder).
- `meetings show <id> --json` prints `{"meeting": ..., "transcript": ..., "files": {"meeting": ..., "transcript": ..., "telemetry": ...}}`. `meeting` and `transcript` hold the parsed file contents. `files` holds the file paths. A file that does not exist is `null`. There is no voice block: use `s1ft voice stats`.
- `voice stats --json` prints `frameMs`, `options` and `spans`. Each span has `start`, `durationSec`, `frameCount`, `voicedFrameCount`, `pitchMinHz`, `pitchMaxHz`, `pitchRangeHz`, `pitchPercentilesHz` (keys such as `p10`, `p50`, `p90`), `rmsMeanDbfs`, `peakMaxDbfs`, `silenceCount` and `silenceTotalSec`.
- The command line never reads `transcript.md` (an old format). A meeting with only `transcript.md` shows `"transcript": null`.

Exit codes: `0` ok, `3` missing data (unknown id, missing meetings folder, no version 2 `telemetry.json`), `4` usage error (bad option or date). The message is on stderr and stdout is empty.

### Empty result or missing folder

An empty `meetings list` or `meetings search` exits `0`. Stdout is empty (or `{"directory":"<folder>","meetings":[]}` with `--json`). Stderr says `s1ft: No meetings found in <folder>. Only meetings recorded with S1ft 1.3 or later appear.` A missing folder exits `3` with `s1ft: The meetings folder does not exist: <folder>. ...`.

In both cases:

1. Tell the user which folder was searched (from stderr, or `directory` in the JSON, or `s1ft config dir`). Say that recordings made before S1ft 1.3 do not appear.
2. Ask the user for the folder that holds their meetings.
3. Run `s1ft config dir <path>`. If it exits `3`, the folder does not exist: ask again.
4. Run the first command again.

Do not guess a folder and do not search the whole disk.

## 4. The meeting folder and its data files

A meeting folder holds `meeting.json`, usually `transcript.json`, and for newer meetings `telemetry.json`. When the user turned on the live transcript, it also holds `transcript.live.jsonl`. A folder without `meeting.json` is not a meeting yet. Every file has a `schemaVersion`.

### `meeting.json` (schemaVersion 1)

- `schemaVersion`: 1
- `id`: the meeting UUID
- `name`: the meeting name (from the calendar, or set by the user)
- `platform`: the bundle id of the app that was recorded, or `manual`
- `start`, `end`: ISO 8601 instants, for example `2026-10-12T09:30:00Z`
- `calendarEvents`: calendar events that matched the time. Each one has:
  - `title`
  - `start`, `end`: ISO 8601
  - `isAllDay`: boolean
  - `attendees`: list of objects with `name` and `email` (either can be missing or null)
  - `usedForName`: true only when this event gave the meeting its name

### `transcript.json` (schemaVersion 1)

- `schemaVersion`: 1
- `segments`: list in time order. Each segment has:
  - `speaker`: `Me` for the user's microphone. Other people are `Participant`, or `Participant 1`, `Participant 2` and so on when the app told them apart.
  - `start`, `end`: seconds from the start of the recording (numbers)
  - `text`

### `telemetry.json` (schemaVersion 2)

Raw frames of the user's microphone only. It has no data about other speakers and no scores.

- `schemaVersion`: 2
- `source`: `microphone`
- `method`: how the frames were measured: `frameMs` (frame length), `windowSamples`, `pitchAlgorithm` and `pitchRangeHz` (min and max)
- `sampleRateHz`: sample rate of the audio
- `spans`: one span per "Me" segment. Each span has:
  - `start`: seconds from the start of the recording. Frame `i` starts at `start + i * frameMs / 1000`.
  - `pitchHz`: one value per frame, `null` where no pitch was found
  - `rmsDbfs`: one level per frame in dBFS
  - `peakDbfs`: one peak per frame in dBFS

An older meeting can hold a `telemetry.json` with `schemaVersion` 1 (summary numbers per utterance). It is incompatible with this skill: say so, and use the transcript only.

### `transcript.live.jsonl` (schemaVersion 1)

The live transcript. The app writes it while the meeting runs, and only when the user turned it on in Settings › Live. It is JSON Lines: one JSON object on each line. The command line does not read it. Read it with the Read tool. To follow a running meeting, use the section "Follow a meeting live".

- Line 1 is the header: `{"schemaVersion":1,"kind":"live"}`.
- Each next line holds one complete sentence:
  - `seq`: 1, 2, 3 and so on, in write order. A gap or a repeat means that a line is missing or doubled.
  - `speaker`: `Me` for the user's microphone, `Peers` for everyone else (the system audio). The live file does not tell other people apart.
  - `start`, `end`: seconds from the start of the recording. The times of one speaker rise. Lines of `Me` and `Peers` can come out of time order.
  - `text`
- A line never changes after the app writes it. Use only lines that end with a newline: the last line can still be in progress.
- `transcript.json` is the final transcript. When it exists, use it and not the live file. The meeting is complete when `meeting.json` exists.

## 5. If the command line cannot run

If `s1ft` is not installed, or cannot run (the app is missing, or the call fails for a reason other than exit 3 or 4), read the data files directly. Find the meetings folder in the same order as the command line: the `meetingsDir` key in `~/Library/Application Support/s1ft/cli.json`, then the output folder of the s1ft app, then `~/Documents/s1ft Meetings`. If no folder holds a meeting, tell the user which folders you looked in, say that recordings before S1ft 1.3 do not appear, and ask for the folder. Use the folder the user names. Each subfolder with a `meeting.json` is one meeting. Read `meeting.json`, `transcript.json` and `telemetry.json` with the Read tool, and compute the numbers from the frames by the rules below. Check the `schemaVersion` of every file first.

## 6. How to read the voice data

Say what the data shows. Do not score the user and do not judge. Say when the data is not enough. Voice data covers only the user (`Me`).

- **Pauses.** Silence inside a span: `silenceCount` and `silenceTotalSec` from `s1ft voice stats`. Tune what counts as silence with `--silence-threshold-dbfs` and `--min-silence-ms`. Gaps between segments in `transcript.json` (next `start` minus this `end`) show pauses between turns. A pause before an answer is thinking time, not always a problem.
- **Pace.** Words in a segment divided by its length in minutes (`end` minus `start`). Report the range across segments, not only the mean. Short segments give noisy numbers.
- **Uptalk.** A rising pitch at the end of a statement. In a span, compare `pitchHz` of the last voiced frames with the frames before them (`pitchPercentilesHz` gives the usual range). Count it only on statements, not on questions.
- **Fillers.** Count filler words in the `text` of the user's segments ("um", "uh", "like", "you know", "so", and the equivalents in the meeting language). Give the count per minute of the user's speaking time.
- **Interruptions.** A segment of one speaker that starts before the previous segment of another speaker has ended (`start` less than the earlier `end`). Say who started speaking over whom, and how often. Overlap of one or two seconds is often normal turn-taking.

When you quote the user, use the `text` field as it is and give the `start` time of the segment.

## 7. Follow a meeting live

Use this section to follow a meeting that is still running. It needs S1ft 1.4.0 or later and the live transcript turned on in Settings › Live. Use only the commands `s1ft`, `ls`, `stat`, `sleep` and `tail` here. Never use `tail -f`: a command that does not end blocks the agent.

### Find the current meeting

List the meeting folders with their change times. Get the meetings folder from `s1ft config dir`.

```bash
s1ft config dir
stat -f '%m %N' "<meetings dir>"/*/
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
```

The current meeting is the newest folder that has `transcript.live.jsonl` and no `meeting.json`. That folder must also have a `mic.wav` or a `system.wav` that changed in the last 60 seconds (`%m` is the change time in seconds since 1970; compare it with the current time that you know, or read it again after a wait and check that it did not grow). An old folder with a failed transcription has no `meeting.json` too, but its WAV files do not change. If no folder fits, tell the user that no meeting is live. Follow one folder only. Do not go on to the next meeting.

### What the lines are

- `Peers` is all other people together. The live file does not tell them apart.
- A pause of 1.2 seconds or 15 seconds of speech ends a line.
- The live engine adds some seconds to the time between speech and its line.
- A local model can fall behind the speech, so the lines come later and later.

### Read the new lines

Keep the line number of the first line that you have not read. Line 1 is the header, so the line with `seq` N is line N + 1. Run one wait command. It waits up to 30 seconds and prints the lines from that line on. Never use a wait of more than 60 seconds.

```bash
sleep 30; tail -n +<next line> "<live file>"
```

`tail` also prints a last piece that has no newline: the line is still in progress. Use only the lines that end with a newline. Drop a last piece without a newline, and read it again with the next call, from its first byte (the same line number). Ignore a line with a `seq` that you used before.

### When to stop

Stop and tell the user the reason in each of these cases:

- Stop when `meeting.json` exists in the folder. The meeting has ended.
- Stop when the folder or the live file is not at its path. The folder can get a new name before `meeting.json` exists. Do not look for it.
- Stop when no WAV file (`mic.wav` or `system.wav`) of the folder changed in the last 60 seconds. Before you stop, wait 20 seconds and read one last batch, because the last line can come after the audio stops.
- Stop when the user tells you to stop.

When the live file gets no new line for 10 minutes, tell the user one time: an engine failure stops the lines.

After the end, use `s1ft meetings show <id>` for the full transcript. `transcript.json` is the final transcript.
