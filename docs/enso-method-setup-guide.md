# Enso Method Setup Guide

Everything past the one-line install: plugging in your own engineering standards, the
recommended global instructions, instructions that restrict commits, the optional hooks, and
forking. Start with the
[README](../README.md) if you haven't installed the skills yet.

## Install and update

In Claude Code and Codex, install the skills as a plugin. A plugin names each skill
`enso-method:<skill>`, so none can clash with a same-named skill from another source. New to
plugins? [Claude Code's guide](https://code.claude.com/docs/en/plugins/install) and
[OpenAI's guide for Codex](https://learn.chatgpt.com/docs/plugins) explain marketplaces,
installing and updating.

```bash
claude plugin marketplace add EnsoDynamics/enso-method        # Claude Code
claude plugin install enso-method@enso-method
claude plugin marketplace update enso-method                  # later, to update
claude plugin update enso-method@enso-method

codex plugin marketplace add EnsoDynamics/enso-method         # Codex
codex plugin add enso-method@enso-method
codex plugin marketplace upgrade enso-method                  # later, to update
```

Claude Code still accepts the bare `/prd-writing-standards` unless another skill uses that
name. Codex matches plugin skills only by their full name: pick them from the `$` menu or type
`$enso-method:prd-writing-standards`. Claude Code doesn't update plugins from other
marketplaces on its own; to have it do so, turn on auto-update for `enso-method` under
`/plugin` → Marketplaces.

For any other agent, install plain copies with the
[skills CLI](https://github.com/vercel-labs/skills), which supports Cursor, GitHub Copilot,
Gemini CLI and most other coding agents:

```bash
npx skills add EnsoDynamics/enso-method -g     # agents without plugin support
npx skills update -g                           # later, to update
```

`-g` installs for your user rather than for one project. Use it only when your agent has no
plugin. In Claude Code and Codex use the plugin, even when you use several agents, or every
skill loads twice. An agent asked to install the method follows
[the steps for agents](../README.md#installing-through-an-agent).

### Switch from the skills CLI to the plugin

Before October 2026 the skills CLI was the only install, so an older machine has plain copies
and no plugin marketplace: `claude plugin marketplace update enso-method` fails with
`Marketplace 'enso-method' not found`. Remove the copies (this names only the Enso Method's
skills, including ones since renamed, and leaves your other skills alone), then install the
plugin:

```bash
npx skills remove -g -y assumptions-document-feedback assumptions-document-writing \
  autonomous-design-refinement autonomous-prd-refinement autonomous-requirements-refinement \
  continuation-prompt deliverable-review delivery-audit engineering-principles \
  implement-from-discovery implement-from-requirements implementation-lifecycle \
  implementation-readiness-check initiative-breakdown investigate-question phase-chain \
  phase-split prd-roadmap prd-writing-standards pre-commit-validation refactor-pass \
  requirements-intake review-technical-design stakeholder-review-package \
  technical-design-overview technical-design-writing-standards test-audit test-hardening \
  using-the-enso-method wall-clock-awareness

claude plugin marketplace add EnsoDynamics/enso-method
claude plugin install enso-method@enso-method
```

Then install for Codex too, if you use it (see above). If you linked the skills from a clone
with your own script instead, remove those links the same way your script made them.

### Work from a clone

If you'd rather keep the skills in a clone of the repository, so `git pull` updates them and
you can read or change them in place, point each tool at the clone. The skills keep their
`enso-method:` prefix.

```bash
git clone https://github.com/EnsoDynamics/enso-method.git ~/enso-method

# Claude Code: add the clone as a marketplace; the plugin loads from the clone itself
claude plugin marketplace add ~/enso-method
claude plugin install enso-method@enso-method

# Codex: link each skill into your skills folder
mkdir -p ~/.agents/skills
for d in ~/enso-method/skills/*/; do ln -s "${d%/}" ~/.agents/skills/; done
```

Claude Code picks up changes in the clone at the next session or `/reload-plugins`. Don't also
link the skills into `~/.claude/skills`: Claude Code would load the linked copies under their
plain names and hide the plugin's.

## Plugging in your house engineering standards

The method carries principles, not stack opinions. Your team's own standards (language,
frameworks, project layout, configuration, deployment, naming) plug in without forking the
method:

1. Add a line to the project's `AGENTS.md`, one per standard:
   `Engineering standards: <skill name or file path>` — a skill you install alongside these,
   or a file in the repo.
2. For Claude Code, put `@AGENTS.md` in `CLAUDE.md` (an import), or symlink `CLAUDE.md` to
   `AGENTS.md`.

Sessions load what the line names alongside `engineering-principles`. Your standards win on
stack, style and tooling; the method's principles still apply.

The method ships no seed projects. For new software, your standards can name a seed project
or an existing repo whose patterns new work should copy — CI/CD, logging, configuration,
layout — and a technical design says which one it follows.

### Working across several organizations

Your own work plus clients or partners, say: each organization has its own standards, and
you may not be able to add a line to every repo you work in. If you keep one folder per
organization (e.g. `~/devel/<github-org>/`), put a map in your global instructions file
(`~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`), keyed by those folders, with a default for
everything else:

```markdown
- ENGINEERING STANDARDS — chosen by where the repo lives; a repo whose own AGENTS.md names engineering standards uses those instead:
  - Organization A, `~/devel/org-a/`: `Engineering standards: org-a-engineering-standards`
  - Organization B, `~/devel/org-b/`: `Engineering standards: ~/devel/org-b/ai-skills/development-practices/SKILL.md`
  - Everything else: `Engineering standards: my-org-engineering-standards`
```

Name every standards skill after its organization: `<org>-engineering-standards`, not a
generic name like `development-practices`. Skills are installed into one folder per tool,
keyed by name, so on a machine that installs several organizations' skills, two generic
names collide and one silently wins. An organization-specific name also marks it as that
organization's standards, not part of the method. Where you can't rename a skill, name it by
file path instead, as Organization B does above.

## Recommended global instructions

Add these lines to the instructions file your tools read (`~/.claude/CLAUDE.md`,
`~/.codex/AGENTS.md`), so hand-offs between chats and edits to assumptions registers go
through their skills:

> - CONTINUATION PROMPTS: Whenever asked for a prompt to paste into a new chat, or when a skill hands work to a fresh chat, use the `continuation-prompt` skill. If a prompt you receive opens with a short name alone on its first line (or a `Chat:` line) and you have a tool that sets the thread or session title, set it to that name before anything else; if you have no such tool, say nothing about it (where the optional title hook is installed, it has already set the title).
> - ASSUMPTIONS DOCUMENTS: Before editing any `assumptions.md` (or a `*-assumptions.md`), load `assumptions-document-feedback` if the edit records a stakeholder's answer to an assumption, however it arrives, including in chat, and `assumptions-document-writing` otherwise; either way, read the writing skill's "Editing an Existing Document" section — most edits to these files are made in passing by sessions doing something else, which is how the format drifts.

## If your instructions restrict commits

The skills commit their own work by default: a build commits each phase, and the
requirements skills commit each document stage, so a run nobody watches leaves its work in
history (`pre-commit-validation`, "Who Commits"). Your own instructions win over that
default. A line such as "never commit unless I ask" stops every skill at a staged change with
its commit message presented. To keep the rule for other work and let the method commit,
carve the method out:

> - GIT COMMITS: Enso Method skills commit by their own defaults, as `pre-commit-validation`'s "Who Commits" defines. For all other work, commit only when I ask.

For an unattended run, the prompt that starts it can authorize commits instead.

## Optional Claude Code hooks

Two hooks ship with the skills; merge them into `~/.claude/settings.json`, keeping any hooks
already there:

- `continuation-prompt/hooks/session-title-from-chat-line.py` (`UserPromptSubmit`) — turns
  a continuation prompt's first-line chat name into the session title.
- `assumptions-document-writing/hooks/assumptions-doc-skill-reminder.py` (`PreToolUse`,
  matcher `Edit|Write|MultiEdit`) — tells any session editing an assumptions register which
  skill its edit needs: `assumptions-document-feedback` to record a stakeholder's answer to an assumption,
  `assumptions-document-writing` otherwise. It only adds context; it never approves or blocks
  an edit.

```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [ { "type": "command", "timeout": 5,
          "command": "python3 ~/.claude/skills/continuation-prompt/hooks/session-title-from-chat-line.py" } ] }
    ],
    "PreToolUse": [
      { "matcher": "Edit|Write|MultiEdit",
        "hooks": [ { "type": "command", "timeout": 5,
          "command": "python3 ~/.claude/skills/assumptions-document-writing/hooks/assumptions-doc-skill-reminder.py" } ] }
    ]
  }
}
```

Adjust the paths if the skills are not linked under `~/.claude/skills`. If you installed the
Enso Method as a plugin, point them at a clone of the repository
(`<clone>/skills/<skill>/hooks/…`), because the plugin's own copy moves with every update.
The hooks are global to Claude Code: one registration serves every skills repo. Each hook's
header documents what it matches and how to test it without Claude Code.

## Forking and adding a skill

1. Create a directory under `skills/` with a plain, descriptive name (lowercase, hyphens).
2. Add a `SKILL.md` with YAML frontmatter (`name`, `description`) and the instructions.
3. Change `name` in `plugin.json`, `.claude-plugin/plugin.json` and
   `.claude-plugin/marketplace.json` to your fork's own name, which becomes its skill prefix.
   Then install it the same way, with `<your-org>/<your-fork>` in place of
   `EnsoDynamics/enso-method`.

Decision records for skill rules live in [`skill-decisions/`](skill-decisions/), outside
every skill directory so they never load into a running session. Read the relevant one
before changing a rule.
