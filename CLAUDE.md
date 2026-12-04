# Practices

The public source of truth for how dorhawk.software builds software:
practices (common/, ui/ and one folder per language), and the kit that
enforces them (scripts/, hooks/, actions/, .github/workflows/, plugin/).
README.md is the map; read it first.

## Rules for this repository

- **Documentation is the product** (the owner, 2026-11-11: "extremely well
  documented with examples, guides, todos"). A change to the kit changes
  its doc, guide, example and ROADMAP.md in the same commit, and adds a
  line under "Unreleased" in CHANGELOG.md.
- **Every practice has four parts**: What, Why (the incident, its cost,
  and a link to the commit that paid for it), Apply, Check. No essays:
  plain words, sentences under 25 words.
- **Every rule a machine can check is a gate the agent can't skip** (the
  owner, 2026-11-15, after a board was called ready with a button
  sticking out of its panel: the rule was written, nothing measured it).
  A rule's Check names the script that enforces it and where it runs:
  claude-hook after edits and before the agent's turn ends, the git
  hooks, CI. Its findings go back to the agent, each with its fix
  ([common/gates.md](common/gates.md)). Only judgement (taste, wording,
  whether an icon is ugly) is left to reviewers, and the Check says so.
  - A new or changed rule gets its row in [ENFORCEMENT.md](ENFORCEMENT.md):
    gate, partial, todo or review. `tests/enforcement` fails without it.
  - A rule a script could check, but none does yet, is a todo there and
    a task in ROADMAP.md, in the same commit.
  - A new check comes with a planted fault in tests/run (it must catch
    it, on its own rule), and is broken once by hand while it is added:
    tests/run (or its section, `tests/run check-ui`) must fail on that
    case. The break is undone, never kept, and the commit body says what
    was broken and which case failed, on a `Proven:` line (the commit-msg
    hook refuses a changed check without one; common/gates.md, "A new
    check is broken once, then trusted"). The owner, 2026-11-18: "after
    mutation verifies it works, the mutation is no longer present and
    the script with its test (a quick one) is taken as true". Until
    2026-11-18 every check kept a mutant in tests/mutate, rerun in CI.
  - A new or changed check is benchmarked before it's committed:
    `COSTS=tests/costs scripts/bench --on PROJECT scripts/check-NAME`, and
    the costs file goes in the same commit. tests/check fails without it
    (the owner, 2026-11-30: "this extremely greedy shit must be cared of
    during development of the new check, reliably"; common/gates.md).
- **Public repository.** No client or company names from private work,
  no real hosts or non-documentation addresses, no email addresses or
  account names, no people's names (roles only). Examples use ACME,
  Globex, Initech, `*.example`, 192.0.2.x / 198.51.100.x / 203.0.113.x.
- **The checkers are tested.** A change to a script in scripts/ or hooks/
  comes with a case in tests/run that fails without it. Scripts run on
  bash 3.2 (macOS) and BSD tools: no mapfile, no associative arrays, no
  GNU-only flags. A check that can't do its work fails; it never says
  "clean".
- **Pin third-party actions by commit SHA** (with the version in a
  comment), choosing releases at least two weeks old.
- **Never break `@v1`.** A change that would break a project using the
  actions or workflows is a new major version.
- **A release moves the plugin's version too**: plugin.json and
  marketplace.json say the release's version, in the release commit.
- **A release, in order** (the owner, 2026-11-23: "v1 of practices is not
  updated to 1.12.1, this is wrong"): push the release commit; wait until
  its own CI run passes, every job; tag that commit `v1.x.y`; move `v1` to
  it (`git tag -fa v1 -m "Practices 1.x.y" v1.x.y^{}`, then
  `git push -f origin v1 v1.x.y`). `v1` stayed at 1.9.2 through four
  releases, and 1.12.0 was tagged before its CI failed. tests/versions
  fails while `v1` isn't on the newest 1.x tag.
- **The docs are read against the code before every release** (the owner,
  2026-12-04: "can the reviewers remarks be made deterministic?"). The
  scripts catch names that no longer exist (tests/names), settings and
  scripts the docs leave out (tests/settings, tests/readme) and a script
  changed without its docs (tests/docs-touched); a statement that is only
  wrong as a claim ("other languages have no checks yet") needs a reader.
  Before the release commit, one reviewer with no part in the release
  reads guides/, plugin/skills/ and the docs the release's changes name
  against the scripts, and its findings are fixed or written down first.
  On 2026-12-04 such a review found 18 stale statements after a day of
  changes whose READMEs and ENFORCEMENT rows were all updated.
- Commits: the subject is the outcome; the body says why. Co-Authored-By
  is fine; never a session ID or session link (CI refuses them). A commit
  that changes a script, workflow or action changes the docs that name it,
  or says why not on a `Docs:` line (tests/docs-touched, the commit-msg
  hook).

## Checks

```sh
tests/check     # the gate: shellcheck, links, names, settings, readme, versions, enforcement, tests/run
tests/run       # the kit's checks on throwaway projects (minutes)
tests/run WORD  # only the sections whose "# --- " heading holds WORD (seconds)
tests/enforcement # ENFORCEMENT.md classifies every rule of every practice
tests/links     # every relative link in the docs resolves
tests/names     # every kit script, flag, path and setting the docs (and the scripts' messages) name exists
tests/settings  # templates/config lists every setting lib.sh declares, and only those
tests/readme    # README names every top-level entry, practice, guide and script; how-it-works has a row per command
tests/docs-touched MSG  # the commit-msg hook: a changed script's docs change too, or `Docs: <why>`
tests/versions  # the plugin's version is the newest release in CHANGELOG.md
tests/example   # the kit end to end on examples/rust-workspace (needs Rust)
```

The pre-commit hook runs `tests/check`, and the commit-msg hook asks a
commit that changes a check for its `Proven:` line (once per clone:
`git config core.hooksPath .githooks`). Until 2026-11-12 the checks ran
only in CI, and a commit that failed shellcheck reached main.

CI (.github/workflows/ci.yml) runs all of them, tests/run on Linux and
macOS, plus actionlint and the commit-message check. tests/run needs
Node and Chrome (check-ui renders boards); without them it fails, as the
gate does. Until 2026-11-18 CI also ran tests/mutate, 141 stored breaks
in twelve macOS shards, about an hour on every push; it is gone.

## Adding a practice or a project

guides/fold-in-a-project.md. Next in line: Obálka (React Native, a
`typescript/` folder) and the dorhawk.software website (`web/`).
