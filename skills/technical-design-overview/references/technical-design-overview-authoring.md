# Technical Design Overview Authoring Contract

The renderer uses Python's standard library. Keep only the generated HTML beside the design, named as [Build the page](../SKILL.md#build-the-page) says. It retains the complete authoring object below in its non-executable `authoring-data` block, and the renderer reads that HTML directly; temporary JSON is an authoring convenience, never a repository file. All fields are plain text and HTML-escaped: Markdown is not rendered, so a backtick or asterisk shows as typed. The page runs no script and loads nothing from the network.

```json
{
  "title": "Class reminders",
  "kind": "new-part",
  "summary": "A nightly job texts each resident the day before their class.",
  "context": "Added to the class bookings application, which takes bookings today and sends nothing.",
  "date": "2026-01-15",
  "sources": {
    "design": {"path": "docs/prds/class-reminders/technical-design.md", "url": "https://example.org/project/class-reminders/technical-design.md", "label": "Full technical design"},
    "prd": {"path": "docs/prds/class-reminders/class-reminders-prd.md", "url": "https://example.org/project/class-reminders/class-reminders-prd.md", "label": "PRD"}
  },
  "uses": [
    {"id": "sms", "name": "SMS provider", "what": "Text message API", "outside": true, "paid": true},
    {"id": "mailer", "name": "Email service", "what": "The application's existing mail sender"}
  ],
  "flows": [{
    "id": "nightly-reminders",
    "title": "Nightly reminder run",
    "trigger": {"when": "Every day at 6:00 PM, the centre's local time", "how": "A schedule starts the reminder job as a container task.",
                "short": "Daily at 6:00 PM", "what": "Scheduler rule", "starts": "reminder-job"},
    "steps": [
      {"text": "Find every booking for a class that starts tomorrow and has had no reminder yet.", "by": "reminder-job",
       "touches": [{"verb": "reads", "part": "app-db", "item": "booking"}]},
      {"text": "Send each of those residents one text with the class name, time and room.", "by": "reminder-job",
       "touches": [{"verb": "calls", "part": "sms"}],
       "branches": [{"when": "The provider refuses a number", "then": "the reminder is recorded as failed and not tried again that night."}]},
      {"text": "Record one reminder per booking, sent or failed, so tomorrow night's run skips it.", "by": "reminder-job",
       "touches": [{"verb": "writes", "part": "app-db", "item": "reminder"}], "starts": "failed-report"}
    ],
    "result": "Every booking for tomorrow has exactly one reminder row, sent or failed.",
    "refs": [{"source": "design", "anchor": "the-reminder-job", "label": "The Reminder Job"}]
  }, {
    "id": "failed-report",
    "title": "Failed reminder report",
    "trigger": {"when": "The nightly reminder run ends", "how": "The reminder job runs it as its last step.",
                "short": "Nightly run ends", "what": "Last step of the reminder job", "starts": "reminder-job"},
    "steps": [
      {"text": "Email the front desk the name and class of each resident whose reminder failed tonight.", "by": "reminder-job",
       "touches": [{"verb": "reads", "part": "app-db", "item": "reminder"}, {"verb": "calls", "part": "mailer"}]}
    ],
    "result": "The front desk has the list before the centre opens.",
    "refs": [{"source": "design", "anchor": "the-reminder-job", "label": "The Reminder Job"}]
  }],
  "data": [{
    "id": "app-db",
    "store": "Postgres",
    "what": "The application's existing database",
    "holds": "One row for each reminder sent or failed.",
    "why": "House standard.",
    "change": "Gains one table.",
    "entities": [{"name": "reminder", "purpose": "One attempt to remind one booking.",
      "fields": [{"name": "booking_id", "meaning": "the booking reminded; unique, so a booking gets one reminder"},
                 {"name": "status", "meaning": "sent or failed"}]}],
    "refs": [{"source": "design", "anchor": "data-models", "label": "Data Models"}]
  }],
  "interfaces": [{
    "name": "POST /api/reminders/{id}/resend", "kind": "API endpoint",
    "purpose": "The front desk sends a failed reminder again.",
    "shape": "Response:\n{\"status\": \"sent\" | \"failed\"}",
    "refs": [{"source": "design", "anchor": "interfaces", "label": "Interfaces"}]
  }],
  "runs": [{
    "id": "reminder-job",
    "name": "reminder-job", "what": "Scheduled container task",
    "when": "Nightly at 6:00 PM, about two minutes.",
    "cost": "Under $1 a month to run, plus the provider's price for each text.",
    "watch": "A failed run raises the application's existing on-call alarm.",
    "refs": [{"source": "design", "anchor": "architecture", "label": "Architecture"}]
  }],
  "decisions": [{
    "choice": "Reminders are sent by one nightly job, run the evening before each class.",
    "because": "A booking can be cancelled or moved until the day before, so the list is final only that evening.",
    "cost_to_change": "Sending at any other moment means rebuilding the job and the reminder table's one-row-per-booking rule.",
    "refs": [{"source": "design", "anchor": "design-decisions", "label": "Design Decisions"}]
  }],
  "stack": {
    "standard": "Container tasks on a schedule, Postgres and the existing deploy pipeline, as the house standard sets.",
    "departures": [{"what": "A managed SMS service", "because": "the house standard names no way to send text messages"}]
  },
  "review": {
    "verdict": "Sound as drafted; two fixes made.",
    "questions": ["A failed reminder is not tried again the same night. Worth reopening?"],
    "changes": ["Failed reminders are no longer queued for another try: no requirement asked for one."],
    "open_questions": ["Whether the provider's rate limit holds on the busiest class night."],
    "not_verified": "The provider's delivery receipts."
  }
}
```

## Parts

A **part** is anything a step runs in, reads, writes or calls. Each is declared once, with an `id`, and steps name it by that id, so the page can say what every name is and link it to where it is described:

- an entry in **`runs`** is a part this design adds to run (a job, a service, a queue consumer);
- an entry in **`data`** is a store this design adds or changes;
- an entry in **`uses`** is everything else a flow touches: a service outside the system (`"outside": true`, and `"paid": true` when calls are metered) or a part of the system that is already there (the existing web application, an existing database it only reads, a platform API). `uses` is optional, and the renderer refuses an entry no flow touches.

Part ids are lowercase slugs, unique across the three lists, so a part is declared in one list only: a billed store is under `data` with its `cost`, not under `runs` as well. An entry in `uses` that this design changes carries `change`, one sentence saying what changes; the page then draws it as changed and not as already there.

The renderer draws How it works from these and the flows, in the order things happen. It opens with one row for each flow: the trigger, the part it starts, then the flow's title and `result` and the flows its steps start. Each flow is then drawn with the same trigger and part at its head and its steps beneath in order, each beside its own touches. A step whose `by` differs from the step before it is shown as a handover to that part. Nothing is authored for the drawing itself.

## Fields

- **`kind`** is `new-application`, `new-part` (a new part of an existing application) or `change` (a change to an existing application). **`context`**, required unless the kind is `new-application`, says in one sentence what this is added to and what that does today.
- **`sources`** must hold `design`. Each source needs a repo-relative `path` and a `label`. Its `url` is the document's page on the repository's host, on the branch the design lives on (the shared branch, or the PRD's own branch until it merges), and must be HTTPS. Leave `url` out when the repository has no host: the page then names each design section without linking it. Every entry in the five sections below carries `refs` into the design: a source key, the section's heading as `label`, and its `anchor` where the host gives headings one. A reference into any source but `design` is followed on the page by that source's label.
- **`flows`, `data`, `interfaces`, `runs` and `decisions`** are each a list of entries or, when the design adds nothing of that kind, `{"none": "one line saying why"}`. The renderer refuses a section that is missing or empty: every section is on the page.
- **A flow** has a slug `id`, a `title`, a `trigger`, ordered `steps` and a `result`, one short sentence that is also the flow's line in the opening rows.
  - **Its trigger** has `when` (the event in plain words), `how` (one sentence on the mechanism), `short` (a few words for its box), `what` (the mechanism by its real name: "EventBridge Scheduler schedule", "Person, on the booking screen", "Last step of the reminder job") and `starts` (the id of the part it starts). All five are required.
  - **A step** has `text` and `by` (the id of the part that does it), and optionally:
    - `touches`: what the step reads, writes or calls, each with a `verb` (`reads`, `writes`, `reads and writes`, `calls` or `starts`), the `part` id and an `item` naming what inside the part is touched: a table, a key, a set of files, an API method. The label reads "writes reminder | Postgres" and links to that entity under Where data lives when one of that name is listed there. `item` is required on a store from `data`; without it, on any other part, the label reads the part's name and what it is.
    - `branches`: `when` and `then`, for an outcome that changes what happens next.
    - `starts`: the `id` of another flow this step starts. The opening row for this flow then says so.
    - `"existing": true`: a step already built, shown muted to place a change. The renderer refuses two in a row, a flow made only of them, and any in a `new-application`.
- **A store** has `id`, `store` (its name, short enough for a label), `what` (the kind of store), `holds`, `why` (the renderer refuses more than 20 words), an optional `cost` and optional `entities`, each with `name`, `purpose` and optional `fields` (`name`, `meaning`).
- **An interface** has `name`, `kind`, `purpose` and an optional `shape`, shown preformatted behind an expander.
- **A run** has `id`, `name`, `what` (the kind of thing), `when`, `cost` and `watch` (how a failure is seen).
- **A decision** has `choice` (what the design does, as a statement), `because` (the constraint that decided it) and `cost_to_change` (what would have to be rebuilt). None of the three names an option that was not chosen.
- **`change`**, optional on a store, entity, interface or run, says what changes about something already there. With it the entry is marked Changed; without it the entry is new. The renderer refuses it in a `new-application`.
- **`stack`** has `standard` and optional `departures` (`what`, `because`). With no departures the page says so.
- **`review`** has `verdict` and optional `questions`, `changes`, `open_questions` (lists of plain statements) and `not_verified` (one statement).
- Departures and review questions are counted under the title, each count linking to its list.

## Build and check

Substitute actual paths:

```bash
# First build: write the authoring object to a temporary JSON file.
python3 <skill>/scripts/render_overview.py \
  --repo-root <project> --input <temporary-authoring-json> \
  --output <design-directory>/<name>-technical-design-overview.html

# Thereafter: the stored HTML is both input and output.
python3 <skill>/scripts/render_overview.py \
  --repo-root <project> --input <design-directory>/<name>-technical-design-overview.html \
  --output <design-directory>/<name>-technical-design-overview.html
python3 <skill>/scripts/render_overview.py \
  --repo-root <project> --input <design-directory>/<name>-technical-design-overview.html \
  --output <design-directory>/<name>-technical-design-overview.html --check
python3 -m unittest discover -s <skill>/scripts -p 'test_*.py'
```

The renderer refuses input it cannot use with a one-line `Refused:` message. A build prints the page's size, its visible words and reading time, the number of flows and steps with the longest step, and which sections say they hold nothing new.

To change a built overview, extract its authoring object with the renderer's `load_authoring(Path(...))` helper, edit it as temporary JSON, pass it back to `--input`, confirm the new HTML retains it, then remove the temporary file. Never hand-edit the rendered content while leaving its authoring data unchanged.

The source manifest records the hash of each listed source, the authoring content, the template and the renderer; the visible version identifies that snapshot. `--check` needs the current local checkout and reports `STALE` when any of them changed. A matching hash proves which design the page was made from, not that the page describes it faithfully.
