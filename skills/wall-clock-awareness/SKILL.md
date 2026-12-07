---
name: wall-clock-awareness
description: Keep the loop that proves the work fast. Tests, builds, CI and waits are run again by every later session, and the person waiting pays for each run. Check what a test, build step or CI job costs when adding or changing it; set up a new suite or pipeline so it stays fast; report what the full run took instead of sensing it; decide what a scheduled wait really blocks; never end the turn on an active CI or deployment wait. Use when adding or changing tests, builds, CI or proof scripts, when setting up a test runner or pipeline, when a full run finishes, when a session is about to wait on CI, a deployment or a scheduled job, or when the user questions elapsed time. About development time, not the application's speed in production. Loaded by engineering-principles and the implementation skills.
user-invocable: true
---

# Wall-Clock Awareness

Everything a session runs to prove the work — tests, builds, CI, proof scripts — is run
again by every later session, and the person waiting pays for each run. This skill keeps
that loop from growing until someone has to ask why it takes hours. It covers development
time only, not how fast the application runs in production.

An agent never feels the clock: a run reads the same to it whether it took ten seconds or
an hour. So nothing here asks a session to notice time passing. Each part starts from an
action the session takes or a duration a tool prints:

- **Adding or changing a test, a fixture, a build step, a CI job or a proof script, or
  running the same dry run or test-environment run again while building.** Follow "What a
  new test or step costs" below.
- **About to start a full suite, build or pipeline run.** Follow "Start the full run once,
  with a two-hour limit" below.
- **A full suite, build or pipeline run finishes.** Follow "Report what the full run took"
  below.
- **About to wait on CI, a deployment or a remote job.** Follow "Waiting on something
  external" below.
- **About to wait for a scheduled run, a soak period, an approval or an aged fixture.**
  Follow "Decide what is actually blocked" below.
- **Setting up a test runner, a build or a pipeline, or the user asks to speed one up.**
  Read [Speeding up slow test suites and builds](references/speeding-up-slow-test-suites-and-builds.md)
  and follow it.

## What a new test or step costs

Whatever a session adds to the loop is run again long after the session ends: a test in
every full-suite run and every CI run, hundreds of times over the life of the codebase, a
CI job on every push. So weigh what a test will cost to run before writing it, and when
two tests would prove the same thing, write the cheaper one:

- **Add to a test that already builds the state.** One more case or assertion there costs
  almost nothing; a new test with setup of its own pays for that setup on every run.
- **Prove a boundary once, at the boundary,** and the other inputs, edge cases and error
  cases of the logic behind it at the lowest level that reaches them.

Cheaper never means weaker evidence: a mock at the boundary a criterion is about is no
test of it. Then, before moving on from one:

1. **Run it alone and read its duration** from the runner's output. No full-suite run is
   needed.
2. **A test that takes seconds needs a reason you can name:** the boundary it proves
   cannot be reached more cheaply. Being no slower than the tests around it is not a
   reason. In a slow suite every new test passes that comparison.
3. **Otherwise make it cheaper, without weakening what it proves.** Setup and teardown
   are the usual cost: build expensive setup once, share it across the tests that only
   read it, and tear it down once. Where each test changes that state, build it once and
   hand each test a cheap copy. Prove logic at the lowest level that reaches it, and
   keep the slow level for the boundary itself. Wait on the condition instead of sleeping
   a fixed time. Start a browser, server or container once per file, not once per test.

The same holds for what the session itself runs repeatedly while building, such as a dry
run or a run against a test environment: read how long one run takes, iterate on the
smallest input that shows the result, and run the whole thing once at the end.

## Start the full run once, with a two-hour limit

A session cannot tell whether a suite takes five minutes or ninety, and each tool cuts a
long command off in its own way. So a full suite, build or pipeline run gets one start
and one limit:

- **Two hours, set on the command itself, with its output sent to a file.** A run started
  with a shorter limit is cut off before its summary: it proves nothing, and the whole
  run is paid for again.
- **Started the way the tool lets a command run that long,** which in most tools is in
  the background. Nothing else runs beside it: the background is only how the command
  gets its two hours.
- **Waited on in the foreground,** in bounded calls re-issued until the run has ended. Do
  not end the turn on a running suite, and do not leave a second command in the
  background to watch it: unlike a CI watch, which ends with its job, a watcher on a log
  outlives a run that was cut off.
- **Not started again when the limit cuts it off.** `engineering-principles`, "Which tests
  to run", says what gates the commit then.

Before the first full run of a session, read
[Starting and waiting on a full suite run](references/starting-and-waiting-on-a-full-suite-run.md)
for the commands and each tool's limits, and follow it.

## Report what the full run took

When the full suite, build or pipeline finishes at the commit gate, read its wall time
from the runner's summary and give it beside the command in the wrap-up. With it, give
what this session's new tests add to every later run, how many and their time run alone,
and name any one that takes more than about ten seconds with the reason it cannot be
cheaper: "full suite green (`pytest`, 14 min); this work adds 9 tests, 31 s;
`test_refresh_survives_restart` takes 12 s because it restarts the real server". The
person then sees what the loop costs in every session and what each session adds to it,
and growth shows long before it hurts.

A run cut off at its limit is reported as cut off, with how far it got and what ran after
it: "full suite cut off at 2 h (`pytest`, 141 of 240 files run); the 3 failures pass
alone, and the 27 files covering this change pass".

A session building a feature keeps its own tests cheap and reports the time. It does not
go on to tune a suite it did not set up: that is separate work the user starts, and the
speeding-up reference is how it is done.

## Waiting on something external

**An active CI, deployment or remote-job wait never ends the turn.** Start a watch in the
background, do work that does not depend on the outcome, then block on a bounded
foreground watch and re-issue it until the job finishes. Never tell the user the chat
will resume on its own. Before the wait begins, read
[Waiting on CI, deploys and remote jobs](references/waiting-on-ci-deploys-and-remote-jobs.md)
for the commands, exit codes and per-tool limits, and follow it.

## Decide what is actually blocked

Before accepting a wait for a scheduled run, a soak period, an approval or an aged
fixture, name the exact result that cannot yet be proved and carry on with the authorized
work that does not need it. Do not wait for an interval only because the normal flow is
scheduled. Read [Deciding what a wait actually blocks](references/deciding-what-a-wait-actually-blocks.md)
and follow it.

## Relationship to other skills

| Skill | Relationship |
|---|---|
| `engineering-principles` | Points here from "Which tests to run" whenever a session adds a test, a build step or a CI job, or sets up a suite or pipeline. |
| `implement-from-requirements` / `implement-from-discovery` / `test-hardening` / `test-audit` | Each points to "What a new test or step costs" at the step where it writes tests. `test-hardening` and `test-audit` start the full run once with its two-hour limit, and report its duration with its command at the commit gate. |
| `implement-from-requirements` / `implement-from-discovery` | Both point here from their pull-request step — opening a PR is where a session is about to wait on CI. |
