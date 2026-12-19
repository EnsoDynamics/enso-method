# The PRD refinement's round cap ends the run instead of pausing it (decision record, 2026-12-09)

Maintainer notes for the Round cap parameter, "Stop at the round cap" and "A stopped run" in Phase 4 of `skills/autonomous-prd-refinement/SKILL.md`, and the `PRD refinement stopped` wording in `skills/using-the-enso-method/SKILL.md`. **This file is deliberately outside every skill directory and nothing in a `SKILL.md` links to it**, so it never loads into a running session. Read it before raising the cap, or before making the run wait for a person at the cap again. It revises the round-cap decisions in `autonomous-prd-refinement-decision-2026-10-12.md` and `readable-prds-under-review-rounds-decision-2026-10-12.md`.

## The problem

At its cap of 12 rounds the run paused, kept its state file and waited for the user to raise the cap or say stop. When a tool runs the requirements stages one after another with nobody watching, that pause holds everything after it: the technical design does not start until someone notices, often hours later. Telling the session that nobody can answer questions did not help, because the skill's own rule said the user decides.

The pause was also a common ending, not a rare one. Of 18 runs on hand, two reached the cap and two more finished at rounds 11 and 12.

## What the rounds find

Findings fixed per round, averaged over the runs whose round lines were on hand (11 runs at round 1, falling to two or three by round 10):

| Round | High | Medium | Low |
|---|---|---|---|
| 1 | 0.4 | 7.9 | 11.8 |
| 2 | 0 | 2.2 | 6.4 |
| 3 | 0 | 1.6 | 4.6 |
| 4 to 11 | 0 | 0.5 to 1.0, one round at 2.0 | 3.5 to 5.3 |

After about round 4 the rate is flat: roughly one Medium and four or five Lows a round, most of them in text an earlier round's fixes wrote. About 40% of those later rounds fix no Medium or High, and the run finishes only when a delta round and then a full round both do. So whether a long run ends at round 7 or reaches the cap is largely chance, and each round past the cap would buy about one more Medium.

## Options considered

1. **Raise the cap.** Rejected: the figures above. More rounds cost hours and change little.
2. **Two behaviors: pause when a person runs the skill, end when a tool does, the tool passing an instruction or a cap.** Rejected: two paths to keep correct, a setting nobody wants to choose, and the pause was not earning its place for a person either. Both times a cap was raised by hand, the extra rounds ended the same way, with a Medium just fixed and not reviewed again.
3. **Lower the cap.** Rejected for now: two runs finished properly at rounds 11 and 12.
4. **Change what a round does, such as leaving Lows unfixed in later rounds.** Not done. It may be why the rate stays flat, since every Low fix is new text for the next reviewer, but the evidence is not strong enough to change the loop.
5. **Chosen:** the cap ends the run as a stopped run, the path the skill already had for a user who says stop.

## Decisions and why

- **At the cap the run commits as `PRD refinement stopped` and deletes its state file, without asking.** That is what "stop" already did. `using-the-enso-method` already reads that commit as a finished PRD refinement, so the next stage starts with no change to any tool that runs the stages.
- **It still never ends silently.** The report and the commit body list the last round's Mediums and Highs that were fixed and not reviewed again, and the areas that kept producing findings.
- **The unreviewed fixes are an accepted cost.** Usually one Medium. The user's review comes next, and `autonomous-design-refinement` later reads the PRD again beside the design.
- **The cap stays at 12,** and a user can still set another number when starting a run.
- **More rounds after a cap stop need no special path.** Running the skill again starts a fresh run on the refined PRD.
- **The other pauses stay:** a blocking question, a passage that cannot be settled from the sources, missing access, a failed sub-agent, a session limit. Each waits on something only a person can supply.
- **`autonomous-design-refinement` is unchanged.** Its maximum of 8 passes already ends the run with a commit and a `Maximum passes reached` status. Of 14 runs on hand, none went past 7.

## Revised 2026-12-18: delta rounds report and fix Highs and Mediums only

Option 4 above is now done in part. A delta round's reviewer reports only Highs and Mediums, and a delta round that finds none launches no writer. Full rounds still report and fix every Low, and every run still ends on a full round, so a Low left out of a delta round is read again fresh.

The evidence that was missing on 2026-12-09 came from tracing 13 runs through their sub-agents' reports:

- **Most of what delta rounds fixed was Lows.** About five Lows to each Medium, and about 20 delta rounds found nothing above Low and still ran a writer.
- **Lows were not cheap.** In the longest run a writer with only Lows to fix took 5 minutes, about half of a delta round's usual fix step.
- **Low fixes added whole rounds.** That run's reviewers named the fix behind each new Medium. Of 16 found in delta rounds, 10 came from a Medium's fix, 3 from a Low's, 1 from both and 2 from fixes to notes on the assumptions register. Two rounds had no Medium but the one a Low's fix caused.

The same figures answer the guess in option 4: Low fixes are not the main reason the rate stays flat. Most new Mediums come from the fix to an earlier Medium. This change saves the time spent on Lows and the rounds their fixes add; it does not make a long run converge.

Not changed: the stopping rule, the round cap of 12, the research pass before each full round, and reviewers at high effort. `deliverable-review`'s "Delta Rounds" is not edited; the narrowing is an instruction this skill gives its delta reviewer. It revises "Lows are fixed every round" in `autonomous-prd-refinement-decision-2026-10-12.md`.
