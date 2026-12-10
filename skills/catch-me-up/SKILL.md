---
name: catch-me-up
description: Use when the user joined a meeting late, lost the thread, or asks what was said in the last few minutes of a meeting that goes on now. Reads the live transcript one time and gives a short recap of the last minutes.
compatibility: Needs the s1ft macOS app (S1ft.app) 1.4.0 or later, the live transcript turned on in Settings › Live, and a meeting that is recording now.
allowed-tools: Bash(s1ft:*) Read Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*)
metadata:
  s1ft-uses: "transcript,live"
---

# Catch me up

Give a short recap of the last minutes of the meeting that the user is in now. The recap is for a person who needs to rejoin the talk.

## 1. Check the rules of this skill

- Use the `s1ft` skill for data access and for the format of the live file. Do not repeat its setup here.
- Run `s1ft --version`; when it is lower than 1.4.0, stop and tell the user to update S1ft.
- Do not create, change or delete a file. Give the recap in the reply only.
- Do not turn on the live transcript and do not change a setting of the app.
- Read the live file one time. Do not loop, and do not wait for new lines.
- In a folder without `meeting.json`, open no file other than the live file.
- Read only the change times of `mic.wav` and `system.wav`, and do not open them.

## 2. Find the current meeting

Get the meetings folder with `s1ft config dir`. List the folders with their change times, then read the change times of the WAV files of the best folder.

```bash
s1ft config dir
stat -f '%m %N' "<meetings dir>"/*/
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
sleep 5
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
```

The current meeting is the newest folder that has `transcript.live.jsonl` and no `meeting.json`. That folder must also have a `mic.wav` or a `system.wav` that changed in the last 60 seconds. You have no clock, so do not use `date`. Read the change time twice with `stat -f '%m'`, as in the commands above, with `sleep 5` between the two reads. A WAV file whose change time is different in the second read is live. Run `sleep` one time only, and never for more than 60 seconds. An old folder with a failed transcription has no `meeting.json` too, but its WAV files do not change.

- When there is no current meeting, say so and stop. When the folder has a `meeting.json`, the meeting has ended: use `s1ft meetings show <id>` for the final transcript.
- When the current meeting has no live file, tell the user to turn on Settings › Live. This skill needs it.
- If `s1ft` cannot run, find the meetings folder as the `s1ft` skill says (the file `cli.json`, the output folder of the app, then `~/Documents/s1ft Meetings`) and read the folders directly.
- If the list of folders is empty, follow the rule of the `s1ft` skill for an empty result. Do not guess a folder.

## 3. Choose the window

- Accept a number of minutes from the user, for example "catch me up on the last 10 minutes".
- When the user gives no number, use a window of 5 minutes.
- The window is the last N minutes of the recording time. The recording time is in seconds from the start of the recording.
- Use the time since the app made the live file as the recording time now. You have no clock and `date` is not allowed, so take the current time from the newest `stat -f '%m'` value of `mic.wav` and `system.wav` (a WAV file changes while the app records), and take the creation time of the live file from `stat -f '%B'`. Subtract the second value from the first value:

```bash
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
stat -f '%B %N' "<live file>"
```
- When you cannot get that time, use the largest `end` in the live file as the recording time now.
- When the window starts before the recording, use the whole live file and say so.

## 4. Read the live file

Read `transcript.live.jsonl` with the Read tool, one time. Line 1 is the header. Use only lines that end with a newline. Drop a last piece without a newline: it is a line in progress.

- Use each line that has its `end` in the window.
- `Peers` is all other people together. Never give the name of a person to a `Peers` line.
- A line comes some seconds after the speech, and a local model can fall behind. The newest speech may not be in the file yet.
- When you quote a line, give the `start` time of that line as `mm:ss`.

## 5. Write the recap

The recap has a maximum of five points. Put the most important point first. Do not pad the recap.

- List the questions and the requests in `Peers` lines of the window.
- List the decisions and the action items of the window.
- Give an owner only when the text of a line names the owner. Do not infer an owner from a speaker label.
- When the window has no line, say so and give the `end` of the last line.
- Start with one short line that says the window you used, for example "Last 5 minutes."

Give no advice on how the user should speak. This skill gives the content of the talk only.

## Adapt this skill

Copy this skill, then change these parts to fit you:

- **Window.** Change the default of 5 minutes.
- **Size.** Change the number of points in the recap.
- **Language.** Ask for the recap in your own language.
- **Format.** A list, a table, or one short paragraph.
