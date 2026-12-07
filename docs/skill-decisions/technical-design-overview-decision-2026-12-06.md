# Every technical design gets a one-page overview a person can read (decision record, 2026-12-06)

Maintainer notes for the new `skills/technical-design-overview/` and its touch points: Steps 8 and 9 of `technical-design-writing-standards`, the map and The Order in `using-the-enso-method`, the hand-off after consolidation in `autonomous-design-refinement`, the chat-name table in `continuation-prompt`, the README and `docs/how-the-enso-method-works.md`. This file is outside every skill directory and is not loaded by any skill.

## The problem

- **The stakeholder review package covers the PRD side only:** what is being built, the criteria, the mockups and the business assumptions. Nothing gave a person the same help with the technical design.
- **Designs are too long to read, so they get skimmed.** A technical reader skims for three things: a departure from the usual stack, the data models and interfaces and what they are called, and anything that looks off. `review-technical-design` lists sections worth reading, but those are still sections of a long document.
- **What a skim loses is the whole picture.** A reader who never sees how a job runs from start to finish cannot judge whether its data store suits it. The choice is in the design, with its reasoning, and still goes unseen until changing it is expensive.

## Options considered

1. **Add a technical section to the stakeholder review package.** Rejected: a different reader. The package goes to business people who answer on the page; this goes to technical staff who work in a session.
2. **Have `review-technical-design` write the page.** Rejected: the review already runs six phases in one fresh context and its output is a commit. The page is also rebuilt after refinement, when no review runs.
3. **Chosen:** a skill of its own, in the stakeholder package's look, with a renderer and an authoring contract of the same kind.

## Decisions and why

- **How it works comes first, as steps a stranger can retell.** A step such as "plan work from the database" says nothing to a reader who does not already know the design. So each step is a sentence about what happens to what, the technology sits in labels beside it, and a cold read by a fresh subagent that cannot retell a step sends it back.
- **The selection test is the cost of undoing a choice.** A choice is shown when a competent engineer could have built it another way and changing it after the build costs real work. Outside practice points the same way: the C4 model and arc42 both keep a runtime view of one process apart from the static parts, and "architecture is what is hard to change" is the usual test for what deserves a senior reader. Names, departures from the house standard, paid outside calls and everything the review flagged are always shown.
- **Only what the design adds or changes.** A separate "what's new" section would be redundant: the whole page is what is new. An existing step appears only to place a change, and the renderer refuses two in a row.
- **No alternatives on the page.** They were considered, as the nearest thing to the stakeholder card's "if you choose otherwise", and left out: the reader is judging the choice that was made, and the design keeps the comparison. The page states the choice, the constraint and the cost to change, as the design does.
- **No answer controls.** The reader is technical and raises a concern in a working session, which changes the design and rebuilds the page. So the page runs no script at all.
- **Always produced.** Skipping the page when the review skips itself was considered. A missing artifact is ambiguous, so a thin design gets a thin page whose sections each say in one line why they hold nothing. The renderer refuses a missing section.
- **A store's reason is a clause.** "House standard" is a complete reason. The renderer caps it at 20 words; it is the one hard length limit, because a store's reasoning is where the page most easily grows back into the design.
- **Built after the review, before design refinement,** and refreshed after refinement. Before refinement a wrong store is one edit; after it, both documents have been hardened around it.
- **Diagrams are HTML and CSS drawn by the renderer from structured data,** not Mermaid or hand-made SVG: the file stays self-contained with no library and reads on a phone. A step rail alone is not a picture: the reader wants to see at a glance what kicks the work off. Two maps were tried and dropped. Boxes in three lanes joined by SVG lines could not be followed once several jobs shared a store. One row per job, listing every part the job touches, reads as a sequence in which a job's first act is to write to a database, with no word on what is written: a list of touches gathered across steps loses both their order and their reasons. What stayed: everything is drawn in the order it happens. The section opens with one row per flow (what starts it, what runs, what comes of it), and each flow is drawn with its starter and job at its head and its steps beneath, each beside what that step reads, writes or calls. The cost is no free-form graphs, and no single view of everything one store is touched by.
- **Every name says what it is.** Steps labelled with bare table names, and a design's own names for its mechanisms, tell this reader nothing about what any of them are. Parts are declared once with what kind of thing each is, steps name them by id, every label carries the kind and links to the entry, and a name the design coined is said in plain words. An instruction to write steps "in the product's own nouns" lets the design's own jargon through, so the skill separates the words a user of the product knows from the names a design coined.
- **It does not commit by default,** following the stakeholder package rather than the requirements skills.

## Revisit when

- Readers need a view the ordered drawing cannot give: everything that touches one store, say, or a long chain of services where the chain is the point. That view would have to be labelled as an inventory so it is not read as a sequence.
- Pages regularly run far past five minutes. The selection test is then too loose, or flows are retelling what already exists.
- Readers keep asking "what else was considered". Leaving alternatives off would then be worth reopening.
- The cold read and omission read rarely change anything. They cost two subagents a build.
