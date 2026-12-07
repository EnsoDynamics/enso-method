# Starting and Waiting on a Full Suite Run

Reference for `wall-clock-awareness`. Read it before the first full suite, build or
pipeline run of a session.

A full run is the one command in a session that may take an hour or more, and each tool
treats a command that long differently. Started the wrong way it is cut off part-way, and
a run cut off before its summary is thrown away and paid for again.

**Measured on a real project,** where the suite takes 45 to 110 minutes. Sessions started
it in the foreground at the tool's 30-minute ceiling, were cut off, and started it again.
One session started it in the background with a two-hour limit, then left a second
background command polling the log for the line the run writes when it finishes. The run
was killed at its limit and never wrote that line, so the watcher polled a dead log for
another hour and held the finished session open.

## Start it once

Record the process, put the limit on the command itself, send the output to a file, and
write the exit code as the last line:

```
sh -c 'echo $$ > /tmp/<name>-suite.pid; timeout -k 60 7000 <suite command>; echo "EXIT $?"' > /tmp/<name>-suite.log 2>&1
```

`<name>` is unique to this session, such as its branch or worktree name: several
sessions on one machine share `/tmp`, and a wait that reads another session's pid file
waits on the wrong run. These are POSIX shell commands; in another shell keep the same
four parts: a recorded process, a two-hour limit on the command, output in a file, and
the exit code as the last line. A suite command that contains single quotes goes in a
script file, and the script is what `timeout` runs.

`timeout 7000` is just under two hours, so the command's own limit fires before any
tool's, stops the whole process group, and leaves `EXIT 124` in the log to say so;
`-k 60` kills a runner that ignores the first signal. The inner `sh` is the process the
wait below checks, and it lives exactly as long as the run. `timeout` is GNU coreutils:
present on Linux and CI runners, absent on a stock Mac, where Homebrew's `coreutils`
provides it as `gtimeout`, so run `command -v timeout gtimeout` first and use the one
that is there. Where neither is installed, start the command without it. The tool's limit
below is then the only one, and in a tool with none, stop the run yourself once the waits add up to two hours:
`pkill -P "$(cat /tmp/<name>-suite.pid)"; kill "$(cat /tmp/<name>-suite.pid)"`.

Start that command the way the tool lets a command run for two hours. Nothing else runs
beside it: the background is only how the command gets its time.

| Tool | Start it | What cuts it off otherwise |
|---|---|---|
| Claude Code | The shell tool with `run_in_background: true` and `timeout: 7200000` | A foreground command is capped at ten minutes unless the installation raises it, and is then moved to the background. In an unattended session (`claude -p`, the Agent SDK, CI) a background command is killed after 30 minutes unless the call's `timeout` raises that, to at most two hours. In an interactive session a background command has no limit. |
| Codex | `exec_command`. It returns within 30 seconds with the process still running under a session ID | Nothing. The command's own `timeout` is the only limit. |
| Cursor CLI | A background command. Its output also goes to a terminal file | A foreground command is stopped after about ten minutes, and instructions cannot raise that. |

These limits are as of December 2026. Where the tool's own description of its shell tool
differs, the tool's description wins.

## Wait in the foreground

Block on the run in bounded foreground calls, re-issued until it has ended:

```
i=0; while kill -0 "$(cat /tmp/<name>-suite.pid)" 2>/dev/null && [ $i -lt 54 ]; do sleep 10; i=$((i+1)); done; tail -5 /tmp/<name>-suite.log
```

The call returns when the run's process is gone, however it went, or after nine minutes,
whichever comes first. The loop carries its own deadline because a call that runs into
the tool's ceiling is cut off or moved to the background, where it becomes the watcher
this wait replaces. Nine minutes fits under Claude Code's and Cursor's foreground
ceilings. In Claude Code, give the call `timeout: 600000`: its default is two minutes.
Each re-issued wait is a model request that re-reads the whole conversation, so where
the shell tool's description gives a higher foreground ceiling, wait up to a minute
under it instead (a count of 174 under a thirty-minute ceiling, with the call's
`timeout` at the ceiling).
In Codex, poll the run's own session instead: `write_stdin` with empty input and
`yield_time_ms` at 280000, which returns when the process exits.

Read the last lines of the log after each call:

- **`EXIT 0`:** the run finished green.
- **`EXIT 124`, or `137` about two hours after the start (`-k` had to kill it):** the run
  was cut off at its two-hour limit. A `137` well short of that is a runner killed for
  another reason, such as memory: a run that finished with failures.
- **`EXIT 125`, `126` or `127`, or an error in the log's first lines:** the run never
  started (`timeout` missing, a build error). Fix the cause and start it again.
- **Any other `EXIT` code:** the run finished with failures.
- **No `EXIT` line and the process gone:** something outside killed it. Compare the pid
  file's time (`ls -l`) with `date`. About two hours on, the tool's limit cut it off, the
  same as `EXIT 124`. Well short of that, a shorter tool limit killed it because the
  start did not raise it: start it again, once, the way the table above says.
- **No `EXIT` line and the process still there:** the run is still going. Re-issue the
  same call.

Two things this wait replaces, and why:

- **Ending the turn to be woken when the run finishes.** Only Claude Code reports a
  background command's end, and that report has open defects where it starts no turn.
  Codex and Cursor report nothing. A session that ended its turn on a running suite may
  never come back to it.
- **A second command left in the background to watch the log.** A watcher that waits for
  a line the run writes on finishing cannot see the run die, so it outlives a run that
  was cut off, and holds the session open or wakes it later for nothing. The foreground
  wait above checks the process, so it ends when the run does.

## When it ends

`engineering-principles`, "Which tests to run", says what follows: the failed tests run
alone, never the suite again, and a run cut off at its limit is not started a second
time. The log is the record of how far a cut-off run got. Count the files or tests the
runner reported before it stopped, for the wrap-up.
