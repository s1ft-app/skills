---
name: live-grammar
description: Use when the user is in a meeting that goes on now and wants to see grammar errors in their own English lines. Follows the live transcript in a loop and shows a short correction for a Me line, with a reason, when the transcript shows an error.
compatibility: Needs the s1ft macOS app (S1ft.app) 1.4.0 or later, the live transcript turned on in Settings › Live, and a meeting that is recording now.
allowed-tools: Bash(s1ft:*) Read Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*)
metadata:
  s1ft-uses: "transcript,live"
---

# Live grammar

Follow the meeting that the user is in now. When the transcript shows a grammar error in a line of the user, give a short correction that the user can read. The user decides what to do with it.

## 1. Check the rules of this skill

- Use the `s1ft` skill for data access and for the format of the live file. Do not repeat its setup here.
- Run `s1ft --version`; when it is lower than 1.4.0, stop and tell the user to update S1ft.
- Do not create, change or delete a file. Give each correction in the reply of the agent only.
- Do not send, post or speak a correction. The user does that.
- Do not turn on the live transcript and do not change a setting of the app.
- In a folder without `meeting.json`, open no file other than the live file.
- Read only the change times of `mic.wav` and `system.wav`, and do not open them.
- Use only a shell command and a file read. Each shell command must end in 60 seconds or less. Do not run `tail -f`.
- Do not use a background task or a subagent.
- Do not judge the delivery of the user, and do not comment on the delivery of another speaker.

## 2. Find the current meeting

Get the meetings folder with `s1ft config dir`. List the folders with their change times, then read the change times of the WAV files of the best folder.

```bash
s1ft config dir
stat -f '%m %N' "<meetings dir>"/*/
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
sleep 5
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
```

The current meeting is the newest folder that has `transcript.live.jsonl` and no `meeting.json`. That folder must also have a `mic.wav` or a `system.wav` that changed in the last 60 seconds. You have no clock, so do not use `date`. Read the change time twice with `stat -f '%m'`, as in the commands above, with `sleep 5` between the two reads. A WAV file whose change time is different in the second read is live. An old folder with a failed transcription has no `meeting.json` too, but its WAV files do not change.

- When there is no current meeting, say so and stop. When the folder has a `meeting.json`, the meeting has ended: stop, and use `s1ft meetings show <id>` only if the user asks for the final transcript. Do not check the lines again after the meeting.
- When the current meeting has no live file, tell the user to turn on Settings › Live. This skill needs it.
- If `s1ft` cannot run, find the meetings folder as the `s1ft` skill says (the file `cli.json`, the output folder of the app, then `~/Documents/s1ft Meetings`) and read the folders directly.
- If the list of folders is empty, follow the rule of the `s1ft` skill for an empty result. Do not guess a folder.
- Follow one folder only. Do not go on to the next meeting.

## 3. Follow the meeting in a loop

At the start, tell the user these facts one time:

- You follow the meeting and show a correction for a `Me` line when the transcript shows an error.
- The live engine can add, drop or correct words, so a correction can be wrong.
- A line with no correction does not prove correct speech.

Then run this loop. Each pass is one batch.

1. Run one wait command. It waits 30 seconds and prints the lines from the next line on. Line 1 is the header, so the line with `seq` N is line N + 1.

```bash
sleep 30; tail -n +<next line> "<live file>"
```

2. Use only lines that end with a newline. Drop a last piece without a newline: it is a line in progress. Read it again in the next batch, from the same line number.
3. Keep the last `seq` that you used and read only the lines after it. Ignore a line with a `seq` that you used before.
4. Look at the new `Me` lines (section 4). Write a correction for a line that qualifies (section 5).
5. Give no text for a batch that gives no result. The user reads the agent during the call.
6. Read the change times of the WAV files, and compare them with the change times of the last batch.

```bash
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
```

7. Go to step 1.

A line comes some seconds after the speech, and a local model can fall behind.

When the live file gets no new line for 10 minutes, tell the user one time: an engine failure stops the lines.

### When to stop

Stop in each of these cases, and tell the user the reason:

- Stop when `meeting.json` exists in the folder. The meeting has ended. Do not check the lines again after the meeting.
- Stop when the folder or the live file is not at its path. The folder can get a new name before `meeting.json` exists. Do not look for it.
- Stop when no WAV file of the folder changed in the last 60 seconds. Before you stop, wait 20 seconds and read one last batch, because the last line can come after the audio stops.
- Stop when the user tells you to stop.

## 4. Choose the lines

- Look only at the `Me` lines. Never look at a `Peers` line, and never give the name of a person to a `Peers` line.
- Look only at lines in English. Skip a line in another language.
- Give no correction for a line of fewer than four words.
- Skip a line that shows a recognition error, for example a word that does not fit the topic of the meeting.
- Do not give a level for the English of the user. Do not give a score or a count of errors.

## 5. Write the correction

Give a maximum of one correction for each line. Write the correction in this form:

> `mm:ss` The transcript shows "the line as in the transcript" -> "the corrected sentence" fits better (reason; the engine may be the cause)

- Each correction quotes the line with its `start` time as `mm:ss`.
- Each correction gives the corrected sentence.
- Each correction gives a reason of a maximum of 12 words.
- Start each correction with "The transcript shows". Never write "you said", because the transcript is not the speech.
- Do not state with certainty that the user made an error. Use "fits better" or "may". Keep the engine caveat inside the reason of 12 words.

Example:

> `02:14` The transcript shows "She don't agree with the plan" -> "She doesn't agree with the plan" (subject and verb agree; the engine may be the cause)

During the meeting, give no correction of these five types, because the live engine often makes them:

- A missing or extra article.
- A missing plural or past-tense suffix.
- Two words that sound the same (their/there).
- A wrong, missing or extra word at the start or end of a line.
- Punctuation at the end of a line.

When a line has no error, give no text. Do not say that the line is good.

## Adapt this skill

Copy this skill, then change these parts to fit you:

- **Language.** In section 5, add the line "Write each correction in <your first language>." To follow other languages, change the rule "Look only at lines in English" in section 4.
- **Length.** Change the minimum of four words or the maximum of 12 words for a reason.
- **Error types.** Add a type to the skip list freely. Remove a type only if you accept that the live engine often makes it, so a correction can be false.
- **Wait.** Change the 30 seconds of the wait command. Keep it at 60 seconds or less.
