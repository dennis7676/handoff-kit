# Handoff Kit

[한국어](README.md)

**Pass your work to a new session or another agent with a clear finish line, not just a summary.**

![Rewriting a handoff so that anyone can check the finish line](docs/overview.svg)

## When to use it

- A conversation with your agent got too long and you must start a new session.
- You want another agent or another computer to finish the work.
- Handed-over tasks pile up because nobody knows whether they are done.

## Get started

1. In a terminal on a computer with Claude Code, run two lines.

<pre>claude plugin marketplace add dennis7676/handoff-kit
claude plugin install handoff-kit@handoff-kit-catalog</pre>

2. Open a new session, type `/handoff-kit:handoff-kit` and say: **"Hand this work over to the next session"**
3. You get one file with the goal, the done criteria and a prompt to paste. In the new session, say "Pick up the waiting handoff". It closes only when every criterion has a result.

A handoff is not a summary of the last conversation. It is a task the next session can close.

## Try it in 30 seconds

You can look before you install. Download the repository and, from its root, run the synthetic example. It takes one made-up handoff from start to finish in a temporary folder and reads nothing else on your computer.

```sh
tool=plugins/handoff-kit/scripts/main.py
python3 "$tool" example
```

<details>
<summary>Show the full example output</summary>

```text
[1] check
Handoff 20260105-1840-rename-exports | waiting
Item | Verdict | Note
Goal | ok | -
Reason | ok | -
Done when | FAIL | line 1: vague words "works well"
Session id | ok | -
Start prompt | ok | -
Not ready. Fix 1 item(s) and check again.

[2] check, after line 1 is rewritten
Handoff 20260105-1840-rename-exports | waiting
Item | Verdict | Note
Goal | ok | -
Reason | ok | -
Done when | ok | -
Session id | ok | -
Start prompt | ok | -
Ready. Paste this into the next session:
  Run `rename.py` on a copy of `exports`, compare the 12 names with `docs/export-plan.md`, then rename the originals.

[3] list, in a later session
Handoff | State | Days | Goal
20260105-1840-rename-exports | waiting | 1 | Name every export file by date so the monthly report can find it.
Waiting 1 | Taken 0 | Closed 0

[4] take
Taken at 2026-01-07T09:10:00+09:00 by example-session-2
Goal: Name every export file by date so the monthly report can find it.
Done when 1: Rename the old files | `python3 rename.py --dry-run` prints 0 files to rename
Done when 2: Keep every file | `ls exports` shows 12 names
Start: Run `rename.py` on a copy of `exports`, compare the 12 names with `docs/export-plan.md`, then rename the originals.

[5] close, before the results are written
Line | Met | Action | Result
1 | NO | Rename the old files | no result
2 | NO | Keep every file | no result
Not closed. 2 of 2 criteria are not met.

[6] close, with a result on every line
Line | Met | Action | Result
1 | yes | Rename the old files | printed 0 at 09:32
2 | yes | Keep every file | 12 names at 09:33
Closed at 2026-01-07T09:45:00+09:00 by example-session-2
```

</details>

In step 1, "the export works well" fails because two readers could judge it differently. In step 5, the handoff stays open because the results are empty.

## Why a summary is not enough

A summary explains what happened. The receiving session needs to know what makes the work finished. If nobody can judge the end, nobody can close the handoff, and it stays on the list. So four items are required.

| Item | What to write | When the tool fails it |
|---|---|---|
| Reason | One sentence on why you hand it over, and a file that backs it up | The sentence or the file is missing. |
| Goal | What the work must achieve | It is empty. |
| Done when | One line per action, with the check and what passing looks like | It uses words like "works well", or has no command, file or value in backticks, or does not say what passing looks like. |
| Session id | The identifier of the session that did the work | It is empty, or says "unknown" with no reason. |

A start prompt for the next session goes with them. "Please continue" fails because it names no target. Put at least one file, command or identifier in backticks.

Never write times and identifiers from memory. The tool stamps the time from the computer's clock and looks the session id up in an environment variable.

In the personal skills this tool is based on, the author has called handoff 484 times and handon, the receiving side, 413 times.

## How to write a done criterion

| Fails | Passes |
|---|---|
| The export works well | `python3 rename.py --dry-run` prints 0 files to rename |
| Tests are added as needed | `python3 -m unittest` exits 0 |
| The guide is cleaned up | `docs/guide.md` has a section named "Install" |

Write one action per line, in this form.

```text
- [ ] Rename the old files | check: `ls exports` shows 12 names | result:
```

## Install

The quickest way is the two lines in [Get started](#get-started). Below is how to use a downloaded copy.

Clone or unzip the project on macOS or Linux. Use Python 3.9 or newer. No additional packages are required. Other coding agents can run the same commands.

For Claude Code, run these commands from the project root.

```sh
claude plugin marketplace add .
claude plugin install handoff-kit@handoff-kit-catalog
```

In a new session, enter `/handoff-kit:handoff-kit` and ask it to hand this work to the next session, or to pick up a waiting handoff. Disable it from the plugins menu at any time.

## Set up your folder

1. Create a folder for your handoffs and choose it. The folder must exist.

```sh
mkdir -p "$HOME/handoffs"
python3 "$tool" setup --directory "$HOME/handoffs"
python3 "$tool" config
```

2. The first setup creates `~/.config/handoff-kit/config.json`. If set, XDG_CONFIG_HOME replaces the configuration base. See the [sample](config.example.json).

## Hand work over

1. Create a handoff. The file name starts with the time. An existing file is never replaced.

```sh
python3 "$tool" new --name rename-exports --title "Rename the export files"
```

2. Fill every section of the Markdown file. The comments in each section say what to write.
3. Judge it. The exit code is 1 when an item fails. When it is ready, the tool prints the start prompt to paste into the next session.

```sh
python3 "$tool" check --name rename-exports
```

## Pick work up

1. See what is waiting. Every handoff that is not closed is shown, however old it is.

```sh
python3 "$tool" list
```

2. Take one. The tool prints the goal, the done criteria and the start prompt. It stops if another session already took it.

```sh
python3 "$tool" take --name rename-exports
```

3. Before you start, confirm that the files and commits named in the handoff exist on this computer. The handoff file arriving does not mean the work arrived.
4. Run the check on every criterion, change its box to `[x]`, and write what you observed after "result:".
5. Close it. If a box or a result is missing, the handoff stays open and the exit code is 1.

```sh
python3 "$tool" close --name rename-exports
python3 "$tool" list --all
```

If two handoffs share a short name, use the full name shown by list.

## What the tool changes

- new creates one file.
- take and close append one line to the end of that file. Lines already written are never changed or removed.
- It runs no git commands and edits no task list or other record.
- To undo a take, delete the last line of the Log section yourself. To remove a handoff, delete the file yourself.

## Settings

The folder is chosen from the `--directory` argument, the `HANDOFF_KIT_DIRECTORY` environment variable, your configuration, then the default. The first setup saves the folder. Edit the configuration file to change it later.

| Key | Default | Use |
|---|---|---|
| version | 1 | Identifies the configuration format. |
| directory | handoffs under your home folder | Where handoffs are stored. |
| language | en | Section titles and hints of new files, en or ko. You can also pass `--lang ko`. |
| session_env | CLAUDE_CODE_SESSION_ID | List of environment variables that may hold the session id. The first one with a value is used. |

## Update

With Git, run `git pull --ff-only`. With a ZIP, unpack the new release into a new folder. For the plugin, refresh the marketplace and update. Your configuration and handoffs stay outside the project. New keys are filled from defaults at run time. Existing files are not rewritten.

## Questions

**Does the tool verify that a result is true?** No. It judges the form of the criteria and whether a result is written. Whoever runs the check again decides if the result is right. It also cannot tell that the receiver edited a criterion.

**How do I record the session id of another coding agent?** Add the environment variable that agent provides to session_env. If it has none, look the id up and pass it with `--session`.

**Can I hand work to another computer?** Yes, if both computers share the chosen folder. The lock that stops two sessions from taking the same handoff works on one computer only. On a shared folder, run list again after you take one.

**Can I write a password or an access key in it?** No. Write where it is kept or the name of the environment variable.

## Troubleshooting

- "vague words" means the phrase should become a command, a file or a value. Text inside backticks is not judged.
- "no check" means the line is not in the expected form. It needs both "| check:" and "| result:".
- "Keep the Log section last" means another section follows Log. Move Log to the end.
- If a file is missing from the list, check its name. Only names in the form the tool creates are shown.
- "No folder is set yet" means setup has not run. Follow "Set up your folder" first.
- "Folder not found" means the folder does not exist. Create it or choose another one. In a new terminal, set the tool variable from the example again.

## Related documents

See the [changelog](CHANGELOG.md), [contributing](CONTRIBUTING.md) and [security](SECURITY.md). Released under the [MIT](LICENSE) license.
