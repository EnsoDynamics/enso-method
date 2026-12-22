---
name: phase-split
description: Decide whether a PRD, or any phase of one, is too large to implement in a single AI session and, if so, split it into independently verifiable phases. Decides the cut itself and proceeds without stopping for confirmation. Produces one lightweight phase document per phase at every depth (phase 2, phase 2a, phase 2a1), all flat in the PRD directory, referencing the PRD and the single technical design without duplicating them. The planning step between requirements-ready and implementation — it does not write code.
user-invocable: true
---

# Phase Split

Take an implementation-ready PRD — or a single phase of one, at any depth — that is too large to build in one AI session and break it into ordered, independently verifiable **phases** — each a defined subset of the PRD's acceptance criteria — then write a short phase document for each and hand off.

This skill owns three things:

1. **The sizing test** — deciding whether the work fits in a single AI session.
2. **The phase-split procedure** — finding seams, deciding the split, and writing the phase documents.
3. **The phase naming and file layout** — how phases at every depth are identified and where their documents live, so that "implement phase 2a1" always points at exactly one file.

It is the planning step that sits between "the requirements are ready" and "go build it." **It does not implement.** It also **does not stop to ask whether to split, or how**: it decides the cut, declares it, writes the documents, and hands off. The user can redirect after the fact — the documents are cheap to rewrite, and a split is one commit to revert — but a session that stops to ask "shall I split as recommended?" loses the wall-clock time the user isn't there to give back, for a question whose answer is almost always yes.

---

## When to Use

Use this skill when:

- Requirements are refined and you want to decide whether the PRD needs phases, and plan them before building anything.
- `implement-from-requirements` sized the work, found it too large, and sent you here.
- You want to re-evaluate or revise an existing phase split.
- **A phase at any depth turned out bigger than the split above it assumed** — discovered at sizing time or mid-implementation — and its remaining work needs to be cut into child phases.

**Do NOT use this skill when:**

- The PRD or technical design haven't been written or refined yet — do that first (`prd-writing-standards`, `technical-design-writing-standards`, then `autonomous-design-refinement`, or `implementation-readiness-check` for an explicit human checkpoint).
- The work is a single bounded fix with no requirements directory behind it — `implement-from-discovery` builds that without phases.
- The source is bigger than one PRD — a brief or idea that would run to dozens of phases before anything reaches production. Cut it into planned PRDs with `initiative-breakdown` first; this skill then splits each PRD once it is written.

---

## What This Skill Produces

The output is a set of **phase documents** colocated with the PRD, one file per phase at every depth, all in the same flat directory. A fresh plan is just `phase-1` to `phase-N`; this example shows one after two later re-splits:

```
docs/prds/{prd-name}/               ← or docs/changes/{prd-name}/ — a bounded delivery, identical layout
  {prd-name}-prd.md                 ← unchanged: the single source of truth
  technical-design.md               ← unchanged: ONE design covering all phases
  phase-1-{short-name}.md
  phase-2-{short-name}.md           ← was split: now a short split record pointing at 2a-2c
  phase-2a-{short-name}.md
  phase-2b-{short-name}.md          ← was split again: a split record pointing at 2b1-2b2
  phase-2b1-{short-name}.md
  phase-2b2-{short-name}.md
  phase-2c-{short-name}.md
  phase-3-{short-name}.md
```

Hard rules about the output:

- **The PRD is not split.** It stays whole. Phase docs reference its acceptance criteria by label; they never restate them.
- **The technical design is not split.** There is exactly **one** technical design document per PRD, covering the whole system across all phases. Each phase doc *points into* the relevant sections of that single design — it never gets its own technical design. The shared data model and interfaces are cross-phase contracts; duplicating them per phase guarantees drift. (See `technical-design-writing-standards`.)
- **Every phase is one session.** A phase is planned and sized as the work one implement chat builds — there is no separate "session" count. When a phase is split it stops being a phase: its file becomes a split record (a grouping that is never implemented), and each child is a phase. A plan's count is its phase documents that have no `## Split into` table; report it as that one number, never "N phases over M sessions."
- **One file per phase, at every depth.** A phase that gets split produces one new file per child. A child is never a heading inside its parent's document, and a "plan" document never holds several phases as sections. When someone says "implement phase 2b1," that is one file, and `implement-from-requirements` is pointed at it and nothing else. (The measured failure this rule exists to stop: a long-running PRD grew per-track "plan" documents holding a dozen sub-phases as headings, each session had to be told which heading to read, and the headings were named inconsistently across tracks — see "Phase Identifiers and File Layout" below.)
- **Phase identifiers are positional, and only positional.** `2`, `2a`, `2a1`. Never a mnemonic, an owner initial, or a subject code.

A phase doc is born as a thin **scope-setting overlay** — not a mini-PRD and not a mini technical design. Over the project's life it legitimately grows into more: per `implementation-lifecycle`, a future phase doc is the preferred landing place for follow-up work discovered in other phases that survives its Materiality Gate, so "Carried forward from Phase N" / "Inherited from Phase N" sections accumulate in it as the project progresses. That growth is routed work, and it's the system working as designed. What a phase doc never accumulates is duplicated content from the PRD or technical design — or the scope of another phase.

---

## Phase Identifiers and File Layout

This section is the naming standard. Every other section of this skill, and every skill that points at a phase, uses it.

### The identifier

A phase id is its position in the tree, written by alternating digits and letters, one run per depth:

| Depth | Form | Example | Read as |
|---|---|---|---|
| 1 | digits | `2` | the PRD's second phase |
| 2 | digits + letter | `2a` | the first child of phase 2 |
| 3 | digits + letter + digits | `2a1` | the first child of phase 2a |
| 4 | + letter | `2a1a` | the first child of phase 2a1 |

The alternation is what makes an id parse without separators: each run is one depth, and the id of any ancestor is a prefix of the id (`2` ⊂ `2a` ⊂ `2a1`). A run may be more than one character: `2a10` is the tenth child of `2a`, and it cannot be misread as `2a1` + `0` because depth 4 is a letter run. Depth 4 is rare and depth 5 should not happen — a plan that deep is a sign the top-level phase was a whole program. Lifting its children up a level is the fix, and because that renumbers a referenced plan it is the user's deliberate reorganisation, never a session's. The id is short by construction — `2a1` is three characters — because it is the token that gets typed into prompts, chat names, commit messages, and grep, dozens of times.

In prose: "Phase 2a1". In a chat name (`continuation-prompt`): `ph2a1`. In a prompt's lineage block: `Phase 2a1 — <full title>`, em dash regardless of the H1's colon. In a commit message: `(Phase 2a1 of {PRD name})`, never a bare "Phase 2a1" or a bare "2a1" — the ordinal always travels with the name of the thing it is an ordinal of.

**What never goes in the id:**

- **Not the owner.** Two people each running a lane of the same PRD is a fact about who is doing the work, not about what the work is. It goes in an `Owner` column of the plan table, or of a split record's `## Split into` table. An id that encodes the owner (`S5`, `T-API`) goes wrong the day a lane changes hands, and it loses the ordering an id exists to carry.
- **Not the subject.** A PRD built one table at a time is the common case for this rule, and the temptation is to name the phases after the tables (`ORD`, `CUST`). The table name goes in the **short-name** part of the filename and in the title, where it is readable; the id stays positional (`3`, `4`, or `2a`, `2b` after a re-split), where it is short and sortable. `phase-4-customers-table.md` carries both.
- **Not a track or lane code, a date, or a status.**

### The filename

`phase-{id}-{short-name}.md`, all in the PRD directory, no subdirectories. The short-name is two to four kebab-case words naming what the phase delivers (`event-pipeline`, `customers-table-build`, `review-page`); it is for readers, and it may change without the id changing. Do not repeat the PRD name in the filename — the directory already says it.

Flat in one directory is deliberate: a directory listing groups a parent with its children (`phase-2`, `phase-2a`, `phase-2b`, `phase-2b1`, `phase-2b2`, `phase-2c`, `phase-3`), every pointer is one path with no directory to spell, and a phase that gets split later does not move. Execution order is the plan table's job, not the listing's — past nine siblings `ls` puts `phase-10` before `phase-2`, and that is fine. Keep it flat even when a phase has many children; that is what the id is for.

### What happens to a phase's document when the phase is split

The parent's file stays, and it becomes a **split record**: its summary, its acceptance-criteria labels, its out-of-scope list, its dependencies, and a `## Split into` table listing the children in execution order with one plain-English sentence each and what each depends on. Everything else the parent doc carried — "Carried forward" items, phase-specific notes, work in progress — is moved into the specific child that will build it, and does not stay on the parent. Its `**Model tier:**` line is dropped, not moved: each child is judged on its own ("Model Tier"). Its title line says it was split, so anyone who opens it sees at once that it is not the thing to implement.

Rules the split record enforces:

- **Every acceptance-criteria label on the parent appears in exactly one child**, by the same rule and with the same two exceptions as a fresh plan (Step 3, "Every criterion lands in exactly one phase").
- **The children partition the parent's scope and add none.** Discoveries never become children (see the Materiality Gate in `implementation-lifecycle`).
- **Only leaves are implemented.** `implement-from-requirements` is always pointed at a phase that has no `## Split into` table. Pointed at a split parent, it takes the first child not yet closed and says so.
- **Closure is one line on the leaf.** When a leaf lands, the implement session's wrap-up writes `**Closed:** YYYY-MM-DD` under the leaf's title, in the feature commit. A leaf is closed only when its acceptance criteria are verified. A leaf whose criteria depend on an outstanding human action is "Awaiting a Human Action" (`implementation-lifecycle`), not closed; a human action no criterion depends on stays recorded and does not hold the leaf open. The line is the one completion marker a phase doc carries, and it is never written at creation; other work state (blocked work, owed items, pending human actions) goes in sections, per `implementation-lifecycle`. A split record's `## Split into` table may gain a `Status` column after creation for the same purpose. "First child not yet closed" means the first child without that line; when every child carries it the parent is complete — say so, and `continuation-prompt`'s end-of-track rule decides whether a prompt follows.

### The cross-phase plan table

If the PRD directory has a `project-plan.md` or any table that lists the phases, that table lists the **top-level ids** (`1`, `2`, `3`, …) with a **"What it does"** column of one plain-English sentence each and a **"Depends on"** column naming the phases each row directly needs, with what it needs from each ("None" when it needs none). A split record's `## Split into` table carries its children's dependencies the same way, so the tree reads from these tables alone. On a fresh plan those are simply its phases; after a re-split, as in the example below, a row can be a split record, and its own `## Split into` table is the plan for its children. Do not flatten a deep tree into the top-level table; walking parent → child is how the tree is read. A reader who wants "the next runnable leaf" starts at the top table and follows the first unfinished row down.

```markdown
| Phase | What it does | Depends on |
|---|---|---|
| [1 event pipeline](./phase-1-event-pipeline.md) | Ingest domain events and store them as notification records — nothing reaches users yet. | None |
| [2 delivery channels](./phase-2-delivery-channels.md) | Send stored notifications out — split into 2a email, 2b in-app. | 1 (the notification records) |
```

---

## Process

**Pending feedback changes come first.** If the PRD directory holds a `{name}-pending-feedback-changes.md`, a stakeholder round has changed what this PRD must say and its documents may not carry it yet. Apply it first with `assumptions-document-feedback`, which resumes from that file (its Step 4a, "Resuming"), and commit that amendment on its own before planning; then plan against the amended documents.

### Step 1: Confirm the Work Is Too Large

Before splitting anything, confirm the work actually needs splitting. The unit is **a single AI session**, not human calendar time.

**What "one session" means:**

The work is happening **right now**, in this present AI session — one chat, which may run for hours. "Single session" means this immediate run, not some abstract future unit of scheduled work.

So the only sizing question worth asking is: *Can I, this AI, complete this whole thing end-to-end in this run without losing coherent context?* The constraint is your ability to hold the full design mentally as you build, test, and verify it — right here, right now.

Human-time framings ("a day's work," "a sprint," "a couple of days") measure something different — humans scheduling calendar work over future time. They aren't relevant here, because the work isn't being scheduled, it's being done. Skip that framing entirely. And **use the word "phase," not "story" or "ticket"** — phases are AI-session-sized chunks of one PRD, not human work units.

**How to size honestly:**

Walk through the implementation mentally. How many distinct capabilities does it hold? How many integration points? How many criteria and tests? How much investigation may be needed for edge cases discovered mid-implementation? The point is not a precise count — it's a gut check on whether the whole thing fits in one coherent run. Then check that gut read against the **Session Capacity Calibration** section below — it holds the current concrete anchors for what one session reliably carries, and the bias to correct for: plans have been cut too fine far more often than phases have overrun.

**The decision:**

- **Fits in one session** → report that no phases are needed. When invoked directly, stop with a `continuation-prompt` for `implement-from-requirements` on the unsplit PRD; do not start building. When called from an implement session, return that decision to the caller.
- **Too large** → continue to Step 2.

If you're genuinely unsure, keep it whole. Every phase carries a fixed cost (see Session Capacity Calibration), and work that does turn out too large is split mid-implementation in the same chat, keeping what is already built.

### Step 2: Find Natural Seams

**The guiding principle: each phase should be a thin *vertical slice* — a piece of working, shippable, independently testable behavior — not a horizontal *layer*.** A vertical slice cuts top-to-bottom through whatever layers it needs (data, logic, interface) and ends with something you can deploy, demo, or at least exercise end-to-end against real inputs. A horizontal layer ("all the data model," "all the endpoints," "all the UI") delivers nothing usable until the *other* layers exist, so it can't be tested or shipped on its own. Cut vertically.

So the test for every candidate seam is the same: **at the end of this phase, can I run the tests, verify the phase's acceptance criteria, and ship (or at least meaningfully exercise) the result — without any later phase existing?** If yes, it's a real phase. If no, it's a layer masquerading as one.

**Where good seams tend to be:**

- **Separate deployables / services / components — *if each can be verified, and ideally shipped, on its own*.** A scheduled job, a REST API, and a web UI are three deployables and often three clean cuts. The bar a component must clear to stand as its own phase is **independent verifiability**: at the phase's end you can confirm its acceptance criteria by tests, with no later phase existing. A REST API clears this readily — integration tests that call the real endpoints exercise it end-to-end — so an API can be its own phase when it's consumable on its own (a programmatic-access requirement, another service that calls it) *or* when those integration tests fully cover the phase's ACs and it's the foundation the next slice builds on. You do **not** have to ship a UI alongside an API to make the API a real phase; in fact, if a thin slice through both the API and its UI would overflow one AI session, splitting them — the API carried by integration tests, the UI as a thin slice on top — is the better call. What does **not** clear the bar is a tier with nothing to verify on its own: a bare database schema, or an API whose acceptance criteria can only be checked once a UI exists. The ideal is still a slice that delivers usable value end-to-end, so make an API-only cut a deliberate choice (independent value, or sizing pressure) rather than a reflex. Judge by what you can verify, not by the component diagram.
- **Foundation-first, via a walking skeleton — *not* a foundation-only phase.** When several components share a data model or a domain engine, do **not** make "build the shared data model" its own phase — that is the classic horizontal layer that ships nothing. Instead, put the shared foundation *inside the first vertical slice that needs it*: a thin end-to-end thread (a "walking skeleton" / "tracer bullet") that stands up the shared model and the core logic **and** produces an observable, testable outcome. Later phases thicken that skeleton with more behavior. The component that *defines* the shared model goes first; dependents follow.
- **Read before write.** Ship the read/observability path before the mutation/write path when you can — reads are verifiable against real data without changing anything, and they de-risk the write path that follows.
- **Along business-workflow and rule boundaries.** A long workflow can split into "simplest happy path end-to-end first, then the extra steps and special cases." Distinct business-rule variations, simple-vs-complex handling, and "make it work / make it fast" are all places to peel a later phase off the first — each addition is its own thin slice on top of a working base.

**Between cuts close in quality, lean toward the one whose phases change different parts of the code.** Those phases rework each other less, and more of them can be built at the same time. It is a weight, not a rule: a clearly better seam wins, and it never adds a phase, reorders the plan or turns a vertical slice into a horizontal layer.

**Worked example (shared core + three deployables).** Suppose a system has a shared data model and domain engine, a scheduled ingest job, a REST API, and a UI — with the model/engine used by both the job and the API. The weak split is "Phase 1: data model, Phase 2: API, Phase 3: UI": Phase 1 ships nothing and has almost nothing to verify on its own, and the split front-loads a dead layer before any value or end-to-end behavior appears. A strong split is: **Phase 1** = the ingest job as a walking skeleton (it forces the shared model + engine into existence and produces an observable, testable result — data read, computed, written/logged); **Phase 2** = the API for the read path, verified by integration tests against the real endpoints (fold the UI in here if it fits one session, or make it its own Phase 3 if not); **Phase 3** = the write/approval and advanced behaviors. Every phase is independently verifiable, and the shared core arrives *inside* Phase 1 rather than as a dead first layer.

**What makes a phase a good phase** (an INVEST-style check, adapted to AI-session phases):

- **Independent** — minimal back-references to phases that don't exist yet.
- **Valuable / verifiable** — it ships or demos usable value where it can, and at minimum can be exercised end-to-end against real inputs (e.g., integration tests calling real endpoints).
- **Testable** — it covers a **defined subset of the PRD's acceptance criteria** (list them by label — this is the contract that defines "done"), and each is verifiable by tests after the phase, without later phases.
- **Small** — it fits one focused AI session (Step 1).

**Size every phase, not just the PRD (the per-phase sizing gate):**

Drafting the seams is not the end of Step 2. Before moving on, apply the Step 1 sizing test to **each candidate phase individually**, with the same skepticism you applied to the whole PRD: walk through that phase's implementation mentally — the capabilities it holds, integration points, criteria and tests, likely mid-implementation investigation (see Session Capacity Calibration below for the current anchors) — and ask whether *it* fits one session. Any phase that fails gets cut again at a real seam, and the check repeats until **every phase in the plan passes**. The gate runs in both directions: adjacent phases that together still fit one session, with none of the seams in the calibration's "Cut at real seams" list between them, merge. The seam list earlier in this step says where to cut once cutting is needed; it is not a reason to cut.

**A fresh plan is flat.** The finished plan for a PRD is a flat, execution-ordered list of phases, `1` to `N`, each one session. A candidate phase that needs further cutting becomes two phases at the same level — a session-sized, independently verifiable slice is the definition of a phase, so it *is* one. Never write a split record at planning time, even when the user named a group of work up front ("Phase 2 is the build") — number the group's phases in sequence and let each one's title say which part of the group it builds. Depth appears only later, when a phase that is already referenced turns out too large (see "Splitting a Phase Already in the Plan"), because lettered children keep every existing id valid.

Do not split for safety margin. An extra phase is not free — it costs a full session's fixed overhead — while a phase that turns out too large can be re-split in the same chat, keeping the work already built. So when a phase reads as borderline, **keep it whole**.

**Phase count is an output, not a target:**

- A typical PRD splits into **2-4 phases**. A large one can honestly need more, but past about six, look for neighbors that together still fit one session and merge them before declaring.
- The red flag is **phases thinner than session capacity requires** — slivers that would each finish with most of a session's capacity unused. Merge them. Don't compress honestly session-sized phases to hit an aesthetic count either.
- A stubbornly enormous count *can* mean the PRD is oversized, but reopening a stakeholder-settled PRD is a rare last resort, not the default. When the phase count runs well past the band in `initiative-breakdown`'s "PRD Size Calibration", say so in one line of the declaration, with a recommendation to re-cut the PRD into several with `initiative-breakdown` — then finish the split anyway. Whether to reopen the PRD is the user's decision, not a reason to stop.

**When a clean split is hard — do your best before pushing back.** Phasing happens *after* the PRD has usually been hammered out with stakeholders, so reworking it is expensive and frequently off the table. Your job is to **make the split work**, not to bounce it back. If no cut gives every phase standalone end-user value, fall back in this order:

1. **Reach for more techniques before concluding it can't be split** — happy-path-first workflow steps, simple-vs-complex, defer-performance, a spike for the genuinely unknown part, business-rule or data variations. Most "unsplittable" PRDs simply haven't been viewed through enough of these lenses.
2. **Accept an independently *verifiable* phase even when it isn't independently shippable.** A phase you can build and confirm by tests — and that later phases build on — is a good phase even if you wouldn't deploy it to end users on its own (a foundational engine/data slice behind a walking skeleton is the usual case). Verifiability is the floor; standalone user value is the ideal, not a hard gate.
3. **Grow the first phase** to absorb a tightly-coupled core rather than manufacturing a phase with nothing to verify.

Only in **genuinely extreme cases** — where even sensible build-ordering leaves every phase circularly depending on the others — surface that the PRD may be too tangled to phase, and talk it through with the user (which may or may not involve revisiting the PRD). This is the one place in this skill where stopping with a question is right, because the answer may be to change the PRD, and that is not the session's call. Reconsidering the PRD is the rare exception, not a routine escape hatch.

The one thing to keep avoiding is **slicing horizontally** (all-schema → all-endpoints → all-UI), where no phase can be verified or shipped on its own — if you catch yourself there, re-cut vertically.

> **Where this guidance comes from.** These are long-standing, widely-taught delivery practices, not local invention: *vertical slicing* and the *INVEST* criteria for a good slice (Bill Wake); the *story-splitting patterns* — workflow steps, business-rule and data variations, simple/complex, defer-performance, spike (Richard Lawrence / Humanizing Work); the *walking skeleton* (Alistair Cockburn); and *tracer bullet development* (Hunt & Thomas, *The Pragmatic Programmer*). Phases here are AI-session-sized rather than sprint-sized, but the "ship a thin vertical slice, never a horizontal layer" principle is identical.

### Step 3: Decide the Split and Declare It

Write the split up in the response **as a decision, then proceed to Step 4 in the same turn.** Do not end the turn to ask whether to split, whether the recommended cut is acceptable, or which of several cuts the user prefers. The methodology's rule for predictable questions applies (`implementation-lifecycle`: never stop to ask when you are ≥90% confident of the answer), and "should I split as recommended?" is the canonical predictable question — the recorded answer is yes, every time, and every time the session stopped to ask it the answer arrived hours later. If two cuts are genuinely close, pick the one that flows most logically (below) and say in one line why; the user redirects after the fact if they disagree, and a redirect costs a few minutes of rewriting markdown, or one commit to revert.

The declaration is a structured write-up the user can check at a glance. For each phase include:

- **Id and title** — `1`, "Notification event pipeline". Ids per "Phase Identifiers and File Layout."
- **Scope** — which acceptance criteria from the PRD (or from the parent phase, when splitting a phase) this phase covers, by label.
- **Out of scope for this phase** — what's deferred to later phases.
- **Dependencies** — the earlier phases this one directly needs, by id, each with what it needs (`1 (the notification records)`), or "None". See "Name every dependency, and only real ones" below.
- **Model tier** — `demanding`, `standard` or `mechanical`, with the reason for a demanding or mechanical phase ("Model Tier").
- **Brief rationale** — one line on why this cut.

**Every criterion lands in exactly one phase.** Before declaring, check that the phases' lists together hold every criterion in the PRD exactly once, retired labels and fully superseded criteria excepted (when splitting a phase: every label on the parent). A criterion no phase lists is scope the plan has silently dropped, and one listed twice has no phase that must prove it. A criterion that could only be verified once two phases exist means the cut is wrong; re-cut. Two kinds of criterion legitimately cross a seam:

- **A compound criterion** — two outcomes that could each be verified alone, joined in one sentence ("by email and in-app") — when the right cut separates them. Split it in the PRD into two criteria that together say exactly what it said: retire its label, leaving it in the PRD as `AC-X-03 — retired, split into AC-X-09 and AC-X-10`; give the two the next free numbers (`prd-writing-standards`, "Stable Acceptance-Criterion Labels"); and update anything that cites the old label. A `Replaces:` line on the old criterion goes to whichever new one covers that part, or to both (`prd-writing-standards`, "When Later Work Changes an Earlier Criterion"). That changes the wording, not the intent, and the PRD edit rides in the phase documents' commit.
- **A cross-cutting criterion** — a constraint on everything the PRD builds rather than one capability ("every page requires sign-in"). The first phase that can verify it owns it; each later phase whose work it constrains also lists it as `AC-SEC-01 (also applies to this phase's work)` and proves it for what that phase adds.

A completion phase added after the plan closes also lists criteria it does not own, as `AC-RET-03 (completes it; owned by phase 2)`, or `AC-RET-03 (amended 2026-10-27; owned by phase 2)` in a feedback phase ("Completion Phases"). That is not a third exception: the owning phase still holds each one.

**Number phases in the order they will actually be executed.** The default execution model is strictly sequential: phase 1 is implemented, tested, and verified working before phase 2 begins, and so on, one phase per session, in id order (children in their parent's slot). So the numbering is not merely *a* valid ordering — it is **the** order the work will proceed in, and it must be the order a sensible engineer would naturally proceed in. Run four checks before declaring the split:

1. **Dependencies point backward.** A phase may only depend on phases earlier in the sequence — if your draft has "Phases 4 and 7 must complete before Phase 3," the numbering is wrong; renumber so every dependency points backward.
2. **Sequential walkthrough.** Mentally execute the plan in order. At each phase ask: with only the earlier phases built, does everything this phase needs already exist, and can it be built and verified right now? If at any step the honest answer is "I'd actually do X first," the numbering is wrong — fix the numbers, don't note it as an aside. The sequence must read as the natural way to build the system at every step, not just a dependency-valid sort.
3. **No stops for a person.** At each phase ask: would it wait on anyone, or on a merge? A wait a person can clear before or after the build goes in the technical design's Delivery section, and a criterion that causes one is fixed in the PRD (`prd-writing-standards`, "Criteria Describe What Is Built"). The phase that finishes work Delivery names under Early merges gets an `**Early merge:**` line; the plan adds none of its own. A stop Delivery lists under Planned stops or Hands-on work stays, and the phase that waits on it gets an `**Attended:**` line. A phase document's summary and notes add no stop either: no deploy, merge, wait or step for a person that Delivery does not list.
4. **Hands-on work comes first.** Work the Delivery section lists under Hands-on work goes in the earliest phases its dependencies allow, each marked with an `**Attended:**` line, so every phase after the last attended one runs with nobody there.

**Name every dependency, and only real ones.** A phase depends on an earlier one when it needs something that phase builds (a data model, an interface, a service an early merge deployed), reworks something that phase also changes (the same function, or the same part of a screen, table or message, so its work has to start from that phase's version), or can only be verified once that phase's early merge has landed. Two phases that only add their own entries to a file both touch (a route table, a registry, a numbered migration list, a shared test fixture) do not depend on each other. List exactly the real dependencies, by id, with what is needed; write "None" when a phase needs nothing earlier, even late in the plan. The list holds ids, each with what is needed, or the one word None: no note on ordering, and no mention of a phase it does not depend on. Never write "all earlier phases", and never list a phase just because it comes first.

The plan still runs in order, one phase at a time. The dependency lists say which phases could safely run at the same time: two phases can when neither depends on the other, directly or through other phases, and every phase each depends on is closed. So once the lists are written, take each pair with no dependency between them and ask: built from the same starting code, neither seeing the other's work, would each still be right once both are in? If not, one reworks what the other changes, and the later one gets the dependency. Running any at once is the user's call. It weighs on the split only as Step 2 allows, between cuts close in quality: never add a phase, take a weaker seam or change the order for it, and someone following the numbers in order must always be doing the right thing.

When dependencies leave several orderings valid, pick the one that flows most logically — foundation before dependents, core workflow before variations and polish — and among equally logical orders, put the phase that delivers or de-risks the most first.

### Step 4: Write the Phase Documents

Create one document per phase in the PRD's directory, named and placed per "Phase Identifiers and File Layout" (see `prd-writing-standards` for the directory convention):

```
docs/prds/{prd-name}/               ← or docs/changes/{prd-name}/
  phase-1-{short-name}.md
  phase-2-{short-name}.md
  phase-3-{short-name}.md
```

A phase doc is a **scope-setting overlay** on the parent PRD and the single technical design. It is NOT a mini-PRD and NOT a mini technical design. It does NOT duplicate content from the parent documents.

**Why no duplication:** if the PRD or technical design changes later, duplicated content drifts out of sync. The PRD and technical design remain the single source of truth; phase docs only add what's specific to scoping that phase.

Each phase doc should contain:

- **Pointer to parent documents** — explicit paths to the PRD and the technical design. If helpful, name the specific technical-design section headings this phase implements (don't copy them). A child phase also names its parent phase doc.
- **Repositories it changes** — when the technical design puts any of this phase's work outside the PRD's own repository, a `**Repositories:**` line beside the pointers names every repository the phase changes, separated by commas: `**Repositories:** acme/returns-api, acme-labs/storefront`. Name each by its address path, never a folder name or a path on one computer:
  - **The address path** is the part of the repository's remote address after the host, without `.git`: `git@github.com:acme-labs/storefront.git` gives `acme-labs/storefront`.
  - **Read it** from the repository's checkout (`git remote get-url origin`), or else from an address the PRD or technical design writes out. When neither gives it, write the best-supported address and add a technical assumption to the PRD's assumptions register (`assumptions-document-writing`) naming the phase, saying no checkout or written address was available, and saying the checkout's `origin` settles it. The entry rides in the phase documents' commit. Then carry on.
  - **Put the host in front**, as `<host>:<path>`, only when two of the PRD's repositories share an address path on different hosts. Use the host's real name, never an SSH alias (`ssh -G <alias>` gives the real one).

  The PRD's repository is listed only when the phase changes code in it. A phase that changes only the PRD's repository gets no line, so a single-repository PRD's phase docs never carry one. Tools that run a phase across several repositories read this line to set each one up, so it names only the repositories the design puts this phase's work in. A split record keeps its line; each child gets its own line for its own work, because tools don't pass a parent's line to its children.
- **Attended** — when the phase does hands-on work, or waits on a planned stop, that the technical design's Delivery section lists, an `**Attended:**` line beside the pointers says what needs a person or a desktop application. Tools that run phases unattended read this line to warn the user before the build starts.
- **Model tier** — a `**Model tier:**` line beside the pointers on every leaf, saying how capable a model its build needs: `demanding`, `standard` or `mechanical`. "Model Tier" below has the test for each and the form of the line. A split record carries none: when a phase is split its line is dropped, not moved to a child, and each child is judged on its own.
- **Summary** — 1-2 sentences on what this phase delivers, **in plain English**. Write it for a smart reader who wasn't part of the project: no undefined project shorthand, actors and direction named ("the correction package we hand to Vendor X," not "Correction Handoff"), and nothing claimed beyond what the phase's acceptance criteria actually require. This is the same standard as `prd-writing-standards` → "Plain English for Readers Outside the Project"; the Summary is a gloss on the criteria, so check it against them and confirm it neither overclaims nor underclaims.
- **Acceptance criteria covered** — list which criteria from the parent PRD are in scope, **by label** (e.g., "AC-REV-01, AC-REV-02, AC-GRP-07"). **Don't re-state the full criterion text** — the implementing AI reads the full PRD before building, and duplication invites drift. The implementer's stale-phase-doc check catches drift between these references and the current PRD.
- **Out of scope for this phase** — what's deferred to later phases.
- **Phase dependencies** — the earlier phases this one directly needs, by id, with what it needs from each, or "None".
- **Phase-specific implementation notes** — only if there's something unique to this phase that isn't already in the parent technical design.

**Leaf template** (copy this skeleton — every section is one or two lines):

```markdown
# Phase {id}: [Short title]

**Parent PRD:** [path to {prd-name}-prd.md]
**Technical design:** [path to technical-design.md] — relevant sections: [heading(s)]
**Parent phase:** [path to phase-2-{short-name}.md] — omit unless this phase is a child of a split record
**Repositories:** [address paths, comma-separated] — omit when this phase changes only the PRD's repository
**Early merge:** [target branch, and the criterion it serves] — omit unless this phase finishes work the technical design's Delivery section names for an early merge
**Attended:** [what needs a person or a desktop application] — omit unless this phase does hands-on work, or waits on a planned stop, that the technical design's Delivery section lists
**Model tier:** [demanding, standard or mechanical] — [the reason, for demanding or mechanical; see "Model Tier"]

## Summary
[1-2 sentences on what this phase delivers — plain English, no undefined project shorthand.]

## Acceptance criteria covered
[Parent-PRD AC labels only — e.g. AC-XXX-01, AC-XXX-02, plus `AC-XXX-05 (also applies to this phase's work)` for a cross-cutting criterion an earlier phase owns (Step 3). Do not restate the text.]

## Out of scope for this phase
[What's deferred to later phases.]

## Phase dependencies
[Each earlier phase this one directly needs, by id, with what it needs from it — or "None."]

## Phase-specific notes
[Only if something is unique to this phase and not already in the technical design. Omit this heading entirely if there's nothing to add.]
```

**Filled-in example:**

```markdown
# Phase 1: Event pipeline

**Parent PRD:** docs/prds/user-notifications/user-notifications-prd.md
**Technical design:** docs/prds/user-notifications/technical-design.md — relevant sections: "Event ingestion", "Data Models"
**Model tier:** standard

## Summary
Ingest domain events and persist them as notification records. No delivery channels yet.

## Acceptance criteria covered
AC-EVT-01, AC-EVT-02, AC-EVT-05

## Out of scope for this phase
Email and in-app delivery (Phase 2); user notification preferences (Phase 3).

## Phase dependencies
None.
```

(The example omits "Phase-specific notes" because there's nothing phase-specific to add — that's the norm, not an oversight. It has no `**Repositories:**` line because all its work is in the PRD's repository; the completion phase template below shows one.)

**Split-record template** — what a phase's own document becomes when the phase is split (see "What happens to a phase's document when the phase is split"):

```markdown
# Phase 2: Delivery channels — split into 2a-2b

**Parent PRD:** [path]
**Technical design:** [path] — relevant sections: [heading(s)]
**Repositories:** [unchanged — omit if it had none; each child names its own]

## Summary
[Unchanged from before the split.]

## Split into
| Phase | What it does | Depends on |
|---|---|---|
| [2a email channel](./phase-2a-email-channel.md) | Send stored notifications by email, retrying when the provider is down. | 1 (the notification records) |
| [2b in-app channel](./phase-2b-in-app-channel.md) | Show the same notifications inside the app, marked read when opened. | 1 (the notification records); 2a (the retry queue) |

Split 2026-09-12 when its build began: email's retry queue has to be built and verified before in-app delivery reuses it. [One line; no narrative.]

## Acceptance criteria covered
[The parent's labels, unchanged. Each appears in exactly one child, with Step 3's two exceptions.]

## Out of scope for this phase
[Unchanged.]

## Phase dependencies
[Unchanged.]
```

Add an `Owner` column to the `## Split into` table only when different people run different children. Everything the parent carried beyond these sections — "Carried forward" items, notes, work state — moves to the child that will build it; its tier line is dropped.

**If the split is also recorded in a cross-phase plan table** (`project-plan.md` or any table that lists every phase), keep that table to top-level ids with a **"What it does"** column of one plain-English sentence each and a **"Depends on"** column — see "The cross-phase plan table" above. A split parent's row gains a clause naming its children ("split into 2a email, 2b in-app").

**Leave out the fluff.** At creation, a phase doc is a pointer, not a document of record. Do **not** include: restated acceptance-criteria text, copied or paraphrased technical-design content, background or motivation (that's the PRD's job), estimates of human effort or time, status/owner/date boilerplate, or a narrative defending the split (that was the Step 3 declaration; the split record's one dated line is the whole exception). If a section has nothing phase-specific to say, drop the heading — a row of "N/A" is itself fluff. A typical phase doc **starts at** 10-20 lines; if yours is longer at creation, you're probably duplicating a parent document. Growth *after* creation is different: work routed in from other phases ("Carried forward from Phase N" sections, per the No Loose Ends discipline in `implementation-lifecycle`) is legitimate content, and on a long project it can grow the doc considerably — that's the doc doing its job as the ledger for its phase, not fluff.

### Step 5: Hand Off

What happens after the documents are written depends on who invoked this skill. In every case, **do not implement inside this skill**, and the documents are staged and validated per `pre-commit-validation`. Invoked directly, that happens here, and they are committed by default, but pushed only under live user authorization ("Who Commits"); when they ride an implement session's changeset, they are committed at its wrap-up under that chain's default (`pre-commit-validation`, "Who Commits").

**Name the technical design's "Before the build" items** (its Delivery section) to the user, as actions to finish before the first phase starts.

**Called from an implement session** (`implement-from-requirements` sized the work at its Phase 2 and delegated here, or the phase being built turned out too large mid-implementation): return to that skill. **It continues in the same chat with the first phase of the new plan** — phase 1 when a whole PRD was split; the first child when a phase was re-split at sizing time; mid-implementation, the child that holds the work already in progress. The context that session loaded is exactly what that phase needs, and the phase is session-sized by construction, so a fresh chat would only re-read the same documents. The new phase docs ride in that session's changeset. This skill produces no prompt in this case; the implement session's wrap-up produces the next phase's prompt via `continuation-prompt`.

**Invoked directly by the user** (`/phase-split` on a PRD, or on a phase the user already knows is too large): this chat's purpose was planning, so stop after the documents are written. Tell the user the phase docs are created and committed (or staged with the message, when the user said not to commit); push only under live user authorization; then provide a copy-paste prompt for the first leaf's chat using `continuation-prompt` (it owns the chat-name line, the lineage block with the PRD and phase by full title, the ordering, and the rule that the prompt points at the phase doc rather than restating it); the prompt is valid once that commit lands. Shape, abbreviated:

> Phase documents created:
> - `docs/prds/user-notifications/phase-1-event-pipeline.md`
> - `docs/prds/user-notifications/phase-2-delivery-channels.md`
> - `docs/prds/user-notifications/phase-3-preferences.md`
>
> To start Phase 1 in a fresh chat, paste this prompt:
>
> > ph1 userN impl
> >
> > In service of: User Notifications (PRD)
> >   Phase 1 — Event pipeline
> >   This chat: implements it.
> >
> > Use the `implement-from-requirements` skill. Implement `docs/prds/user-notifications/phase-1-event-pipeline.md`. The parent PRD is `docs/prds/user-notifications/user-notifications-prd.md` and the technical design is `docs/prds/user-notifications/technical-design.md`. Work in the PRD's worktree `<org directory>/.worktrees/prd-user-notifications/<repo>`, on branch `prd/user-notifications`, creating it if this is the first phase (`engineering-principles`, "One Branch for a Split PRD"). First: read all three, then size the phase.
>
> Valid now: the phase docs are committed (`a1b2c3d`).

---

## Model Tier

Every leaf carries a `**Model tier:**` line saying how capable a model its build needs: `demanding`, `standard` or `mechanical`. It is a recommendation to whoever starts the phase's session, a person or a tool that runs phases, and they map each tier to the models they have. The line never names a model, a vendor or an effort setting.

*Operator note:* a skill cannot set the session's model or effort. Whoever starts a phase's session passes the model for its tier explicitly every time: a session started with no model given takes the model of the chat or tool that started it, so a standard phase can run on the most expensive model. Start a build at high effort. When the tool that starts the session may ignore the effort it is given, check the effort the new session runs at: a change made after it starts takes effect only from its next turn, after the first turn has read the plan and sized the work.

Judge the tier once the cut is final, one phase at a time, in this order: demanding, then mechanical, otherwise standard. The tier never changes the cut: never split or merge phases to get one.

### Demanding

A phase is demanding only when both of these are true. Either one alone does not make it demanding.

**1. It is hard to get right.** One of the acceptance criteria the phase owns or completes requires one of the things below; a criterion listed as `(also applies to this phase's work)` does not count. The criterion is the test: "a payment that is retried charges the card once" is a criterion that requires handling repeated work, and a phase whose code merely uses a queue, with no criterion about work arriving twice, has nothing here.

| Hard thing | A criterion requires it | Not this |
|---|---|---|
| **Concurrent or repeated work** | A correct result when two things change the same state at once, or when the same work arrives twice: locking, retries, idempotency, ordering. | A queue or scheduled job used the way the codebase already uses one. |
| **Rules that interact** | An outcome that depends on several rules combining (precedence, overrides, proration, time zones), where the criteria name outcomes without listing every combination. | One rule applied the same way everywhere. |
| **A decision the design left open** | A result whose data model, interface or approach the technical design does not settle, so the build has to choose it. | Building what the design already specifies. |

**2. Getting that criterion wrong is costly.** The work the criterion covers does one of these:

- **Money:** it computes or moves what someone is charged, paid or owed. Showing an amount computed elsewhere is not this.
- **Access:** it decides who may see or change something. A new screen under an access rule that already exists is not this.
- **Lost or corrupted records:** a wrong result loses or corrupts records the business relies on (a stock count, a booking, a table migrated in place), and running it again does not put them right. Adding a table or a column, or a backfill that can be re-run, is not this.
- **Built on:** it chooses a data model or an interface the technical design did not specify, and a later phase or a system outside this PRD is written against that choice. A later phase using what the design already specified is not this.

Size is not part of the test. Neither is being the first phase, having many criteria, or using a library new to the codebase.

### Mechanical

A phase is mechanical only when every one of these holds:

1. **It repeats a worked example.** The same kind of thing already exists in the repository, or an earlier phase of this plan builds it first, and this phase is that pattern with new names. You can name the example by path or by phase id.
2. **Nothing is left to decide.** The example and the technical design settle every structure, name and behavior.
3. **A direct test proves each criterion** (given this input, expect that output), and none of them requires a hard thing from the table above.
4. **It only adds.** It changes no behavior that existing code relies on, and whatever a later phase uses from it has the shape the example already set.

### Standard

Everything else, and the answer whenever either test is in doubt. Most phases are standard: one capability built from a settled design and proved by ordinary tests.

### The line

A demanding line names the criterion, the hard thing and what makes it costly; a mechanical line names the example it repeats; a standard line has no reason:

```markdown
**Model tier:** demanding — AC-PAY-04 requires one charge when a payment is retried (repeated work; money)
**Model tier:** mechanical — repeats phase 3's table import (`src/imports/orders.py`) for three more tables
**Model tier:** standard
```

| Phase | Tier | Why |
|---|---|---|
| Charge a card with retries; a criterion says a retried payment charges once | demanding | Repeated work, and it is money |
| Role rules where a team override beats an organization default; the criteria give outcomes, not every combination | demanding | Rules that interact, and they decide access |
| An event schema the design leaves to the build, read by three later phases | demanding | A decision left open, and later phases are written against it |
| Reserve stock at checkout; a criterion says two buyers cannot both get the last item | demanding | Concurrent work, and a wrong result corrupts the stock count |
| Send notifications by email with a retry queue a later phase reuses; a criterion says an outage never sends twice | standard | Hard, but a duplicate email is cheap, and the design specified the queue |
| Show an order total that the pricing service computes | standard | Touches money, with nothing hard in it |
| The first phase, standing up the shared data model the design specifies | standard | Nothing hard: the design made the decisions |
| Three more table imports, built the way phase 3 built one | mechanical | Same pattern, nothing to decide, direct tests, and the tables have the shape phase 3 set |

---

## Session Capacity Calibration

The sizing test used throughout this skill — *can I hold the full design coherently while I build, test, and verify it in this run* — is deliberately model-relative, so it never needs revision as models improve. This section holds the part that **does** age: the concrete anchors for what "one session" reliably carries with current models. **When models and harnesses improve, this section is the only thing to revise; nothing else in this skill, and nothing in `implement-from-requirements`, states capacity numbers.**

A phase sized for reliable single-session completion looks like:

- **One coherent capability, end to end.** Something a reader can name in one sentence ("send stored notifications by email, retrying when the provider is down"), built through every layer it needs. That is the unit, not a file count: forty files of mechanical change are easier than three files of concurrency, and a count tells you neither.
- **Every acceptance criterion machine-verifiable in the session** — a test, build, or script the session itself runs. Often 5 to 15 criteria. A criterion only a person can check does not belong in the PRD (`prd-writing-standards`, "Criteria Describe What Is Built"): reliability tracks how much of the work the session can verify as it goes, more than how big the diff is.
- **The session holds the whole design in its context.** It decides, builds and verifies without leaning on compaction to remember what it decided.
- **Measured anchor (September 2026, Opus 5.5 in Claude Code):** two phases of one production PRD each landed in a single implement chat at about 200 files and 20,000-26,000 added lines, about 60% of it tests, a dozen-plus criteria each. Both went live the same day after the session's own review passes, with a handful of follow-up fixes in the days after. Those chats split the build across several helper agents and integrated the results. That is two observed successes, not a measured limit or a dependable rate, and no phase this size has yet been seen to overrun. A session that does all of the building in its one context may carry less and has no measured anchor yet: size it by the capability test alone. A walkthrough well past the measured size, or one that holds a second, unrelated capability, is two phases.

**Size for the dependable case.** A model completes much larger tasks some of the time than it completes reliably. Plan for the reliable case and treat anything beyond it as upside.

**Cut at real seams, not at a size.** The boundaries worth a new session are where the work genuinely changes: a second, unrelated capability; an early merge the technical design's Delivery section names; a point where what comes next depends on what the first part shows. Reaching a size limit is not a seam.

**Every phase has a fixed cost, so over-splitting is the failure to guard against.** Each phase pays to reload the PRD and design, run the review and test-hardening passes, run the full suite: hours per phase in the measured sessions, plus a design spread across more chats and more documents to keep in step. On real plans sized under the earlier, much smaller anchor, the failure was too many phases (one PRD reached 291 phase documents, and another put 25 criteria into 21 phases), not phases that overran. A phase that does turn out too large is split in the same chat by "Splitting a Phase Already in the Plan", keeping the work already built. So when a phase is borderline, keep it whole.

**Human review is a different limit.** Line-by-line human review finds far fewer defects past a few hundred lines per sitting. That limits how a phase's change is presented for review, not how much one session can build: when a team requires a person to read every line, present the phase as several smaller commits rather than cutting it into more sessions.

---

## Splitting a Phase Already in the Plan

Sometimes a phase that looked session-sized turns out not to be — `implement-from-requirements` discovers it at sizing time, or mid-implementation when the work keeps growing. The original split was an estimate; revising it is normal, not a failure. This works the same at every depth: a top-level phase gets lettered children, a level-2 phase gets numbered children, and so on down.

The procedure is the same as a fresh split, scoped to what's left:

- **Scope = the phase's remaining work only.** Anything already implemented and verified stays done — don't re-plan it. If implementation is partially complete, the first child picks up exactly where the work stopped, and its doc says so. "Remaining work" means the work the phase was already scoped to carry — a split never converts mid-implementation discoveries into new phases. Discoveries go through the Materiality Gate and disposition rule (`implementation-lifecycle`); most are dismissed or filed, not phased.
- **The children take the next depth down; every other id in the plan stays put.** Phase `2` becomes a split record and its work lands in `2a`, `2b`, …, executed in letter order in the slot where `2` sat. Phase `2a` splits into `2a1`, `2a2`, …. Plan tables, other phase docs' dependency lines, and references already made in commits, chat names, and people's heads all stay valid, because no existing id changes. The one exception: a split whose ids nothing references yet — typically the plan you wrote earlier in this same session — is simply corrected in place, as flat siblings at the same depth. Never append the remainder as new trailing siblings and never renumber a referenced plan.
- **Convert the parent's document into a split record** per "Phase Identifiers and File Layout," moving its carried-forward items and work state into the specific children that will build them.
- **Give every child its direct dependencies** per Step 3, including phases outside the parent, in its doc and in the `## Split into` table. A later phase that depended on the parent keeps `2` unless it needs only one child; then narrow it to that child (`2a (the retry queue)`). A dependency on `2` is met only when every child of `2` is closed.
- **Update every surface that lists the phases** — the other phase docs' dependency lines and any cross-phase plan table — so the split stays coherent.
- **Same decide-and-declare rule as Step 3.** State the cut, write the docs, continue. Do not stop to ask.

Execution-order rules still hold: a child may only depend on phases earlier in the sequence, and the revised sequence must still pass the sequential walkthrough from Step 3.

---

## Completion Phases

`delivery-audit` adds completion phases once every planned phase of a PRD has closed and some criterion turns out not fully built, and `test-audit` adds one for a criterion it later finds unbuilt or broken past a small fix. `assumptions-document-feedback` adds one, a **feedback phase**, when stakeholder feedback changes or adds criteria after every planned phase has closed, and `implement-from-discovery` adds one, a **fix phase**, for a fix it was asked to build that is too big for one session (its Phase 4). They exist only once every planned phase is closed; before that, a gap, a feedback change or a fix goes into the next open planned phase as carried-forward work. The one exception is a feedback change or a fix that finds every open planned phase already being built: it gets a feedback or fix phase at the end, because a phase whose session is running would close without it. This section owns their form; the skill that adds one decides what goes in it. A completion phase is an ordinary leaf: `implement-from-requirements` builds it, verifies it and writes its Closed line, and it gets a `**Model tier:**` line by the same test as any phase ("Model Tier"). It differs from a planned phase in four ways.

- **It goes at the end, as the next top-level id.** After phases 1 to 6, the first completion phase is phase 7, the next phase 8. Nothing already in the plan changes id. The rule against appending trailing siblings is about a phase's remainder, which a completion phase is not; an unsplit PRD's first completion phase is phase 1, listing each criterion as `AC-RET-03 (completes it)`, and from then on the PRD has a plan and closes like a split one. The phase that owns each criterion keeps its Closed line, and an unsplit PRD keeps the one under its title, because that line records what its session built, and removing it would send the next build back into finished work.
- **It completes criteria; it does not own them.** Each is listed as `AC-RET-03 (completes it; owned by phase 2)` under "Acceptance criteria covered", or, in a feedback or fix phase whose criterion was amended, `AC-RET-03 (amended 2026-10-27; owned by phase 2)`. The criterion stays with its original phase, so every criterion is still in exactly one phase. The build proves the whole criterion, not only the missing or changed part. The one criterion a completion phase owns outright is one the feedback or the fix added, listed by its label alone.
- **Its top says where it came from,** so no one mistakes it for planned work: an `**Added by delivery audit:**`, `**Added by test audit:**`, `**Added by stakeholder feedback:**` or `**Added by implement-from-discovery:**` line above the parent pointers, and, in a plan table, the same words opening its What it does sentence.
- **It carries what started it,** one line per criterion, so the build starts from that instead of auditing again: "What the audit found missing", or, in a feedback phase, "What the feedback changed", saying what changed and pointing at the stakeholder's words, or, in a fix phase, "What the fix found broken", with what the fix serves (its ticket, incident or report). That is the record of what started the phase, not restated requirements.

Gaps too big for one session are cut into several completion phases by the usual sizing (Step 2). Completion phases added together get their dependencies by Step 3's rule like any phases, including their dependencies on each other. A completion phase that turns out too large mid-build is re-split like any phase, and each child carries the marker line. A completion phase never holds anything but gaps, or, in a feedback or fix phase, the criteria the feedback or fix changed or added: no improvement, refactor or test work. Phasing still delivers only the scope the PRD states.

**Completion phase template:**

```markdown
# Phase 7: Complete multi-item returns and the refund method

**Added by delivery audit:** 2026-10-18, after every planned phase closed. It builds what earlier phases left out of the criteria below.
**Parent PRD:** docs/prds/customer-returns/customer-returns-prd.md
**Technical design:** docs/prds/customer-returns/technical-design.md — relevant sections: "Return submission", "Confirm screen"
**Repositories:** acme/returns-api, acme-labs/storefront
**Model tier:** standard

## Summary
Let one return cover several items, and show the refund method before the customer confirms.

## Acceptance criteria covered
AC-RET-03 (completes it; owned by phase 2), AC-RET-07 (completes it; owned by phase 4)

## What the audit found missing
- **AC-RET-03:** `returns/submit.py::create_return` in returns-api takes one item, and the return form posts one.
- **AC-RET-07:** the confirm screen (`web/confirm.tsx` in storefront) never shows the refund method.

## Phase dependencies
2 (return submission); 4 (the confirm screen)
```

---

## Rules and Constraints

### DO

- Confirm the work is genuinely too large for one AI session before splitting — don't manufacture phases.
- Size by AI-session capacity, not human calendar time.
- Use the word "phase," not "story" or "ticket."
- Find seams where each phase is independently buildable and testable.
- Size **every candidate phase individually** against the Session Capacity Calibration anchors: cut at a real seam until each fits a session, and merge neighbors that together still fit with no real seam between them — a borderline phase stays whole. Phase count is an output, not a target.
- Map each phase to a defined subset of the PRD's acceptance criteria, referenced by label, so that every criterion (when splitting a phase, every label on the parent) lands in exactly one phase; Step 3 has the two exceptions.
- Number phases in the order they will actually be executed — sequentially, each built and verified before the next starts. Dependencies may only point backward, and the sequence must survive the sequential walkthrough: the natural build order at every step, not just a dependency-valid one.
- Name each phase's direct dependencies by id, with what it needs from each, or "None" — in its phase doc, its split record's `## Split into` table, and any plan table — so the dependency tree is readable at a glance.
- Use positional ids (`2`, `2a`, `2a1`) and the filename `phase-{id}-{short-name}.md`, one file per phase at every depth, all flat in the PRD directory.
- Give every leaf a `**Model tier:**` line, judged after the cut is final: standard unless both demanding tests hold or every mechanical condition holds.
- Decide the split, declare it in the response, and write the documents in the same turn.
- When splitting a phase already in the plan, convert its document into a split record and move its carried-forward items and work state into the children that will build them.
- Keep phase docs as thin scope overlays on the parent PRD and the single technical design **at creation** — later growth from work routed in by other phases is legitimate.
- Write each phase Summary — and any plan table's "What it does" column — in plain English a reader outside the project can follow, without claiming more or less than the phase's acceptance criteria.
- Hand off per Step 5: back to the implement session when called from one (it continues with the first leaf in the same chat); stop with a prompt for the first leaf when invoked directly.

### DO NOT

- Stop to ask whether to split, or which cut to use — declare the decision and proceed. The only question this skill ends a turn on is the extreme "this PRD may be too tangled to phase" case.
- Estimate work in human time ("a day's work," "a sprint") — the work happens in this session, not on a future calendar.
- Compress honestly session-sized phases to hit a small phase count, or pad the plan with sliver phases that would leave most of a session unused — the count follows from per-phase sizing, in both directions.
- Put an owner, a subject code, a track name, or anything but position in a phase id. Owners go in a table column; subjects go in the short-name.
- Write a phase as a heading inside another phase's document, or write a "plan" document that holds several phases as sections — one phase, one file, always.
- Write a split record at planning time, or report a plan as phases and sessions separately — a fresh plan is a flat list of phases, each one session; depth appears only when an already-referenced phase is re-split.
- Create phases to house work discovered mid-implementation — discoveries are dispositioned per `implementation-lifecycle` (most dismissed, some filed), never phased. Phasing delivers existing scope; it is not a place to put new scope. A completion phase is not an exception: it holds criteria the PRD already had that a closed phase left unbuilt or broken, or, in a feedback or fix phase, criteria the PRD was amended to state before the phase was written ("Completion Phases").
- Order the plan, add a phase or take a weaker seam for parallel execution — one phase at a time is the default, and how little phases overlap only tips the choice between cuts close in quality (Step 2).
- Split the technical design into per-phase designs — there is one design per PRD, referenced by all phases.
- Restate PRD acceptance criteria or technical-design content inside phase docs.
- Implement inside this skill — hand back to the implement session, or hand off to a fresh chat.

---

## Relationship to Other Skills

| Skill | How This Skill Relates |
|-------|-------------------------|
| `implementation-lifecycle` | The session discipline every build runs under. Phase documents are born here as thin overlays; under its disposition rule they become the place work a later phase's criteria need is carried forward to. Its "never stop to ask a predictable question" rule is why Step 3 declares instead of asking. |
| `implement-from-requirements` | The downstream consumer. Its Phase 2 sizing gate hands work here when it's too large (including a phase at any depth that turned out bigger than assumed); once the docs exist it continues with the first leaf in the same chat, and later leaves get one fresh chat each. It is always pointed at a leaf. |
| `prd-writing-standards` | Owns the `docs/prds/` and `docs/changes/` directory convention that phase docs live in, the `AC-<AREA>-<NN>` labels phase docs reference, and the plain-English readability standard that phase Summaries and plan tables follow. |
| `technical-design-writing-standards` | Defines the single technical design per PRD that phase docs point into by section heading — the design is never split or duplicated per phase. |
| `initiative-breakdown` | The same job one level up: it cuts an idea too big for one PRD into right-sized planned PRDs, reusing this skill's seam principles at PRD scale. Each planned PRD, once written, comes here to be split into phases. |
| `autonomous-design-refinement` / `implementation-readiness-check` | Should already have run against the PRD and technical design before this skill is invoked — this skill assumes the requirements are implementation-ready, it just decides whether they're too large for one session. |
| `delivery-audit` | Checks that a finished PRD's criteria are built, and adds a completion phase in this skill's form ("Completion Phases") for each set of gaps. The one-phase-per-criterion rule is how it names the phase that owns each gap. |
| `assumptions-document-feedback` | Gives stakeholder feedback that changes or adds criteria a place in the plan: a carried-forward section in the next planned phase nobody is building yet, otherwise a feedback phase in this skill's form ("Completion Phases"). |
| `implement-from-discovery` | Places a fix it was asked to build that is too big for one session the same way: the next planned phase nobody is building yet, otherwise a fix phase in this skill's form ("Completion Phases"). |
| `test-audit` | Audits a finished phase or PRD criterion by criterion: a phase document's "Acceptance criteria covered" list is the scope of a phase audit, and the one-phase-per-criterion rule is what makes a PRD audit add up. |
| `continuation-prompt` | Produces the first leaf's copy-paste prompt when this skill was invoked directly: a chat-name line first (`ph2a1 …`), then the lineage block (PRD and phase by full title), pointers into the phase doc, valid once the phase-docs commit lands. |
