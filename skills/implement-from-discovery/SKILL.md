---
name: implement-from-discovery
description: Implement a fix or improvement identified during research, investigation, or development, or raised in a bug report — not from a PRD authored ahead of time. Verifies alignment with the affected component's PRD/Technical Design, applies the technical-vs-business confidence gate, records the change in the requirements before any code (nothing, an amendment, or a change PRD it writes itself, decided by the skill and never handed back), then implements, tests, commits, runs the refactor pass, and pushes a feature branch.
user-invocable: true
---

# Implement From Discovery

For implementing changes whose source is something you *discovered* — a bug found mid-investigation, a gap noticed while reading code, a fix identified during a research session — rather than a PRD authored ahead of time.

This is the lighter sibling of `implement-from-requirements` (PRD-triggered). It applies the same alignment-checking and technical-vs-business confidence gate that the framework uses everywhere, without its procedural overhead.

For the framework this whole session runs under — which document carries what, the confidence thresholds, the assumptions philosophy and the session discipline — see the `implementation-lifecycle` skill. **Read that first if it isn't already loaded**, and reload it if the session drifts. A user invoking this skill should never need to name another one.

---

## When to Use

Use this skill when:

- You're already mid-investigation in this conversation and have identified a fix you want to implement now
- A bug report or improvement request has come in for a service (a scheduled sync job, a notification service, internal APIs, internal tools, long-lived services, etc.) and you want to go from "I see the problem" to "fix is committed"
- A self-discovered improvement to existing code that you want to make right now — the user's invocation is the lineage when nothing else names it (Phase 2); the session does not invoke it on its own for a fix that serves nothing named
- The change alters how existing software behaves, at any size. Phase 4 decides how it is recorded in the requirements; a change too big for one session is written up there and handed to `implement-from-requirements`, never handed back to the user

**Use a different skill when:**

- The trigger is a fresh PRD the user authored — use `implement-from-requirements`
- The user is describing something new to build rather than a change to existing behavior — start at `prd-writing-standards`, or `initiative-breakdown` when it is bigger than one PRD. This skill never splits work into phases itself: a change that needs phases is written up in Phase 4 and built by `implement-from-requirements`, which hands off to `phase-split`.
- You haven't actually identified the fix yet, only the symptom — keep investigating first; this skill assumes you have a proposed change in mind

---

## Core Idea

The framework's substance is the same as everywhere else: read the affected component's docs, verify alignment, apply the technical-vs-business gate, record any changed intent, implement, test, commit. What this skill adds is the *trigger shape* — the source of the requirement is research findings sitting in the conversation, not a document authored upstream.

That changes a few things in practice:

- **There's usually no separate PRD for the change** — the PRD that's relevant is the one for the *component you're modifying*. Confirm its current owning criteria already express the intended behavior, or amend them before implementing. The discovery is a delta against an existing component's intended behavior; Phase 4 decides when that delta is too big to amend, or has no owner, and gets a change PRD of its own.
- **The commit message has to carry the discovery → fix linkage** — the conversation is ephemeral, but the commit message is the durable record of what was found and what was done.
- **The technical-vs-business gate is the most load-bearing step** — because there's no PRD authoring step where the question would have surfaced, this skill is where you decide whether the change is something you can just make or something that needs an assumption + stakeholder validation.

**Invoking this skill ends discovery mode.** "Implement from discovery" means the discovery already happened — the session now converges on the one identified change: implement, test, commit. New findings that surface while implementing go through the Materiality Gate and disposition rule (`implementation-lifecycle`): they become work only if they make *this* change incorrect or unsafe; an item a later phase's criteria need is carried forward into that phase's document; everything else is dismissed silently. Findings do not widen this session's diff, and they do not chain into further discovery — one discovery producing an implementation that produces more discoveries is the non-convergent loop this boundary exists to prevent.

This skill also runs under the No Loose Ends session discipline (`implementation-lifecycle`, "Session Discipline: No Loose Ends") — **read that skill first if it isn't already loaded.** The gist: run every finding through the Materiality Gate first — most are observations to dismiss silently, not work; disposition the loose ends that survive (deal with them now, or file them into the document a later build will load) instead of reporting them as FYIs; never stop to ask a question when you're ≥90% confident what the user's answer would be; never end a turn announcing work you could do right now; and apply the continuation test — dispositioned items the work's natural continuation will handle appear only as counts in a one-line disposition ledger, so the response names only the four stops (a critical finding, a blocker, an action only a person can take, a business question with no answer above 20%).

---

## Steps the User Can Skip

Three steps can be left out at the user's request: deliverable review (Phase 6), test hardening (Phase 7) and the refactor pass (Phase 8, item 3). **When nothing the user has said asks to skip one, run all three.** Nothing else turns a step off: not a fix that looks small or is mostly UI, not a sense that time is short, not a step that seems unneeded.

The request is in ordinary words, in the prompt that started this chat or in the chat itself ("skip test hardening," "no refactor pass"). Honor any wording that plainly names one of the three, and never ask for a set phrase. Wording that names none of them skips nothing. When the words could mean one of the three or something else ("skip the tests"), take the meaning you are at least 90% sure the user intends and say in one line how you read it; below that, run the step. The fix, its tests (Phase 5), the full suite run before the commit and the commit itself always run, apart from what the user's instructions already say about committing and pushing (`pre-commit-validation`, "Who Commits"). The request covers this session only and is not carried into a continuation prompt.

**When test hardening is skipped,** Phase 7 does not run, but the full suite still gates the commit: load `test-hardening` and run its Step 4 alone, failure triage included, then report the run as its Step 5 item 2 does.

**Record each skip, so nobody reads the step as done and no later session runs it to make up for it.** Where the step would have run, say so in one line. The wrap-up names it as skipped (Phase 8, item 4), and the body of the commit that holds the fix's code carries one line naming every skipped step: `Skipped at the user's request: test hardening, refactor pass`.

---

## Process

### Phase 1: Locate the Affected Component's Docs

Identify what you're changing. For each affected component, find:

- **PRD** — typically `docs/prds/{feature}/{feature}-prd.md` or `docs/changes/{feature}/{feature}-prd.md` (identical layout), including a change PRD an earlier session wrote for this area of behavior (Phase 4)
- **Technical Design** — `technical-design.md` in that same directory
- **Assumptions** — `assumptions.md` in that same directory, if one exists

A criterion in those docs may carry a `Superseded by:` line pointing into a later PRD or change directory. Follow the chain to its end: the criterion there owns the behavior now, and it is what the fix is checked against and what an amendment edits (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion"). A superseded criterion records what was built then, not what the system should do now.

If no PRD/TD exists for the component, that's significant — the component may be older code that predates the PRD framework. Surface this to the user. Don't fabricate docs you don't have, but acknowledge the alignment-check is degraded and proceed with whatever architectural intent you can glean from the code itself, README, or comments. Phase 4 still decides how the change is recorded: a plain bug or a technical change needs nothing written, and a business-rule change gets a change PRD.

You also need the **bigger picture** of the service you're touching, not just the one component's docs — a discovery is a delta against the whole system, so you need to know what else your change could affect. If the service has a **service/product overview or a substantive README**, read it; that's often a better single source of overall context than any one PRD. If the service has accumulated **several PRDs and no overview**, don't read them all — read the founding/earliest (it usually frames the service's purpose and architecture, where later ones are narrow increments) and skim the rest's titles, unless a later PRD is clearly the current source of truth, and follow any `Superseded by:` lines you meet. If there's no orienting context at all, flag it to the user — and treat it as a sign the service should grow a short overview (a methodology gap), not a reason to silently press on.

Read these docs before implementing. Skim is not enough. The whole point of this phase is loading the design intent into your head so you can compare it to the proposed change.

Before the first edit in each repo, write this session's marker START (`engineering-principles`, "Session Markers").

**Preflight external access before going further.** Users often start this skill and walk away. A session that first discovers an expired credential at its first live test has spent that time stalled on a question nobody is there to answer. Credentials that worked during the investigation earlier in the chat may have expired since, and the tests may need ones the investigation never used — so check now, while the user is most likely still at the keyboard:

1. **List every external dependency the fix and its tests will touch** — AWS profiles, Google Cloud / BigQuery, GitHub (`gh`), third-party APIs, vendor platforms, databases, whatever the live tests read.
2. **Make one cheap read-only call per dependency, in parallel, against the environment the work will actually use** — e.g. `aws sts get-caller-identity --profile <the profile the tests use>`, `gcloud auth application-default print-access-token` (what client libraries use, not just `gcloud auth list`), `bq ls --project_id=<project>`, `gh auth status`, `SELECT 1` against the database. Where cheap, prove the credential reaches the specific resource (list the bucket, the dataset), not only that it exists.
3. **Fix what you can yourself** — run `aws sso login --profile <profile>` or the equivalent re-auth rather than asking the user to.
4. **If anything still fails, stop now** with a one-line ask naming the dependency and the exact command to fix it — before implementing, not after.

If a call fails on authentication mid-run anyway, re-authenticate and retry — it's an expired token, not a code failure.

### Phase 2: Verify the Change Aligns with PRD/TD

**First, state the lineage — and stop if it cannot be stated.** Open the response with one line naming what this fix serves, in full titles (`continuation-prompt`, "The lineage gate"): the component by its PRD's H1 title (or the component's name with "no PRD" when Phase 1 found none), and the thing that makes this fix work rather than an observation — the acceptance criterion of a named phase it unblocks (`AC-DLV-04 of Phase 2a1 — Delivery receipts from the SMS provider, Order Notifications`), the ticket id of an issue someone raised, the incident, or the outside report that raised it. The gate turns on that second part, not on a PRD existing. When the prompt that opened this chat already carried an `In service of:` block, the line agrees with it — including the honest `no lineage found` form, which is echoed, not re-litigated.

Two ways this skill gets invoked, and the gate treats them differently. **The user pointing it at a fix they have seen** — in this chat or by a prompt they wrote — is the explicit ask: build it, and when nothing named fills the line it reads `no lineage found; built at the user's direction`, in the response and in the commit message. **The session reaching for it on its own initiative, or a handoff prompt reaching for it** — the fix was found here, unblocks nothing named, was reported by no one, broke nothing in production — is a discovery being promoted into work by being given a skill invocation. That is the chain this skill's "no chaining" rule exists to stop, caught one step earlier: do not implement it, and do not open a ticket for it in any tracker so that it has an id to route back here under. It goes through the Materiality Gate and the disposition rule like any other discovery: it is dismissed silently, unless a criterion of a later phase needs it, in which case it is carried forward into that phase's document. What is never written is a purpose invented to fill the line.

Then confirm the proposed change is consistent with the docs' stated intent.

Three cases:

| Case | Meaning | Action |
|------|---------|--------|
| **Docs right, code wrong** | The PRD/TD describes the intended behavior; the code doesn't do it; the discovery is a gap-closing fix | Implement the fix. This is the most common case. When the code does something else instead, rather than failing, apply the check below first. |
| **Code right, docs wrong** | The code is correct but the PRD/TD has drifted out of date | Update the docs first, including any mockup that shows the old behavior, then the code is already correct. |
| **Docs silent, new behavior** | The PRD/TD doesn't address this case at all; the discovery is proposing new behavior | Apply the technical-vs-business gate (Phase 3), then write the intended behavior before implementing (Phase 4). New behavior often needs an assumption. |

If the change *contradicts* the PRD/TD's stated intent (not just fills a gap), resolve it as a Doc Divergence (the rule is in `implement-from-requirements`; the philosophy in `implementation-lifecycle`) — a decide-and-proceed, not a session stop: below 95% business confidence, an assumption entry and the build continues on it (it stops only when the best answer is below 20% after significant investigation); where a stakeholder had personally ruled, it is a reopening at any confidence. Don't silently implement something the docs explicitly say shouldn't happen.

**Before amending a criterion, run the conflict check for it, both ways; before changing code to match a criterion the code consistently contradicts ("docs right, code wrong" where the code does something else instead), apply the shipped-behavior rule** (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion"): a later PRD may own the behavior, and shipped behavior someone could have chosen is kept, even with no requirements behind it, unless the user or the ticket this fix serves asks to change it. A plain bug, a malfunction nobody would choose, needs no check. Other PRDs or change directories may define the same behavior, and a repo whose PRDs predate `Superseded by:` lines has no pointers to follow. If a later-built document already defines the behavior, it is the owner: check the fix against it, amend it rather than the earlier one, and add the missing pointer pair (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion", says how to tell which was built later). When the amendment intentionally changes another document's criterion, it gets a `Replaces:` line and that criterion a `Superseded by:` line (or the partial forms), with the matching lines on any design section it changes, all in this fix's commit (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion"). An unintended conflict is resolved as a contradiction, as above.

### Phase 3: Apply the Technical-vs-Business Gate

This is the most important step. Categorize the change:

**Technical change** — implementation detail. Architecture, naming, integration shape, error handling, idempotency, retry, caching, logging, refactoring. The PRD/TD's intent is met regardless of which technical answer you pick. A non-engineer business stakeholder couldn't meaningfully validate the choice.

→ **At ≥95% confidence:** just do it. No assumption needed. Commit message is the audit trail.
→ **Below 95% confidence:** investigate to raise confidence (read code, query the database, test the API, check existing patterns). If still under 95%, proceed with your best answer, at whatever confidence it has. Mention in the commit message *why* you chose this approach if the reasoning isn't obvious.
→ **A technical question never stops the session to ask.** A fact investigation could not reach is a technical assumption naming what blocks it; when the fix cannot proceed at all without access the session cannot obtain, that is a blocker (`implementation-lifecycle`, "The Only Four Stops").

**Business-logic change** — affects what the system *does*, what users experience in a way a stakeholder would have a preference about, what business rule applies, what a stakeholder would consider correct. A business-logic question **cannot be self-confirmed** — no amount of investigation tells you what the business intends, which is exactly why the assumption mechanism exists for these and rarely for technical ones.

→ **At ≥95% confidence:** proceed. No assumption entry and no stakeholder FYI (`implementation-lifecycle`, Confidence Thresholds); the commit message records the choice.

→ **Below 95% confidence, at any level:** write an assumption using the `assumptions-document-writing` skill and proceed. The assumption is for asynchronous stakeholder validation — it's a green light, not a hold.
→ **Best answer below 20% after significant investigation:** stop and ask the user, naming that best answer, its confidence and what would decide it.

Whatever the confidence, a decision that still needs a stakeholder's answer belongs in the **assumptions document** and nowhere else. Do not disposition it onto a review page, report or dashboard — that is disclosure, not filing, and it does not get answered (see `implementation-lifecycle`, "A Decision Needs an Assumption Entry, Always"). Recording it on such a surface in addition is fine.

Rule of thumb: *if it is about what we want and why, it's business. If it takes the intent as given and asks how to deliver it or check it, it's technical* (`assumptions-document-writing`, "Sort Every Entry by What Would Settle It").

The most common mistake is over-classifying things as business — writing assumption docs for purely technical decisions (library choice, file layout, formatting), or for visible behavior the business would have no preference about. Don't do that: a build choice is recorded in the Technical Design. Business assumptions are for things stakeholders can meaningfully validate; a fact investigation could not reach, with the blocker named, is a technical assumption in the register's Technical Assumptions section (`assumptions-document-writing`, "Sort Every Entry by What Would Settle It").

The reverse mistake is also real: classifying a business decision as technical and just changing it. That erodes the validation process. When in doubt, run it through that sort's list of how an entry fails to be a business question: one that survives the list is business.

### Phase 4: Record the Change, Then Implement

**Before changing code, record the change in the requirements, at the smallest level that keeps them true.** Phases 2 and 3 settled what the change is and whether it is technical or business. Now pick where it is written, checking the levels in order. The pick is the session's, made from the documents and the code and stated in one line; never hand it back to the user.

| Level | When | What is written before the code |
|---|---|---|
| **1. Nothing** | The documents stay true and no business rule is added or changed: a bug where the code broke what they already say, a technical change that leaves every design decision they record intact, or wording, layout or ordering they don't specify | Nothing; the commit message is the record |
| **2. An amendment** | A fix the documents need, because they got a rule wrong or missed a case the owning PRD's stated outcome plainly needed; a change that is minor (below); or a technical change to a decision the design records | The owning criterion, and the technical design sections and mockups the change affects |
| **3. A change PRD** | A business-rule change that is neither a fix nor minor, or one no PRD owns | A PRD of its own, which this session writes (below) |

The size of the code change does not decide the level. A rewrite of retry handling can need nothing written; a one-character change to a refund rate always needs an amendment.

**Minor** is the test `assumptions-document-feedback` applies to a stakeholder's new ask once a build has started (Step 1a, "A new ask is minor"), since what this skill changes is almost always built, with two differences. An assumption is allowed: Phase 3 declares one for any business choice below 95%, and it goes to the owning PRD's register like any other. And the size condition is this one change fitting this session. So a change that adds an outcome the owning PRD did not set out to deliver, reverses an Out of Scope line or a ruling the PRD records, needs a new screen, changes another PRD's criteria, or is too big for this session is not minor.

**Writing an amendment.** Name the governing criteria and confirm they already express the intended outcome, or amend them after Phase 2's conflict check. For new or changed behavior, write testable acceptance criteria in the current owning PRD, update the affected technical design sections, and draw or redraw each screen state the change alters (`prd-writing-standards`, "Mockups Show What the Criteria Require"). Purely technical changes update the design where needed, without inventing business requirements. An unconfirmed business choice remains an assumption; the criterion references that assumption rather than presenting it as settled. Rewrite the affected rule as one coherent statement of intended behavior (`prd-writing-standards`, "Keep Criteria Readable as Cases Are Added"); don't append a trail of exceptions or an amendment log, since git preserves the earlier wording. A new business rule is always written down, as part of the rule it belongs to; wording, layout and ordering are written only where the documents already specify them. An in-place amendment does not supersede itself. The document edits precede the code edits but can land in the same commit; no separate approval round is added.

**While the owning PRD's build is still under way,** nothing is built beside the running build. A criterion this change amends that a planned phase nobody has started will build is carried forward into that phase, under `## Carried forward from implement-from-discovery, YYYY-MM-DD`, and built there; one owned by a phase another session is building goes where `assumptions-document-feedback` Step 6 sends such a change, a fix phase at the end of the plan. Everything else, such as a criterion of a closed phase or a bug blocking the phase in progress, is built here. Document changes for a PRD with an unmerged branch are committed on it (`engineering-principles`, "One Branch for a Split PRD").

**A fix too big for this session** is written as above, or needs nothing written when the documents already say what to build. Route its build the way Step 6 routes a fix: into the next planned phase nobody has started or, when none is left, a **fix phase** at the end of the plan (`phase-split`, "Completion Phases"). `implement-from-requirements` builds it, in this chat when there is room, otherwise from a `continuation-prompt`. Two cases have no phase to go to, because phases hold only criteria and an unowned component has no plan: a technical change too big for this session, and a fix to a component no PRD owns. Each gets a change PRD for its own area (below), the shape `refactor-pass` gives an oversized refactor: criteria stating the behavior the change keeps or restores, and a technical design carrying the change.

**Writing a change PRD.** For level 3 and the two cases just above. Only for the change this session was asked to build, and at most one per invocation. A finding that surfaces along the way still goes through the Materiality Gate, never into a change PRD.

- **It is the owning PRD's follow-on.** When that PRD already has a follow-on whose build has not started (`assumptions-document-feedback`, Step 1a, "One open follow-on per PRD"), the change joins it and the follow-on keeps its name: an ask named in a few words in its scope, pointing at this chat's findings saved as `source-material/discovery-findings-YYYY-MM-DD/` (Step 1a, "Keep the stakeholder's words", for the form), or an amendment to its PRD once that is written. It is then built with that follow-on, not here, and this session ends with the prompt Step 8 would give, if any. Otherwise create one: inside an initiative, as a PRD-list row and PRD contracts entry in the form Step 1a uses, and refresh the initiative overview; outside one, as `docs/changes/{name}/`. When no PRD owns the behavior, it follows nothing.
- **Name it for the behavior it governs, not for this change** (`order-export-rules`, not `exclude-cancelled-orders-from-export`), so the next change there finds an owner and amends it instead of starting another. With no owning PRD, its Business Context says the component predates its requirements and the PRD states only the rules changed since.
- **Write it** with `prd-writing-standards` ("Writing a follow-on"), from this chat's findings, with a `Replaces:` line on each criterion that changes an earlier one, and the matching `Superseded by:` lines in the commit that builds it (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion").
- **When it fits this session and no build of the owning PRD is under way,** take the small-PRD path: commit the draft, run one `deliverable-review` round and commit its fixes (`prd-writing-standards`, "Next: Refinement, Then the Technical Design"), and write a technical design only where `technical-design-writing-standards` says one is needed. Then build it here, from the rest of this phase on. Once every criterion in it is verified, write `**Closed:** YYYY-MM-DD` under its title, in the commit that builds it (Phase 8).
- **When it fits this session but the owning PRD's build is under way,** it waits for that build to close, and this session ends with the prompt to build it.
- **When it is bigger,** commit the draft and continue on the standard pipeline from `autonomous-prd-refinement` (`using-the-enso-method` routes each stage, and says where a new chat starts). This session writes no code for it; `implement-from-requirements` builds it.
- **Make the one line that states the level plain about scale.** A request that read like a quick fix and became a change PRD, or several sessions of work, is something the user should hear when it is decided rather than at the wrap-up. It is not a stop.

When this phase ends the session's code work (the change joined a follow-on, went to a later phase or a fix phase, or became a change PRD that is bigger than this session or waits for a build in progress), skip Phases 5 to 7: Phase 8 commits the documents and ends with the prompt for the next stage, if one is owed.

**Recorded intent is not proof of current behavior.** Someone may have changed the code outside the method. Investigate disagreements using Phase 2's shipped-behavior rule; neither the code nor an old criterion wins automatically. Amend only what this fix deliberately changes, without reconciling every historical PRD or claiming the rest matches the code. When Phase 1 found no owning documents, never write a PRD for the whole component or silently claim this step passed: a change at level 1 keeps the degraded-alignment path, and a business-rule change gets a change PRD for its own area only.

Build the fix following the codebase's existing patterns, the `engineering-principles` skill, and the house engineering standards named on an `Engineering standards:` line in the project's AGENTS.md/CLAUDE.md, if any (those own stack, style, structure and configuration).

Apply the judgment principles in `engineering-principles` when ambiguity arises (finish what you started, investigate before removing, source of truth means source of truth, scope follows intent).

Match existing code style. Don't refactor surrounding code unless the change requires it.

**Mind the test tripwire.** Before changing the expected result of an existing test this session did not write, or deleting one, check that something accounts for the change: the criterion this fix amends or enforces requires the new expectation, or, where no criterion speaks to the behavior, the defect this fix serves does. If nothing does, the fix is changing behavior nobody declared: stop and resolve it as a contradiction (Phase 2) before going on (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion").

**Before every edit outside the files the identified fix itself touches, name what part of the fix requires it.** Not "consistency," not "while I'm here," not "the sibling has the same bug," not "this comment is stale now." If nothing in the one identified change requires the edit, it is not made. That never excuses your own breakage: what the fix itself *made* wrong is owed before done — causation, not location. Scope leaks sideways through neighbours, not through tangents, and each neighbour looks like correctness. If a non-required edit starts forcing follow-ups — a regenerated artifact, a re-pinned test, a drift gate going red — that cascade is the tell: **revert the root edit rather than fix its fourth consequence.** A neighbour that would take longer than the fix itself is out by that fact alone. (`implementation-lifecycle`, "Adjacency is how scope actually leaks".)

### Phase 5: Test

In this phase and in deliverable review, run the tests that cover the code this session
changed. The full suite runs once, on the finished code, as the commit gate that ends test
hardening (`test-hardening`, Step 4), or that runs in its place when the user skipped test
hardening.

1. **Run the existing tests that cover the changed code.** If your change is in covered territory, existing tests verify it. Fix any failures caused by your change; changing what an existing test expects goes through the test tripwire (Phase 4).
2. **Add tests for new behavior** where the existing suite doesn't cover what you built. Match the codebase's existing test patterns.
3. **Use real resources for integration behavior.** Integration tests should hit real databases, APIs, and services in sandbox/dev environments, per the evidence standard in `engineering-principles`; mocks only for isolated logic or the narrow cases it allows.
4. **For UI/frontend changes**, exercise the change in a browser before reporting done. Type-checking and unit tests don't verify UX.
5. **Weigh what each new test costs to run.** A test is written once and run in every full suite run for the life of the codebase, hundreds of times, so when two tests would prove the same thing, write the cheaper one: a case added to a test that already builds the state before a new test with setup of its own, and a boundary proved once with its other inputs and edge cases at the lowest level that reaches them. Then run each new test alone and read its duration from the runner. One that takes seconds needs a reason you can name: the boundary it proves cannot be reached more cheaply. Without one, make it cheaper without weakening what it proves (`wall-clock-awareness`, "What a new test or step costs").

### Phase 6: Deliverable Review

After tests pass, **automatically run the `deliverable-review` skill**, unless the user asked to skip it ("Steps the User Can Skip"). Don't wait for the user to ask.

Announce it clearly:

> "Tests are passing. Now running deliverable review automatically."

Apply any fixes the review surfaces. Re-run the tests that cover the fixes. Announce when complete.

### Phase 7: Test Hardening

After deliverable review completes — including any fixes it produced — **automatically run the `test-hardening` skill**, unless the user asked to skip it (the full suite then still runs before the commit; "Steps the User Can Skip"), with the same announce-before-and-after pattern. It verifies the tests actually prove the stated intent of this fix (fresh-eyes assessment, then strengthening: missing evidence → mock-to-real conversions → weak assertions), bounded strictly by that intent — it never grows tests for behavior outside it. A suite whose evidence is already credible gets a one-line confirmation, not manufactured work.

### Phase 8: Wrap-Up

At this or any other terminal state, append the session marker's DONE line (`engineering-principles`, "Session Markers").

1. **Capture the discovery → fix linkage in the COMMIT MESSAGE:** what was discovered, what was fixed, and why. The governing documents record intended behavior; the commit explains the change and does not substitute for the pre-code amendment in Phase 4. **This is not licence for a summary in the wrap-up** — say there whether the fix landed, in a sentence or two, and let the commit message and the diff carry the detail (see the continuation test later in this list).
2. **Stage and validate per `pre-commit-validation`.** First write anything step 5 files into a governing document, and, for a change PRD this session built whole, the `**Closed:**` line under its title (Phase 4), so they are in the staged set. Load that skill at the commit boundary — build the expected changeset, leave other sessions' staged files staged, stage only your specific files (never `git add .` or `git add -A`), and run its checks (secrets scan, diff sanity).
3. **Commit, run `refactor-pass`, then push a feature branch** — the default for finished work unless the user's instructions say otherwise (`pre-commit-validation`, "Who Commits"). Commit the fix with a message following the project's commit conventions (`type(scope): description`), announced with the repo name, with the `Skipped at the user's request:` line when a step was skipped. Then run `refactor-pass` in this chat without asking, unless the user asked to skip it; for the typically small changesets this skill ships its usual outcome is a one-line "no refactor warranted", and when it tidies it makes its own `refactor(scope):` commit. Then push when `pre-commit-validation`'s default push or the user's authorization covers it: a feature branch is pushed by default, never forced; without authorization, a push that would land on `develop`, `main` or another integration branch is held — stop after the commits and tell the user in one line to say push when ready. The wrap-up shows each commit's message with the repo name and the validation summary. A session ending Blocked stages its work and presents the commit instead. When the user has said not to commit — in this chat, in the prompt that started it, or in their instructions file — stop at the staged changeset with the message presented, and recommend `refactor-pass` for after the commit lands rather than running it. When the user has said not to push, stop after the commits. When Phase 4 ended the session's code work, the commits hold only documents and there is no refactor pass.

   **When this session's full run was cut off at its limit, `engineering-principles`, "A cut-off run does not close the work", decides whether a pull request opens.**

   **If the user also authorizes opening pull requests, the session is about to wait on CI — and that wait never ends the turn.** Load `wall-clock-awareness` and follow its "Waiting on something external" section: start the CI watch in the background once a check is listed, do the independent work usually queued at this point (the PR numbers into the governing document, memory notes, the next phase's docs) without pushing to the branch under test, then block on a fresh bounded foreground watch and re-issue it on exit 124 until it exits 0 or 1. Check `mergeable` after opening each PR and re-check if it reads UNKNOWN — a CONFLICTING PR runs no CI and looks identical to "waiting". Never report the chat as resuming on its own during a CI wait; the chat stays visibly running until green or red is stated.

4. **Note that deliverable review and test hardening were performed, and give the refactor pass's verdict** — explicitly, so the user doesn't re-run any of them. Name a step the user asked to skip as skipped at their request, never as performed. When the user said not to commit, say the refactor pass is recommended for after their commit, unless the user asked to skip it.
5. **Sweep the wrap-up for loose ends and hollow promises before writing it, then apply the three-question test.** Every sentence is about the fix and whether it landed, an action only the user can take, or a critical finding labelled as such — anything else, beyond the items this wrap-up list requires, is **deleted**, not softened or footnoted (`implementation-lifecycle`, "Reporting Style"). No FYIs, caveats, "worth noting" or "a few things I noticed" items, and the fix for one you were about to write is to delete the sentence, not to go file the item — an aside is an observation that already failed the gate, and filing it so it can be counted is a side quest earning a disposition it never deserved. Handle only what genuinely survived the gate: deal with it, file it, or, for one of the four stops, surface it in one line with a recommendation. Any "I'll do X" / "X should happen next" about work you could do in this session means the session isn't done — go do it, or file it, before wrapping up. Then apply the continuation test (`implementation-lifecycle`): dispositioned items that the work's natural continuation will handle get no individual mention — represent them only in a one-line disposition ledger of counts and destinations ("**Dispositions:** 1 assumption declared, 2 items filed to phase-3"), omitted when nothing was dispositioned. Beyond that line, the wrap-up names only what needs the user. Then apply Done Means Done (`implementation-lifecycle`): declare the fix complete and stop — never append a fresh concern after the declaration.
6. **Count declared business-logic assumptions in the disposition ledger line; don't call them out.** Every business-logic assumption this session wrote to the assumptions document is one count in the ledger line ("2 business assumptions declared"), never a list, a callout or a reminder (`implementation-lifecycle`, "Reporting Style"). The assumptions document is where they live, and the count is the user's cue to refresh the stakeholder review package.

---

## Rules and Constraints

### DO

- Locate and read the affected component's PRD/TD/Assumptions before implementing
- Verify the change aligns with the docs' intent before changing code
- Follow `Superseded by:` lines to the criterion that owns the behavior now, and amend only that one
- Run the conflict check before amending a criterion, and apply the shipped-behavior rule before matching code to a criterion it consistently contradicts
- Open Phase 2 with the lineage line — the component's PRD by full title and the acceptance criterion, ticket id, incident, or report this fix serves — and stop if nothing named fills it and the user did not ask for the fix themselves
- Preflight every external credential and connection the fix and its tests need before implementing, so an expiry surfaces while the user is still present
- Apply the technical-vs-business gate honestly — the threshold matters and is the load-bearing decision
- Record the change in the requirements before the code, at the level Phase 4 picks (nothing, an amendment, or a change PRD), and pick it yourself
- Use real sandbox/dev resources for integration behavior; mocks only for isolated logic or the narrow cases `engineering-principles` allows
- Auto-run `deliverable-review` after tests pass and announce both before and after
- Auto-run `test-hardening` after deliverable review completes, with the same announce pattern
- Run `refactor-pass` at wrap-up, after the fix's commit and before any push — never before the commit
- Run all three of those unless the user asked, in any wording, to skip one; then skip it, still run the full suite before the commit, and name the skip in the wrap-up and the commit body
- Stage only the files you modified; commit them by default and push a feature branch, unless the user's instructions say otherwise

### DO NOT

- Skip alignment-checking just because the change feels small
- Hand the choice of level back to the user, write a change PRD for anything but the change this session was asked to build, or add a criterion for a bug the documents already rule out
- Write a formal assumption for a purely technical decision (architecture, library choice, formatting, file layout)
- Silently implement something that contradicts the docs — surface the divergence
- Commit or push against the user's instructions (`pre-commit-validation`, "Who Commits"), ask before the default commit and push, or force-push unless the user explicitly says to
- Use a mock as the only evidence that an external integration works
- Pad the commit message with skill references or process boilerplate — describe what changed and why, not which skill was invoked
- End a turn reporting FYIs/caveats, announcing future work you could do now, or listing "next steps" that live nowhere but the chat — disposition instead (No Loose Ends, `implementation-lifecycle`)
- Implement a fix whose only lineage is this chat — no acceptance criterion, ticket id, incident, or outside report — without the user's explicit say-so, and never mint a ticket in any tracker to give one a lineage; a purpose invented to fill the line is worse than an honest orphan
- Chain discoveries — this session ships the one identified change; findings that surface while implementing are dispositioned per the Materiality Gate (`implementation-lifecycle`), not added to the diff or investigated onward
- Edit a file the identified fix does not require — not for consistency, not because a sibling shares the flaw, not because a comment is now stale. When a non-required edit forces a cascade of follow-ups, revert the root rather than fix the cascade (`implementation-lifecycle`, "Adjacency is how scope actually leaks")

---

## Relationship to Other Skills

| Skill | How This Skill Uses It |
|-------|-----------------------|
| `implementation-lifecycle` | The session discipline this skill runs under — which document carries what, confidence thresholds, the assumptions philosophy, and No Loose Ends (disposition FYIs/caveats instead of reporting them, the four stops, the 90% ask-gate). **Read first; reload if the session drifts.** |
| `implement-from-requirements` | Sibling — same downstream loop, different trigger (fresh PRD vs. discovery). Builds what Phase 4 hands on: a change PRD bigger than this session, a fix phase, or an amendment carried into a later phase |
| `assumptions-document-feedback` | Phase 4 borrows its rules: Step 1a's minor test and one-open-follow-on rule decide between an amendment and a change PRD, and Step 6 places an amendment or a large fix while a build is under way |
| `phase-split` | Owns the form of a fix phase ("Completion Phases") |
| `assumptions-document-writing` | When a business-logic change below 95% confidence needs an assumption entry, **and whenever you edit an existing assumptions register at all**, except to record a stakeholder's answer to an assumption, however it arrives, which goes through `assumptions-document-feedback`. Don't load preemptively; do read its "Editing an Existing Document" section before any edit to an existing register. |
| `engineering-principles` | The method's engineering principles (no silent fallbacks, the testing evidence standard) and ambiguity-handling judgment; loaded with the house engineering standards named in the project's AGENTS.md/CLAUDE.md, if any |
| `deliverable-review` | Auto-run after tests pass |
| `test-hardening` | Auto-run after deliverable review (Phase 7) — verifies the tests prove this fix's stated intent, bounded by that intent |
| `refactor-pass` | Run at wrap-up, after the fix's commit and before any push, without asking — decline-biased judgment on whether this fix's work warrants refactoring, executing small structure-only tidies as their own commit when a concrete signal is present |
| `pre-commit-validation` | Commit-boundary hygiene — staging cleanliness, secrets scan, diff sanity. Loaded in Phase 8 before the commit. |
| `prd-writing-standards` | How an amendment stays readable, and how Phase 4 writes a change PRD ("Writing a follow-on") |
