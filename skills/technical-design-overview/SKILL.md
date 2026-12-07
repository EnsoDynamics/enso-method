---
name: technical-design-overview
description: Create or refresh a self-contained HTML overview of a technical design for the technical person who reads it before the build. It shows how the new work runs step by step, then where its data lives, its interfaces, what it adds to run, the choices that are expensive to change, where it leaves the house standard, and what the design review concluded. Only what the design adds or changes is shown; a thin design gets a thin page that says so. Run after review-technical-design and before autonomous-design-refinement, and again whenever the design changes. Use when asked for a design overview, a walkthrough or workflow diagram of a design, or what a design actually does. A derived document for people, never an implementation specification.
user-invocable: true
---

# Technical Design Overview

A technical design is too long for a person to read in full, so its reader skims, and the choice they would have made differently goes past them. This page puts what that reader looks for in front of them in about five minutes: what the new work does when it runs, what its parts are called, where its data lives, and what will cost real work to undo. The design remains the specification. The HTML is a dated view of it; nothing is built from it.

## When it runs

- **Right after `review-technical-design` commits, before `autonomous-design-refinement`.** That is the reader's best moment: the design has been checked and nothing has been refined or built on it yet, so changing a store or a name is still cheap.
- **Again whenever its freshness check reports stale:** after design refinement, and after any later change to the design.
- **Every technical design gets one,** including a thin design and one the review skipped as following an established pattern. A reader who expects the page and finds none cannot tell "nothing to see" from "not done". Only a PRD with no technical design has no overview; say so in one line.

Making the overview changes nothing in the design. Something the design leaves out or gets wrong is reported at handover, not fixed here and not smoothed over on the page.

## Read and select

Read the whole technical design, the review's report (the body of its `technical design review` commit, from `git log`), the PRD where a term needs it, and the house engineering standards named on the project's `Engineering standards:` line, which say what counts as a departure.

**Show only what this design adds or changes.** The whole page is new work, so nothing on it describes the system as it stands. `kind` says which case this is: a new application, a new part of an existing one, or a change to one. Something already built appears in two ways only: as a name a new step reads, writes or calls, and as one muted step that places a change inside a flow the reader already knows.

**Show a choice when a competent engineer could have built it another way and undoing it after the build costs real work:** a data store, the identity or grain of its records, a public interface, a new service, job or queue, an outside provider, anything that accumulates data or that other code will come to depend on. A choice the house standard already makes goes into the one Technology sentence. What is cheap to change later stays in the design: error codes, retry timings, configuration names, test strategy, delivery steps.

**Always on the page, whatever that test says:**

- Every name this work introduces that other code or people will use: services, jobs, tables, entities and their key fields, endpoints, commands, events, queues. Names are expensive to change and the reader is judging them.
- Every departure from the house standard, with the requirement that needed it.
- Every outside service the work calls, marked when the call is paid.
- Everything the review swapped, every question it left for the user, and what it could not verify.

**State what was chosen, never what it beat.** A decision gives the choice, the constraint that decided it and what changing it later would take. No alternatives, comparisons or decision history, and no "not X" in the wording of a choice: "Reminders are sent by one nightly job", never "by a nightly job, not when each booking is made". The same holds for what the review changed: say what the design now does there and the defect that required it, without the choice it replaced.

**Never invent.** When the page needs something the design does not say, such as what a job costs to run or how its failure is seen, write "Not stated in the design" in that field and report it at handover.

## How it works comes first

It is the section the reader most needs and the one that goes wrong most easily, so write it before the rest.

**Everything in it is drawn in the order it happens,** by the renderer, from the parts and flows you write. It opens with one row for each flow: what starts it, what runs, what comes of it. Each flow below is then drawn the same way: the thing that starts it, the job it starts, and the steps in order, each beside what that step reads, writes or calls. Nothing is gathered up out of order, so a reader never meets "writes Postgres" without the step that says what is written and why.

**Declare each part once.** A part is anything a step runs in, reads, writes or calls: a job or service this design adds (under What runs), a store it adds or changes (under Where data lives), and each outside service or already-built part it uses. Each gets a name and what it is: "ECS Fargate task", "DynamoDB table", "Postgres database", "Text message API". An existing part this design changes says what changes, so the page does not show it as untouched. Steps then name parts by id, and the page labels every mention with what the thing is: "writes reminder | Postgres", never a bare table name the reader has to guess the home of.

**Give one flow for each thing that starts the new work:** a schedule, a person's action, an incoming request or event, another flow. Each flow says what starts it, the steps in order, and what is true when it ends. The starter is named as the mechanism it is ("EventBridge Scheduler schedule", "Cron entry on the app server", "Person, on the booking screen", "S3 upload event"), and so is the job it starts ("ECS Fargate task", "Lambda function"): which mechanism kicks the work off is what this reader looks for first. The end state is one short sentence, because it is also the flow's line in the opening rows.

**Each step is a sentence a reader new to the project could repeat back:** what is done, to what. The technology goes in the step's labels (which part does it, what it reads, writes or calls) and never stands in for the sentence.

**A name the design coined means nothing to this reader.** Designs name their own mechanisms (a ledger, a sweeper, a gate, a watermark) and use those names as if everyone knew them. The words a user of the product already uses (a booking, a class) are fine. For a coined name, say what the thing is or does in plain words where a flow first uses it: "the send log, a table with one row for each text sent", "a check that stops a run about to text the same resident twice". Often the plain words can replace the name outright. A definition is a clause, and a step that carries one may run a few words over; when the page is over its length, cut entries, never the definitions.

| Says nothing | Says what happens |
|---|---|
| Plan work from the database | Find every booking for a class that starts tomorrow and has had no reminder yet |
| Call the provider | Send each of those residents one text with the class name, time and room |
| Persist results | Record one reminder per booking, sent or failed, so tomorrow night's run skips it |

- **One step, one thing that happens,** in about 25 words. Three to eight steps make a flow a reader can hold. A longer one splits where one piece of work hands off to another, each half its own flow, joined by `starts`.
- **A branch earns its line when it changes what happens next** and the reader would ask about it: the provider is down, a limit is reached, the record already exists. Routine error handling stays in the design.
- **Say what is read or written, not only where.** Every touch on a store names the thing: the table, the item, the files, spelled as its entity is under Where data lives so the label links to it. "Writes Postgres" tells the reader nothing; "writes reminder | Postgres" does. For a call to a service, name the method when the service has more than one use here.
- **The first step is the first thing that happens.** A job that begins by recording that it started says so in words ("Claim tonight's run by writing its run row, so a second start that night does nothing"); a bare write to a table is never a step.
- **For a change to a flow already built,** show the steps this design adds or changes, with at most one existing step before and one after to place them. Never retell the existing flow.

## The other sections

- **Where data lives.** Each store this work adds or changes: what it holds, and why it is there in a clause. "House standard" is a complete reason; the full reasoning stays in the design. Then each new or changed entity with what it is and its key fields: its identity, what other records point at it by, and any field whose meaning hardens once data accumulates (a status, a unit, a timestamp's meaning). The remaining fields stay in the design.
- **Interfaces.** Each new or changed endpoint, command, event or message: its name, its kind and one line on what it is for. Request and response shapes go in the expandable `shape`.
- **What runs.** Each thing this adds that is deployed or billed: what kind of thing it is, when it runs, what it costs idle and per use, and how a failure is seen. How it works already shows what starts each one. A store that is billed states its cost on its own entry under Where data lives, not as a second entry here.
- **Expensive to change.** The choices that passed the test above, usually three to seven. Take them from the design's decisions and the one-way doors in the review's report.
- **Technology.** One sentence naming what it is built on and the standard that sets it, then each departure from that standard. With no house standard named, the standard is the existing codebase's conventions: say so, and list departures from those.
- **From the design review.** The verdict, the review's questions for the user, what it changed, the design's Open Questions as they now stand, and what was not verified. When the review skipped itself, the verdict says so; when the design has no review commit at all, the verdict is that it was not reviewed. On a refresh, the section says what still stands: a question since settled and a change since reversed are left off.

**A section with nothing new says so in one line, with the reason:** "Stores nothing new: reminders are worked out from the bookings table as it stands." It is never dropped. A thin design produces a page made mostly of these lines, and that is the right page for it.

**About five minutes of reading,** roughly 1,000 visible words; the renderer reports the count. It is a target, not a cap: a design with several flows stays larger, and a thin one is a few lines.

## Build the page

Use [the authoring contract](references/technical-design-overview-authoring.md) and the supplied [renderer](scripts/render_overview.py) with [the template](assets/technical-design-overview.html). The result is one HTML file with inline CSS and no script, image or network request, in the same look as the stakeholder review. Keep the template's "Prepared with the Enso Method" footer; add no client branding.

Store it beside the design, named `{name}-technical-design-overview.html`, where `{name}` is the PRD's filename without `.md` and a trailing `-prd`:

```text
docs/prds/{name}/
  {name}-prd.md
  technical-design.md
  {name}-technical-design-overview.html
```

Keep only the HTML: it embeds its own authoring data, which the renderer reads to rebuild it and to check freshness. Refresh it in place; its date and version are inside it and Git keeps earlier versions. It records the design's hash, so a later change to the design makes it stale, and a stale overview is rebuilt before anyone is pointed at it.

## Check before handing over

- **Compare every statement with the design for meaning,** names and figures above all. The page never says more than the design, or something different. Where a design section carries a `Superseded by:` line, the page states what the later design says and cites that design. From the design review is the one section sourced elsewhere, from the review's report.
- **Run a cold read.** Whoever wrote a step cannot read it as a stranger. Give a fresh subagent only the page's text, with no design, PRD or project history, and have it answer as a senior engineer who has never seen this system. From the opening rows alone: what starts this work, and what runs? For each flow: what starts it, what does each step do and to what, and what is true at the end? Which step could you not retell? List every word or name you could not explain to a colleague, including any that sounds like this project's own name for something. For each store: what does it hold? For each decision: what was chosen, and what would changing it take? A step it cannot retell is rewritten around what happens. Every name on its list is said in plain words or defined where first used, unless a user of the product would know it; "it is the design's own term" is never a reason to leave one. Rebuild and repeat until every flow can be retold, at most three rounds, and report what remains.
- **Run an omission read.** The cold reader cannot notice what was left off. Give a second fresh subagent the design and the same page text, and ask three things. Which choice in the design, shown nowhere on the page, would be expensive to change or leaves the house standard? Which name the design introduces is missing from the page? Which statement on the page, outside From the design review, says more than the design, or something different? Put each choice it names through the selection test, add what passes and correct what the page misstates. One round.
- **Run the renderer's freshness check and its tests,** then open the page at a phone width and a desktop width and read each flow once as rendered.
- **Open one link into the design.** A private repository needs the reader's access; never publish the design to make a link work.

Hand over the single HTML file, open it for the user when the environment allows, and say in a few lines: what the reader should look at first (the review's questions, any departure), anything the design did not state, and what the reads left unresolved. The page is not sent, published or committed merely because this skill ran, and it is not a gate: `autonomous-design-refinement` proceeds whether or not anyone has read it.

## When the reader wants something changed

The page takes no answers. A reader with a concern raises it in a working session: the one that made the page, or a new one.

- **Before the build:** change the design through `technical-design-writing-standards`, carrying the change through every section it touches, then rebuild this page. A change to what is built, not how, is a requirements change and goes through `assumptions-document-feedback` or the PRD first.
- **Once the build has started:** `implement-from-discovery`.
- **A question about the design gets an answer, not a rewrite.**
