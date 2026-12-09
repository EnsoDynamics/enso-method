<p align="center">
  <a href="https://ensomethod.org"><img src="docs/assets/enso-method-banner.jpg" alt="The Enso Method: clear requirements in. Tested software out. Open source skills for Claude Code and Codex." width="720"></a>
</p>

<p align="center">
  <a href="https://ensomethod.org"><b>ensomethod.org</b></a> ·
  <a href="#get-started">Get started</a> ·
  <a href="docs/how-the-enso-method-works.md">How it works</a> ·
  <a href="docs/enso-method-setup-guide.md">Setup guide</a>
</p>

# The Enso Method

**Clear requirements in. Tested software out.**

The Enso Method is a way of building production software with AI coding agents, delivered
as free, open source agent skills for Claude Code and Codex. You describe the outcome you
want in plain language. The method turns it into a PRD (product requirements document) and
a technical design, which agents review and fix, ready for your review before the build.
Then the agents build it in phases while your attention goes elsewhere, checking every
acceptance criterion with a test that would fail if the behavior were wrong.

Technical questions are researched against the real code, data and APIs. Open business
decisions are written down as assumptions, with a proposed answer, evidence and a confidence
level. Stakeholders confirm or correct them on their own schedule while the build continues.
Their answers go back into the requirements, which stay the source of truth for future
changes.

It is built for when **the person who decides isn't the one at the keyboard**: a client,
a business owner, a product owner. They get proposals and requirements they can actually
read. Solo developers benefit too: the decisions stay written down for the next change
and the next agent session.

## Why

Whatever you don't tell the AI, it guesses. "Add refunds to checkout" leaves the real
questions open — partial refunds? store credit? what if the payment provider is down? — and
the agent answers each one itself, without telling you. Then come the minute-by-minute
corrections, and a month later nobody can say what the code was supposed to do.

The fix isn't a better prompt. It's doing the thinking before the build:

- **Requirements lead the build.** Work starts from a PRD and a technical design, and a
  meaningful change amends them, or names what it replaces, before it is built.
- **Review before the build.** Agents review and fix the PRD and the technical design first,
  so your own read goes on the decisions, not the defects. That is where your judgment goes
  in; after that, the build runs without you.
- **Assumptions are green lights.** A business question is researched, answered with a
  proposal and a confidence level, and the build continues. Stakeholders confirm or correct
  it later.
- **Research, don't ask.** Technical questions are answered against the real code, data and
  APIs, not put to you.
- **Every phase ships.** Large work is cut into thin slices, each sized to one AI session.
- **Finished means proven.** Each acceptance criterion is checked by a test that would fail
  if the behavior were wrong, against real systems wherever they exist.

## How it works

Agents review and refine the requirements and design, researching open questions before
the build. Business proposals are gathered into a review package stakeholders can read
and respond to on their own schedule.

Large builds are divided into shippable pieces, with each session carrying forward the
same requirements and decisions. Agents build, review and test each piece, then check the
finished software against the whole PRD. The documents stay current, so future changes
start from what was intended.

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 280}}}%%
flowchart TD
  subgraph decide["1 · Decide what to build"]
    direction LR
    prd["<b>PRD</b><br/>prd-writing-standards"] --> prdref["<b>PRD review rounds</b><br/>autonomous-prd-refinement"]
    prdref --> design["<b>Technical design</b><br/>technical-design-writing-standards"]
    design --> dreview["<b>Design review</b><br/>review-technical-design"]
    subgraph refine["Refinement loop · autonomous-design-refinement"]
      direction LR
      gaps["<b>Find the gaps</b><br/>implementation-readiness-check"] --> research["<b>Research each question</b><br/>investigate-question"]
      research --> fold["<b>Fold the answers in</b><br/>PRD and design updated"]
      fold -. "repeat until no gaps are left" .-> gaps
    end
    dreview --> overview["<b>Design overview</b><br/>technical-design-overview"]
    overview --> gaps
    fold --> assumptions[("<b>Assumptions register</b><br/>business decisions for<br/>stakeholders to confirm")]
    fold -- "ready and consolidated" --> package["<b>Stakeholder review package</b><br/>stakeholder-review-package<br/>unless declined"]
  end
  subgraph build["2 · Build it in slices"]
    direction LR
    split["<b>Plan phases</b><br/>phase-split<br/>keep whole if one session"] --> impl["<b>Build a phase</b><br/>implement-from-requirements"]
    impl --> next["<b>Next phase, fresh session</b><br/>continuation-prompt"]
    next --> impl
  end
  subgraph prove["3 · Prove it works"]
    direction LR
    dr["<b>Fresh-eyes review</b><br/>deliverable-review"] --> th["<b>Test hardening</b><br/>test-hardening"] --> pc["<b>Commit</b><br/>pre-commit-validation"]
  end
  subgraph close["4 · Close out the PRD, after the last phase"]
    direction LR
    da["<b>Is every criterion built?</b><br/>delivery-audit<br/>gaps become completion phases"] --> ta["<b>Is every criterion proven?</b><br/>test-audit"]
  end
  package --> split
  build --> prove --> close
  classDef doc fill:#fbf1ea,stroke:#b63e28,color:#16140f
  class assumptions doc
```

Everything for one piece of work lives in one directory, and the documents stay in the repo
after the build, so the next change starts from what was decided:

```
docs/prds/customer-returns/
  customer-returns-prd.md
  technical-design.md
  assumptions.md               # business decisions proposed, awaiting confirmation
  phase-1-return-intake.md     # closed
  phase-2-refund-routing.md    # split into 2a and 2b
  phase-2a-card-refunds.md     # closed
  phase-2b-store-credit.md     # implementing
  phase-3-returns-dashboard.md # planned
```

It works on existing systems as well as new ones: the PRD covers the change, and the
technical design describes only the difference. [How it works](docs/how-the-enso-method-works.md)
has the confidence rules and the session discipline; [ensomethod.org](https://ensomethod.org)
has the full walkthrough and an example assumption.

## Get started

Install the skills in your agent:

```bash
# Claude Code
claude plugin marketplace add EnsoDynamics/enso-method
claude plugin install enso-method@enso-method

# Codex
codex plugin marketplace add EnsoDynamics/enso-method
codex plugin add enso-method@enso-method

# Other agents (Cursor, GitHub Copilot, Gemini CLI and more), with the skills CLI
npx skills add EnsoDynamics/enso-method -g
```

Or have your agent do it. Tell it "Install the Enso Method from
github.com/EnsoDynamics/enso-method" and it follows [the steps for agents](#installing-through-an-agent),
which install the plugin for Claude Code and Codex both when you have both.

To update later (or, in Claude Code, turn on auto-update for `enso-method` under `/plugin` →
Marketplaces):

```bash
# Claude Code, then restart it
claude plugin marketplace update enso-method
claude plugin update enso-method@enso-method

# Codex
codex plugin marketplace upgrade enso-method

# Other agents
npx skills update -g
```

If Claude Code says `Marketplace 'enso-method' not found`, the plugin isn't installed on that
machine yet: run the install commands above. If you installed with the skills CLI before the
plugin existed, [remove those copies first](docs/enso-method-setup-guide.md#switch-from-the-skills-cli-to-the-plugin),
or every skill loads twice.

In Claude Code and Codex the skills install as a plugin, which names each one
`enso-method:<skill>` so none can clash with a same-named skill from somewhere else. New to
plugins? See how they work in [Claude Code](https://code.claude.com/docs/en/plugins/install)
and [Codex](https://learn.chatgpt.com/docs/plugins). To work from a clone of the repo, see the
[setup guide](docs/enso-method-setup-guide.md#install-and-update). Then, in your
agent (in Codex, pick skills from the `$` menu or type the full name, such as
`$enso-method:prd-writing-standards`). Start each step below in a new chat:

1. **Write the PRD.** Run `/prd-writing-standards` and describe what you want in your own
   words, pointing it at your notes, transcripts, mockups or prototype. Talk it through; the
   messy version is better than a tidy instruction. When what you have is raw (long meeting
   transcripts, threads, earlier AI sessions), run `/requirements-intake` on it first, then
   start the PRD in a new chat from the record it writes. Then run `/autonomous-prd-refinement`,
   which reviews and fixes it in rounds, ready for your review. If you own the business
   decisions but won't take the design further yourself, run `/stakeholder-review-package`
   now, answer it, and hand the folder to whoever builds it.
2. **Design and refine.** Run `/technical-design-writing-standards`. It drafts the design and
   has `review-technical-design` check and fix it, with a list of the sections worth your
   reading, and `technical-design-overview` turns the result into one page that shows how the
   new work runs and what is expensive to change. Then run `/autonomous-design-refinement` to close the gaps. When requirements
   are ready and consolidation is complete, it prepares the stakeholder review package
   automatically unless you decline it; sharing and stakeholder feedback remain optional.
3. **Plan the phases.** Run `/phase-split`. It sizes the work, writes phase documents when
   needed, and hands off without building. Work that fits one session stays whole.
4. **Build.** Before a long build, `/build-preflight` checks the access it needs and names
   any point where it will stop. Run `/implement-from-requirements` on the first planned
   phase, or the unsplit PRD. It builds, reviews and tests the work, retaining its sizing check as a safeguard.
   Each phase ends with the prompt for the next one's fresh session.
5. **Close it out.** When the last phase closes, its prompt starts `/delivery-audit`, which
   checks every acceptance criterion was built and adds completion phases for any gaps. Build
   those and repeat the delivery audit until clean; then `/test-audit` checks the tests prove
   every criterion and fills the gaps. Implementation fixes return through delivery audit.

Before your first real project, plug in your team's engineering standards and add two
recommended lines to your global instructions: see the [setup guide](docs/enso-method-setup-guide.md).

### Installing through an agent

If you are an AI agent asked to install the Enso Method, follow these steps. Don't clone the
repository or copy skill folders.

1. **Install for every supported tool on the machine, not only the one you are running in.**
   Run `command -v claude` and `command -v codex`. For each one found, run its plugin commands
   from the install block above. Never use the skills CLI (`npx skills`) for Claude Code or
   Codex. It is only for agents that have no plugin support.
2. **Remove older copies first.** If `npx skills ls -g` lists Enso Method skills, remove them
   with the command in [switch from the skills CLI to the plugin](docs/enso-method-setup-guide.md#switch-from-the-skills-cli-to-the-plugin)
   before installing, or every skill loads twice. If Node isn't installed, skip this step.
3. **Update rather than reinstall.** If `claude plugin list` already shows
   `enso-method@enso-method`, or `codex plugin marketplace list` already shows `enso-method`,
   run that tool's update commands instead.
4. **Ask for approval, don't work around it.** The commands need network access and write to
   the user's home directory. If your sandbox blocks them, ask the user to approve them.
5. **Finish by telling the user to restart.** The skills load in the next session, so they
   should restart Claude Code and start a new Codex chat. Leave their global instructions
   alone and point them to the [setup guide](docs/enso-method-setup-guide.md) for the
   recommended lines.

## The skills

Skills load on demand by name and description, so you rarely invoke one directly. Each
directory under `skills/` with a `SKILL.md` is one skill, in the open
[Agent Skills](https://agentskills.io) format.

**Start here**
- `using-the-enso-method` — the map: which skill runs at each stage, in what order, and where you review. Ask your agent to "use the Enso Method" and it loads this

**Requirements and design**
- `requirements-intake` — when the material is raw (meeting transcripts, long threads, earlier AI sessions, a prior attempt's documents or code), bring what is worth keeping into the repo as marked reference material, and record what the stakeholders actually decided, in their own words, before any requirements are written. It also brings a brief or a prototype handoff into `source-material/` unchanged, and asks what you mean before bringing anything in
- `initiative-breakdown` — cut an initiative, an idea too big for one PRD, into right-sized planned PRDs that each reach production
- `prd-writing-standards` — write a PRD, and where the documents live
- `technical-design-writing-standards` — write or check a technical design
- `review-technical-design` — a senior review of the drafted design that checks it against the real code and your house standards, fixes what it finds, and lists the sections worth your own reading
- `technical-design-overview` — a single HTML page made from the reviewed design: how the new work runs step by step, where its data lives, its interfaces and the choices that are expensive to change
- `assumptions-document-writing`, `assumptions-document-feedback` — declare business assumptions and fold in stakeholder answers; once a build has started, fixes go into its plan and new asks, apart from minor ones, into one follow-on PRD; every other PRD a change reaches is amended in the same round and given one fresh check
- `stakeholder-review-package` — create a single HTML review package with selected requirements, every open business assumption ordered by impact, contextual mockups and downloadable feedback

**Refinement**
- `autonomous-prd-refinement` — researches every open business assumption and runs review-and-fix rounds on a drafted PRD, its assumptions and mockups, until no Medium or High finding is left
- `autonomous-design-refinement` — multi-pass refinement of the PRD, design and assumptions until they are ready to build
- `implementation-readiness-check` — a human checkpoint before implementation: surfaces every open question for you to confirm
- `investigate-question` — take one question to an answer with a confidence level

**Implementation**
- `implementation-lifecycle` — the session discipline every build runs under: decide and proceed, the confidence thresholds and No Loose Ends. Reload it to get a drifting session back on track
- `implement-from-requirements` — the default build from PRD and technical design
- `implement-from-discovery` — implement a fix or change found mid-work or raised in a bug report, writing it into the requirements first
- `phase-split` — size the work before implementation; split it into session-sized, shippable phases only when needed
- `build-preflight` — optional last check before a long build: access for the whole plan, and every stop left in it, as a short list of things to settle; it changes no file
- `continuation-prompt` — the copy-paste prompt that starts the next chat

**Quality and principles**
- `deliverable-review`, `test-hardening`, `refactor-pass` — the post-build quality chain
- `delivery-audit` — once every phase of a PRD is closed: check each acceptance criterion is actually built, and add marked completion phases for the gaps
- `test-audit` — once nothing is left to build (or on any finished phase): grade every acceptance criterion's test evidence, then fill the gaps, missing first
- `pre-commit-validation` — commit-boundary checks for a checkout several sessions share
- `engineering-principles` — the principles the method depends on: no silent fallbacks, the testing evidence standard, production data, judgment calls
- `wall-clock-awareness` — keep the loop that proves the work fast: tests, builds, CI and waits

## Data handling

See the [plugin privacy policy](docs/enso-method-plugin-privacy-policy.md) for
project data, external providers, retention and support contacts.

The plugin contains instructions, documentation and two optional Python hooks.
It has no MCP servers or automatically enabled hooks, and includes no telemetry.
The optional hooks work locally: one reads prompt and transcript information to
set a session title, and the other reads tool-event metadata and writes a
temporary marker to avoid repeating an assumptions-document reminder. Neither
makes network calls. EnsoDynamics runs no service that receives project data
from the plugin.

Following the skills can involve reading project files, querying databases and
APIs, and writing requirements, assumptions and code in your workspace. Depending
on your project, those records may contain personal data. The skills can also
direct your coding agent to use external services for research, testing and
delivery, including GitHub when pushing work. Those operations use
your agent's tools, permissions and configured services. Their data handling and
retention depend on the agent and services you use.

Report sensitive security concerns through the
[security reporting channel](SECURITY.md).

## Who's behind it

The Enso Method is created and maintained by Doug Kerwin, author of *The Enterprise Vibe
Coding Playbook*, at [EnsoDynamics](https://ensodynamics.com). Every rule in it exists
because a real project needed it, and it is refined daily on production systems. If your
team wants help adopting it, that is what EnsoDynamics does.

## License and contributions

The skills are free to use, change and redistribute under the [MIT License](LICENSE),
including at work and in commercial products. The license covers the text and code, not the
name: please don't present a modified fork as The Enso Method.

Issues are welcome and forks are encouraged, but pull requests are generally not accepted.
See [CONTRIBUTING.md](CONTRIBUTING.md) for why.

---

<p align="center"><i>An ensō is a circle drawn in a single brushstroke. It is finished when the circle closes.<br/>So is every session: no loose ends.</i></p>
