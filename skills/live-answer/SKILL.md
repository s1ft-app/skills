---
name: live-answer
description: Use when the user is in a meeting that goes on now and wants draft answers to the questions that other people ask. Follows the live transcript in a loop and writes a short draft for each question, with a source for each fact.
compatibility: Needs the s1ft macOS app (S1ft.app) 1.4.0 or later, the live transcript turned on in Settings › Live, and a meeting that is recording now.
allowed-tools: Bash(s1ft:*) Read Bash(ls:*) Bash(stat:*) Bash(sleep:*) Bash(tail:*)
metadata:
  s1ft-uses: "transcript,live"
---

# Live answer

Follow the meeting that the user is in now. When other people ask a question, give the user a short draft answer that the user can read and say. The user decides what to say.

## 1. Check the rules of this skill

- Use the `s1ft` skill for data access and for the format of the live file. Do not repeat its setup here.
- Run `s1ft --version`; when it is lower than 1.4.0, stop and tell the user to update S1ft.
- Do not create, change or delete a file. Give each draft in the reply of the agent only.
- Do not send, post or speak a draft. The user does that.
- Do not turn on the live transcript and do not change a setting of the app.
- In a folder without `meeting.json`, open no file other than the live file.
- Read only the change times of `mic.wav` and `system.wav`, and do not open them.
- Use only a shell command and a file read. Each shell command must end in 60 seconds or less. Do not run `tail -f`.
- Do not use a background task or a subagent.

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

- When there is no current meeting, say so and stop. When the folder has a `meeting.json`, the meeting has ended: use `s1ft meetings show <id>` for the final transcript.
- When the current meeting has no live file, tell the user to turn on Settings › Live. This skill needs it.
- If `s1ft` cannot run, find the meetings folder as the `s1ft` skill says (the file `cli.json`, the output folder of the app, then `~/Documents/s1ft Meetings`) and read the folders directly.
- If the list of folders is empty, follow the rule of the `s1ft` skill for an empty result. Do not guess a folder.
- Follow one folder only. Do not go on to the next meeting.

## 3. Follow the meeting in a loop

Tell the user one time that you follow the meeting and that you will give a draft for each question. Then run this loop. Each pass is one batch.

1. Run one wait command. It waits 30 seconds and prints the lines from the next line on. Line 1 is the header, so the line with `seq` N is line N + 1.

```bash
sleep 30; tail -n +<next line> "<live file>"
```

2. Use only lines that end with a newline. Drop a last piece without a newline: it is a line in progress. Read it again in the next batch, from the same line number.
3. Keep the last `seq` that you used and read only the lines after it. Ignore a line with a `seq` that you used before.
4. Look for questions in the new lines (section 4). Write a draft for each (section 5).
5. Give no text for a batch that gives no result. The user reads the agent during the call.
6. Read the change times of the WAV files, and compare them with the change times of the last batch.

```bash
stat -f '%m %N' "<meeting folder>"/mic.wav "<meeting folder>"/system.wav
```

7. Go to step 1.

A line comes some seconds after the speech, and a local model can fall behind. A question can come some seconds after it was said.

### When to stop

Stop in each of these cases, and tell the user the reason:

- Stop when `meeting.json` exists in the folder. The meeting has ended. Use `s1ft meetings show <id>` for the final transcript.
- Stop when the folder or the live file is not at its path. The folder can get a new name before `meeting.json` exists. Do not look for it.
- Stop when no WAV file of the folder changed in the last 60 seconds. Before you stop, wait 20 seconds and read one last batch, because the last line can come after the audio stops.
- Stop when the user tells you to stop.

When the live file gets no new line for 10 minutes, tell the user one time: an engine failure stops the lines.

## 4. Find the questions

- `Peers` is all other people together. Never give the name of a person to a `Peers` line.
- Make a draft only for a question in a `Peers` line. Do not make a draft for a line of the user, or for a statement.
- Take a `Peers` line as a question when it ends with "?" or has a question form, for example "Can you share the numbers" or "What is the plan".
- Use the lines before a question as the context of that question. Read at least the five lines before it. A short question such as "And the second one?" has a meaning only with its context.
- Do not make a second draft for a question that has a draft already.

## 5. Write the draft

Before each draft, quote the question with its `start` time as `mm:ss`. Then give the draft. When you quote a line, give the `start` time of that line.

- A draft has a maximum of three sentences. Write it in the words that the user can say.
- Get facts only from the work folder of the agent and from earlier s1ft meetings. Do not use any other source, and do not make up a fact.
- Find earlier meetings with `s1ft meetings search`, then read the transcript of a result with `s1ft meetings show <id>`.
- Each fact gives its source: a file path, or a meeting date and a `start` time.
- Do not give a fact without a source.
- When you find no source, say in the draft that you found no source. Then suggest that the user ask for time or say that they will answer later.

Give no advice on how the user should speak. This skill gives the content of the answer only.

## Adapt this skill

Copy this skill, then change these parts to fit you:

- **Folders and files.** Name the folders and the files that the skill reads for facts, for example `~/notes/project-x/` or `FAQ.md`. Write each name in the section "Write the draft". Without a name, the skill reads the work folder of the agent.
- **Length.** Change the maximum of three sentences.
- **Language.** Ask for the drafts in your own language.
- **Wait.** Change the 30 seconds of the wait command. Keep it at 60 seconds or less.
