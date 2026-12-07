# How the Enso Method Works

*A human-readable overview of the method. The skills themselves are the full definition; `skills/using-the-enso-method/SKILL.md` is the map.*

---

## The Problem

AI-assisted implementation sessions frequently stall waiting for human input. The AI encounters a question — "Should we include cancelled orders? What format should this field use? Which of these three approaches is best?" — and stops to ask. The human answers, but the damage is done: momentum is lost, the session may have timed out or lost context, and the pattern repeats on the next question.

This is expensive. Not because the questions are bad, but because most of them don't actually need a human answer. The AI has enough context to make a reasonable decision — it just hasn't been told that making the decision is part of its job.

## The Core Idea

**Assumptions are green lights, not yellow lights.**

When the AI encounters uncertainty during implementation, it should:

1. **Investigate first** — query databases, read code, check APIs, search documentation. Most questions can be self-resolved with a bit of research.
2. **If still uncertain** — pick the best answer at whatever confidence it has and keep implementing; a business question also gets a formal assumption entry.
3. **Only stop to ask a business question when the best answer is below 20% after significant investigation**, which is rare, and the ask still names that best answer.

The assumption gets written into an assumptions document with a proposed answer, rationale, and confidence level. Stakeholders review assumptions asynchronously and correct any that are wrong. If a correction comes in, we re-implement — which is cheap with AI.

## Why This Works

**Implementation is cheap; waiting is expensive.** With AI, re-implementing a feature after a corrected assumption takes minutes. Waiting days for a stakeholder to answer a Slack message about a business decision costs far more in lost momentum and context.

**Most assumptions turn out to be right.** When the AI has done thorough investigation, the proposed answer is usually correct, and the stated confidence and impact tell a reviewer which ones to check first. The few that need correction are caught during stakeholder review and fixed quickly.

**Questions compound.** A single implementation task might surface 5-10 questions. If each one blocks on human input, the task takes days of calendar time even though the actual implementation work is minutes. The assumption mechanism lets all of them proceed in parallel.

## The Four Documents

Each implementation area maintains up to four documents that form a system, all colocated in the PRD's directory:

- **PRD** — what we're building and why (acceptance criteria, scope)
- **Technical Design** — how we're building it (data flows, mappings, integration points)
- **Assumptions Document** — business decisions we've proposed but haven't confirmed yet (treated as decided until corrected)
- **Phase Documents** — only when a PRD is too large for one AI session and gets split: each phase doc scopes one session-sized slice (or, once that phase is itself split, lists its children), one file per phase at every depth with `phase-split` owning the naming, and over the project's life accumulates the follow-up work other phases route into it

The PRD and technical design are the source of truth. Code implements what they say, and every change — ad hoc ones included — is written into them first, at the smallest level that keeps them true: nothing for a bug the documents already rule out or a technical change that leaves them true, an amendment for a fix or a minor change, and a change PRD of its own, which the session writes itself, for a change too big to amend or a business rule no PRD owns. When a later PRD or change directory changes behavior an earlier one defined, the earlier one is not rewritten: the latest-built document that defines a behavior owns it, each new criterion names the earlier one it replaces, and the earlier one gets a pointer forward when the change is built. A conflict check during design refinement and again at build time finds those earlier criteria, so nobody has to remember them. Stakeholder feedback that arrives once a PRD's build has started is sorted the same way: fixes amend that PRD and get a place in its phase plan, while new asks, apart from minor ones, go to one follow-on PRD, so the build in progress finishes on the scope it started with and the new work gets its own mockups, assumptions and review. A change that reaches another PRD, as its owner or because that PRD consumes a contract the change altered, is finished there in the same round and given one fresh check, rather than left as a note that the other PRD needs aligning or sent back through that PRD's refinement. And because not every change goes through the method, shipped behavior that someone could have chosen is never reverted to match an older document without a decision. Assumptions keep work unblocked. A genuine blocker that can't be resolved through assumptions is surfaced to the user right away, with the blocked work recorded in the PRD or phase document so the next session sees it. When a PRD has been split into phases, follow-up work discovered mid-implementation that survives the materiality gate gets filed into the future phase document it naturally belongs to: those docs are loaded automatically when the phase is built, whereas nothing automatically comes back for a ticket in whatever the org uses to schedule work.

Your review of the PRD and the technical design before the build is where a person's judgment goes in. Agents review and fix each one first: research into each open business assumption and review rounds on the PRD, then a senior review that checks the drafted design against the real code and the house standards, revises it, and lists the sections worth a person's reading. `technical-design-overview` then puts the reviewed design on one HTML page: how the new work runs step by step, where its data lives, its interfaces and the choices that are expensive to change, showing only what the design adds or changes. Your review is recommended at both points, never a gate: like an assumption, an unreviewed document is a green light, and your corrections are folded in when they arrive. Nobody waits on a stakeholder's review to start either: assumptions keep the work moving.

When requirements are ready after design refinement and consolidation, `stakeholder-review-package` prepares selected PRD requirements, every open business assumption and contextual mockups as a single HTML review with downloadable feedback, unless the user declines it. Sharing and stakeholder feedback remain optional. A business owner who reviews the requirements before the design can also have one made right after PRD refinement; the later package then shows only what is still open. The package is a dated view of the source documents; implementation still uses the full PRD and technical design.

These documents colocate inside `docs/prds/{prd-name}/` (a program) or `docs/changes/{name}/` (a bounded delivery — a ticket, a bug, a small enhancement — identical layout) so everything tied to a piece of work lives in one place. See `prd-writing-standards` for the full directory structure.

## Confidence Thresholds

| Confidence | Action |
|-----------|--------|
| **95%+** | Decide and proceed, whatever the impact. Nobody is asked and nothing is declared: listing every near-certain call would bury the few that need a person |
| **Below 95%** | Proceed on the best answer, and document it as an assumption for stakeholder review, at its honest confidence |
| **Best answer below 20% after significant investigation** (business questions only) | Stop and ask, naming that best answer and what would decide it |

That is the gate for business questions. Technical questions proceed on the best answer, with the reasoning in the commit message; they rarely become assumptions. The below-95% business range is where the framework adds the most value. Without it, all of these become blocking questions. With it, they become documented decisions that keep implementation moving.

## What This Means in Practice

An AI session working under this framework will:

- Read the PRD and technical design before starting
- Treat existing assumptions as decided facts
- Investigate questions thoroughly before declaring new assumptions
- Distinguish technical questions (usually self-resolvable) from business questions (may need the assumption mechanism)
- Never present the user with "Option A or B?" — instead, pick the better option and document why
- Finish the build with a two-step quality chain: **deliverable review** (fresh-eyes check that the work matches intent) followed by **test hardening** (fresh-eyes check that the tests actually prove the acceptance criteria — real resources over mocks, assertions that would fail if the behavior were wrong). Both run automatically; neither waits to be asked for. A user can ask, in plain words, to skip either one or the refactor pass below; the full suite still runs before the commit, and the commit and wrap-up say what was skipped. Then the session commits the work, runs a **refactor pass** — a decline-biased judgment on whether the work left the code structurally worse, executing only small, structure-only tidies as their own commit; most sessions correctly end with "no refactor warranted" — and pushes when the push lands on a feature branch; a push to `develop` or `main` waits for the user's word, and the user can turn off the commit or the push. When the last phase of a split PRD closes, its build hands off to two closing audits, each in a fresh chat: a **delivery audit**, an independent check that every acceptance criterion was actually built, which adds completion phases (marked at the top as added by the audit, built like any other phase) for anything missing. After repairs, repeat the delivery audit until clean. Then a **test audit** independently grades every criterion's test evidence across all the phases and fills the gaps, missing evidence first; its implementation fixes also return through delivery audit.
- Disposition every loose end instead of reporting it: dismiss it (the default for anything immaterial), deal with it now, file it into a document a future session will load, or surface one of the four defined stops (a critical finding, a blocker, an action only a person can take, a business question with no answer above 20%) — never end with a list of FYIs and caveats. Items the work's continuation will handle surface only as a one-line count summary ("2 assumptions declared, 3 items filed to phase 4"); only what needs the user is named
- Never announce future work it could do right now ("I'll add that test," "next X should be updated") — it does the work, or files it somewhere concrete, before wrapping up
- End every task in a clean terminal state: implemented, blocked and surfaced to the user (recorded in the PRD or phase document), awaiting a human action it has prepared and recorded, or intentionally left as-is with documentation

The session discipline ("No Loose Ends") is defined in full inside `implementation-lifecycle`. If a session drifts — FYIs piling up, predictable questions, promised-but-not-done work — telling it to re-read `implementation-lifecycle` restores the discipline in one step.

The result is fewer interruptions, faster implementation, and a clear paper trail of every decision made along the way.
