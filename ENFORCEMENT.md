# Enforcement

Every rule a machine can check is enforced by a gate the agent can't
skip: a script run by claude-hook (after each edit, and before an
agent's turn ends), by the git hooks, or in CI, whose findings go back
to the agent to fix. This is where each rule stands
([CLAUDE.md](CLAUDE.md), "Every rule a machine can check is a gate").

- **gate**: enforced; the script and where it runs.
- **partial**: part is enforced; the rest is the next check to build.
- **todo**: a machine could check it, and nothing does yet.
- **review**: it needs a person's judgement (taste, wording, whether
  an icon is ugly); reviewers check it.

Today: 18 gate, 137 partial, 130 todo, 57 review
(audited rule by rule on 2026-11-15, each claim checked against the
scripts, not the docs). `tests/enforcement` fails when a practice has a
rule this file doesn't list, or lists one that's gone. The todo and
partial rows are the work list; [ROADMAP.md](ROADMAP.md) ranks it.

## Any project (common/)

### [common/agent-working-rules.md](common/agent-working-rules.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Builds run at the lowest priority | partial | claude-hook and pre-commit run their own lint/coverage under nice -n 19 | The agent's own heavy commands (cargo/npm/xcodebuild/gradlew/docker, git commit) are not checked: a PreToolUse Bash hook should refuse them unless prefixed with nice -n 19. |
| The disk keeps a floor | partial | claude-hook runs disk-guard after every Bash command (exit 2 to the agent), on every disk the builds write to: cargo's build directory, Xcode's DerivedData, Gradle's home and build folders, node_modules and .next | Only cargo's incremental caches are cleared on its own (DerivedData, Gradle and npm caches are listed, never deleted: another build may be using them), and lint never checks that .claude/settings.json actually registers claude-hook (install adds it only with --templates; the plugin ships no hooks). |
| Never a new target directory | todo | - | A PreToolUse Bash hook (claude-hook) should refuse commands that set CARGO_TARGET_DIR or pass --target-dir outside the project's target/, and disk-guard could list new top-level folders on the build disk. |
| Never `nix … path:` on a repo with a target folder | todo | - | A lint.d grep for flake references written as path: in scripts/ and .github/, plus a PreToolUse refusal of `nix ... path:` commands; nothing in the kit does either. |
| Builds go to the build disk | todo | - | A PreToolUse hook should refuse CARGO_BUILD_BUILD_DIR/CARGO_TARGET_DIR/--target-dir overrides, and disk-guard should fail when a configured BUILD_DISK is set but cargo metadata's build_directory is not under it. |
| Development builds aren't installed | review | - | Whether an instruction to the developer installs something is in the agent's chat messages, not in files a script sees. |
| Rebuild before saying "restart" | todo | - | A Stop hook could compare target/debug/<app> mtime with the newest changed source and fail with "rebuild first" when the binary is older. |
| Release only on a green main | todo | - | The kit ships no release script; a shared release script and release workflow job should refuse unless `gh run list --commit $SHA --status success` covers every job on main's tip. |
| Quote measured CI timings | review | - | A duration quoted in a chat message and its source are only visible to a reader of the conversation. |
| Keep going on an agreed plan | review | - | Whether a stop was for a question only the developer could answer is judgement. |
| Feedback is asked in a questionnaire | partial | check-asked, from claude-hook at the end of the agent's turn (Stop): a last message that asks in prose (a handover heading, a closing question, two or more questions, "say if", "let me know which") in a turn with no question-dialog call is sent back. | Whether one questionnaire or one question after another fits, and whether each step stands alone, is judgement; a question worded as a statement isn't seen. |
| Screenshots don't flash the screen | todo | - | A PreToolUse Bash hook could count desktop-portal/full-screen capture commands (gnome-screenshot, screencapture without -l/-R, portal calls) and refuse past two per session; low value. |
| Long gates run in the main session | review | - | Which agents run, and whether a sub-agent waited on a long gate, is visible only to the session that started them. |
| Only the lock's own script waits for the lock | todo | - | A PreToolUse claude-hook could refuse a Bash command that polls a `*.lock` path in a loop (`until [ ! -d …lock ]`, `while [ -e …lock ]`). |
| Write down what is deferred | review | - | Deciding what was deferred is judgement; the mechanical parts are the not-now.md rules. |
| Simulators run one at a time until the machine is measured | todo | - | A PreToolUse claude-hook could refuse `xcrun simctl boot` (or a second emulator) while another device is booted (`xcrun simctl list devices booted`), unless the project's config names a measured limit. |
| Don't edit a script while it runs | todo | - | A PreToolUse claude-hook could refuse an Edit or Write to a shell script that a running process executes (`pgrep -f <path>`). |

### [common/changelog.md](common/changelog.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Written for users, in the product's voice | review | - | Product voice and whether a user would understand the line need a reader (the bold-headline format is covered by the Fixed kinds parser todo). |
| Fixed kinds | todo | - | No kit script parses CHANGELOG.md: a lint step should refuse any ### heading outside New/Better/Changed/Fixed/Underneath (in that order) and any bullet not shaped `- **headline** body`, run by lint (claude-hook, pre-commit, CI). |
| Same commit, dependency updates too | todo | - | The doc itself says neither check exists: CI/pre-commit should fail a diff touching Cargo.lock/package-lock.json/Podfile.lock/gradle lockfiles that doesn't touch CHANGELOG's Unreleased section, and fail when a released section differs from its text at that release's tag. |
| The changelog is the release notes and What's new | todo | - | No kit release workflow or script: it should build the GitHub release body from the version's section and fail if they differ, and count each language's store notes (Play 500, Apple 4,000) after folding, stopping before the tag; the include_str! parse test is the project's own. |

### [common/ci-caching.md](common/ci-caching.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The workflow header | partial | kit's own reusable workflows declare permissions contents: read; rust-setup sets CARGO_TERM_COLOR and line-tables-only | Nothing checks a project's own workflow headers: a workflow lint (lint.d or CI) should require branches-ignore dependabot/**, concurrency with cancel-in-progress: true and top-level permissions: contents: read. |
| Private repos: CI minutes are a budget | partial | pre-commit and claude-hook run the same lint/coverage locally; lint checks git hooks are installed | Nothing checks, for a private repo (gh api visibility), that macOS/Windows jobs run only on tags or workflow_dispatch and docs-only pushes are skipped; the monthly billing read stays human. |
| Caches are saved by main only | partial | actions/rust-setup saves its cache only on the default branch (save-cache: main) | Hand-written actions/cache or actions/cache/save steps are not checked: a workflow lint should require an if: on the default branch for every cache save. |
| Spend the 10 GB on purpose | partial | actions/rust-setup sets CARGO_PROFILE_DEV_DEBUG=line-tables-only | Total cache size is not measured: the prune-caches job could sum `gh cache list` sizes and fail above a headroom threshold (e.g. 8 GB). |
| The toolchain version is in the cache key | partial | actions/rust-setup uses Swatinem/rust-cache, whose key includes the rustc version | Hand-written cache keys are unchecked: a workflow lint should require a toolchain-version expression in every actions/cache key. |
| Toolchains come from the project's own files | todo | - | A workflow lint should refuse a literal rust-toolchain, go-version/node-version/java-version/NDK versions when go.mod/.nvmrc/engines/build.gradle name them, and any @latest tool install. |
| Prune the caches a newer one replaced | partial | rust-ci.yml's caches job runs actions/prune-caches after check on the default branch | In a project's own workflows nothing verifies the prune job's needs: lists every job that saves a cache. |
| Sweep target directories you cache by hand | todo | - | sweep-target ships but nothing requires it: a workflow lint should require a sweep-target step before any actions/cache save of a target/ path. |
| One build per job | partial | rust-ci.yml builds and tests in one job; check-coverage runs extra scripts in the same build | No check on a project's workflows or logs: refuse `cargo test -p`/`cargo build -p` in workflows, or count "Compiling <workspace crate>" once per job log. |
| Split the slowest suite, not the whole run | todo | - | A scheduled report job could read `gh run view --json jobs` and warn when the longest job exceeds 1.3x the second longest; low value. |
| Time limits come from measurements | partial | rust-ci check job has timeout-minutes; rust-setup wraps apt in timeout 300/900 | A project's own jobs and network steps are not checked for timeout-minutes; the measured-at comment stays a review item. |
| Artifacts are named per attempt | todo | - | A workflow lint should require ${{ github.run_attempt }} in every upload-artifact name that a download-artifact in another job reads. |
| Secrets reach only the steps that need them | todo | - | A workflow lint should refuse secrets. in workflow/job-level env and in step env of steps that run cargo/npm/gradle; note actions/rust-lint itself puts the private-terms secret in the env of the step that runs cargo clippy (build scripts can read it). |
| Pin third-party actions by commit | todo | - | No test enforces it in this repo (actionlint doesn't): tests/check should fail on any uses: whose ref isn't a 40-hex SHA except ./ and dorhawk-software/practices; the doc's own grep would match the practices@v1 lines. |
| A build made as a check publishes nothing | todo | - | Check scripts should export SENTRY_DISABLE_AUTO_UPLOAD=true (lint.d grep) and fail when their build log contains upload lines. |

### [common/claude-md.md](common/claude-md.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Rules and pointers in CLAUDE.md; detail in docs/engineering | todo | - | Size part is checkable: lint should fail when CLAUDE.md exceeds a configured CLAUDE_MD_MAX characters (rule vs detail stays with review). |
| A handoff file is not a CLAUDE.md | review | - | Telling a standing rule from history or a deferral in a handoff file needs reading. |
| Every rule records its origin | todo | - | A pre-commit/lint.d check on CLAUDE.md's diff could require every added line with never/always/must to carry a date (YYYY-MM-DD) or "decided/asked for/chosen"; heuristic but deterministic. |
| The owner's words, quoted and dated | todo | - | A lint.d check that every feature record (configured spec glob) starts with `**Input**: Owner, YYYY-MM-DD: "...".` |
| Known gaps beside the rule, not a reworded rule | review | - | Whether the product falls short of a principle, and the wording stays as decided, needs judgement; only the dated "> Known gap (date)" shape is mechanical. |
| "Until <date>" notes keep the old behaviour visible | review | - | Whether a change altered behaviour and the old one is recorded needs reading the change. |
| Milestones say what was built and how it was proven | todo | - | Structure is checkable: each milestone part in docs/engineering/milestones.md has Built/Proven by/Found/Deferred lines and names a test path that exists; content quality stays review. |
| Tried by real people: a checklist per platform | review | - | Whether real people tried the software is a human fact; only the file's existence and tick format are mechanical. |

### [common/commits.md](common/commits.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The subject is the outcome | todo | - | check-commit-msg checks only session IDs and private terms: it should refuse a subject over ~72 characters or a conventional prefix (feat:/fix:/chore:...), allowing CI:/Release:/Tests:/Scripts:; outcome wording stays review. |
| The body says why, with numbers, and how it was proven | review | - | Whether the body explains why and how it was proven needs a reader. |
| Co-Authored-By yes, session IDs never | partial | commit-msg hook (check-commit-msg); lint fails when hooks aren't installed (not in CI); this repo's ci.yml and practices-ci.yml (.practices/bin/ci) re-check pushed commits | rust-ci.yml never re-checks pushed commit messages, so --no-verify commits pass in Rust projects; PR descriptions are never checked; a present Co-Authored-By trailer on agent commits is not required. |
| Stable IDs survive a rewritten history | review | - | Whether a commit implements a feature record, and which ID it should cite, is judgement. |
| Trailers come last | todo | - | check-commit-msg should require that any Co-Authored-By line is printed by `git interpret-trailers --parse` (nothing after the trailer block), run in commit-msg and CI. |
| One commit identity per repository | todo | - | pre-commit/lint should fail when `git config --local user.email` is unset or differs from a GIT_EMAIL in .practices/config, and CI should check the pushed commits' author emails. |
| Pushing is stated, not assumed | todo | - | lint could check that CLAUDE.md has a Git rules section with a line about pushing; whether it fully answers "may I push?" stays review. |
| Release commits are just the version | todo | - | No kit release script/workflow: on a v* tag, CI should check the subject is `<Product> X.Y.Z` and `git show --stat` touches only configured version files and CHANGELOG.md. |

### [common/crash-reports.md](common/crash-reports.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Consent first: nothing starts before the user agrees | todo | - | A project-written check (fresh-install network capture, or a guard that the crash SDK's init is only called from the consent module); nothing in the kit. |
| Check every hook in the vendor's code, not its docs | review | - | Finding every data path an SDK has means reading the vendor's source; the per-kind test is project-written. |
| An allow-list scrubber, seeded with what the device knows | todo | - | A project test feeding each seeded identifier through the scrubber; nothing in the kit. |
| Three tiers, three rules | todo | - | Partly mechanical: eslint no-console as an error and a guard that the debug-tier folder imports no network API; nothing in the kit checks either. |
| Expected refusals aren't reported | todo | - | A project test per refusal code plus one other code still reported; nothing in the kit. |
| A crash report from the field becomes a test | review | - | Linking a crash-report issue to its test needs judgement. |

### [common/english-code.md](common/english-code.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Code is in English, even when the product isn't | partial | check-english: a letter outside ASCII in an identifier (Swift, Kotlin, Java, Python, JS/TS, Rust, Go, shell, JSON keys, Xcode catalog keys) or in any tracked path's folder or file name; with the project's word list (ENGLISH_WORDS, .practices/foreign-words), a listed word in an identifier, a path or a whitespace-free string literal, split at camelCase, snake_case, kebab-case and dots, whole words only; a string equal to a translation value (ENGLISH_TRANSLATIONS) is copy; `practices-allow english: <reason>` of three words or more, ENGLISH_EXCLUDE for paths, the ratchet .practices/english-baseline (lint, claude-hook after edits and on Stop, pre-commit) | Comments and developer docs in another language, a name in a language with no word list beyond its letters outside ASCII, and whether a name says what it does: review. |

### [common/product-site.md](common/product-site.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The facts are in the served page's text | partial | check-site (lint, claude-hook after edits and on Stop, pre-commit): each price with its currency and each system version of a page's JSON-LD is in the served text; JSON-LD that doesn't parse | A page without JSON-LD, a site built outside git (a deployed URL), a price of 0, a launch date and a status aren't read. |
| One fact reads the same everywhere | partial | check-site: the prices of an index.html's JSON-LD in its text and in the llms.txt beside it | Dates, statuses, other pages' text and the store listing aren't compared. |
| The answer crawlers aren't shut out | partial | check-site: a `Disallow: /` that a search or answer crawler obeys | A partial Disallow, a noindex on a page and the host's own bot settings aren't read. |
| It says who it's for, and who it isn't for | review | - | Whether a stranger could tell who the product is for needs a reader. |

### [common/simple-code.md](common/simple-code.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Trust the contract | partial | check-contracts, in pre-commit and lint by hand (claude-hook: its first layer only): each language's redundant-condition rule on as an error (ESLint no-unnecessary-condition, Kotlin allWarningsAsErrors, Swift SWIFT_TREAT_WARNINGS_AS_ERRORS, Java Error Prone + NullAway + -Werror); then, per code file, the OpenAPI schemas and operations it names and the docs and bodies of the functions it calls go to the claude CLI (Read, Grep, Glob to look further), with the specification lines that name what the file names; each line that could hold a guard gets its own verdict, one left out is asked again and then fails; on named files, the functions that differ from HEAD; the baseline holds each known guard by its line; cached by content, fails closed | On GitHub Actions outside pre-commit, and in claude-hook, only the first layer runs: a project without the git hooks is asked by hand only. The model's verdict is a reader's judgement: a guard it leaves alone may still be redundant. Python and Go have no first layer (mypy's warn_unreachable, staticcheck's SA4 checks could be one). |
| Take what you use | partial | check-simple: a parameter whose every use reads the same one member (a Java getter, a property elsewhere), in Java, Kotlin, Swift, JS/TS, Rust, Go and Python; the language's own values and overrides left out | Two members read from a big object pass; a protocol requirement Swift doesn't mark as override needs the marker. The reviewer judges the rest. |
| Return early | partial | check-simple: a body whose last statement is an `if` holding most of it (5 lines or more), or that ends in `if … else return/throw` | An early-return shape in the middle of a body (a loop's wrapped body, `if … else continue`) isn't read yet. |
| Functions stay under the ceilings | gate | check-simple, in lint, claude-hook after each edit and before the turn ends, and pre-commit: complexity (SIMPLE_CCN, 10), nesting (SIMPLE_NESTING, 3), lines of code (SIMPLE_LINES, 60), parameters (SIMPLE_PARAMS, 4) per function, in main code and tests; a ratchet (SIMPLE_BASELINE) | - |
| Files stay under the size limit | partial | check-size over every code language (Rust, Swift, Kotlin, Java, Go, Python, Dart, JS/TS; minified, vendored and generated code left out; a size-allowlist that only shrinks) in lint (claude-hook after any stack's build or tests, pre-commit when code in these languages is committed, CI rust-lint and practices-ci.yml) | The line at the top of each module saying what it is (Rust's `//!`) is unchecked. |
| Magic numbers have names | todo | - | The kit ships no literal linter (Crake's lint-literals is project-local in lint.d); ship it as a lint step that fails on numeric literals other than 0/1/2 outside const/static/enum/tests without `// literal:`, Rust first; other languages have nothing. |
| Errors are written for people | review | - | Whether a message reads as a finished sentence a person understands, whether a string is user-facing, and whether each flow offers a retry or a way back, need reading the flow. |
| What nobody calls is deleted | partial | check-unused, in lint, claude-hook before the turn ends, and pre-commit: each function, property and type that Kotlin and Swift declare, each Rust pub item and each TypeScript or JavaScript export, that no main code names, all read together (an inline #[cfg(test)] module is tests); App Intents conformers, and the requirements iOS calls on them inside the conformer's body, count as called; a ratchet (UNUSED_BASELINE) | It reads names: two declarations of one name hide each other, and so does a function that calls only itself. Enum entries, one-line constructor parameters, a struct's pub fields and Java aren't read. A requirement's name in an extension that doesn't restate the conformance, or in a type nested inside a conformer, is read as the body's. |
| Simple, not spaghetti | review | - | Whether a unit has one job, and whether a split decoupled it, takes a reader. |

### [common/typed-code.md](common/typed-code.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| A structure is a type, never a map | partial | check-types (map, any, key, unchecked), in lint, claude-hook after each edit and before the turn ends, and pre-commit: Kotlin, Java, Swift, TypeScript, Rust; JavaScript's keys, and a JavaScript file nobody type-checks | A class whose fields are all optional, and a map behind an inferred type, take a reader. |
| A closed set is an enum | partial | check-types (closed, literal, table, const, order): the declared names, comparisons, tables, constants and map order | A name outside the list and TYPES_CLOSED is missed. TypeScript reads comparisons only of a name declared `string`. |
| A value has its own type | partial | check-types (id, date, unit, alias, swap, number, text): the declared name against its primitive type, and two parameters in a row of one primitive | A number whose name ends in s reads as a count. A type that only renames its value takes a reader. |
| A record is not a list or a pair | partial | check-types (pair, list, index, parse) | A list read at position 0 only, and a position held in a variable. |
| An escape stays where it is listed | gate | check-unsafe in lint (claude-hook, pre-commit, practices-ci.yml, CI rust-lint): Rust's unsafe, Swift's force unwraps, try!, as! and unsafe memory, Kotlin's !!, as unknown as and @ts- comments, outside UNSAFE_ALLOWED, unmarked, past the ratchet | Read by pattern on code with comments and strings blanked: a Swift operator overload named `!` would read as an unwrap. |
| The boundary is one file, named | partial | check-types: a boundary file's raw values only (never a map, a table, a closed set, a pair); each line has its file, its reason and a raw value that needs it; no exclude hides a file, a marker that covers nothing and a baseline that grew fail | Whether a raw value belongs at the boundary takes a reader. A hand-written file in a folder named build or target is not read. |

### [common/scratch.md](common/scratch.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| What is big goes to the scratch place | partial | check-scratch, in lint, claude-hook after each edit and pre-commit: a test result bundle or a browser profile put in the temp folder on one line | A path held in a variable, and output that isn't known to be big, take a reader. |
| A run removes what it wrote | partial | check-scratch: a script that makes a temp folder and removes none; `scratch` sweeps the ended runs of its name | Whether the removal covers every way out takes a reader. |
| A headless Chrome downloads nothing | partial | check-scratch: Chrome started headless in a file without the flags | Chrome started by a library (Playwright, Puppeteer) isn't read. |

### [common/gates.md](common/gates.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Prove the gate can fail | partial | tests/run and tests/example (this repo's pre-commit and CI) prove each kit checker fails on its fault | In projects nothing runs a canary: lint should run check-private against a planted term and each lint.d check against planted bad input, failing if any passes. |
| Every finding says how to fix it | partial | Kit scripts print the fix in their messages; tests/run checks exit codes | No test asserts any message's text (fix/why parts), and nothing checks project lint rules' messages. |
| A rule a machine can check runs where the agent can't skip it | partial | check-hooks (pre-commit) fails when .claude/settings.json stops running claude-hook after edits or on Stop; tests/enforcement fails when a rule here goes unclassified | The todo rows in this file: each is a check still to build. |
| A check is benchmarked before it ships | partial | check-cost, in pre-commit, lint and this repository's tests/check: a check in CHECK_FILES changed without its benchmark (bench writes it), a ceiling passed, a model call that can't be metered | Whether the project measured is a fair one, and how often a machine runs the check, are review. Without CHECK_FILES only the model calls are read. |
| A new check is broken once, then trusted | partial | check-proven, run by check-commit-msg (the commit-msg hook): a commit that adds or changes a file in CHECK_FILES carries a Proven: line of three words or more; this repository's own commit-msg hook sets CHECK_FILES to the kit's scripts and hooks | Whether the break was really tried and failed on the check's own case is review. CI's pushed-commit check doesn't know a commit's files, so a commit made with --no-verify isn't asked. A lint for a stored mutation suite (a mutants list, a SHARD) was left out: once the kit's list was gone it would match only unrelated words. |
| A rule is an error, or it's off with a reason | partial | check-warnings in lint (claude-hook, pre-commit, CI): Cargo's workspace denies warnings and every crate takes its lints; ESLint scripts pass --max-warnings 0 and the gate runs one; every Xcode target and Package.swift builds Swift with warnings as errors; Gradle sets allWarningsAsErrors; a stack left out needs WARNINGS_OFF with its reason | An ESLint config's "warn" levels aren't read (--max-warnings 0 makes them fail instead); the count and reason beside a rule turned off, and the reasons on #[allow]/eslint-disable, aren't checked (ship @eslint-community/eslint-comments/require-description); Android lint's warningsAsErrors isn't read. |
| The gate visits every file | partial | check-ui and check-page read git-ignored boards and pages too; check-size and check-private walk git ls-files; clippy --all-targets and cargo fmt --all | No check that tsc/eslint's file list matches git ls-files for JS/TS; .rs files outside any module tree aren't seen by fmt/clippy; shell scripts in projects aren't linted at all. |
| A page is measured with its style | gate | check-ui (pre-commit, claude-hook, lint) and check-page (lint), the rule `missing`: a stylesheet, script or font that didn't load fails the page, and nothing else is reported on it | - |
| An exemption is a line, never a file | partial | check-types: boundary kinds, stale lines and markers, counts in its last line, no growing baseline; tests/run plants each kind behind the boundary; check-simple, check-english and check-site say how many files an exclude left out, and where | check-simple, check-english and check-site leave whole paths out and count them; check-size (SIZE_EXCLUDE) and the other checks' file lists don't count theirs. |
| Adoption says what is off | gate | bin/install ends with each part that is off (claude-hook in .claude/settings.json, the git hooks, and in a project with a UI the cold reads while COLD_READ_SHOTS is empty) and how to turn it on; tests/run installs in each state, the cold reads' off line included | - |
| A subset iterates; only the full run gates | review | - | Whether a claim, a merge or a push to the shared branch rested on a partial run is in the conversation; the project's own hooks run the full set. |
| Cache by content, never by time | review | - | What a cached result is made of is each gate's own; the proofs (a design-only change caught without the simulator, a code change reshot, kept files byte-identical) are read in the commit. |
| A slow gate prints each phase's time | todo | - | check-ui and check-ui-tests could print each phase's time and the total, and tests/run assert the lines. |
| A ratchet for a rule you can't meet yet | partial | check-size's .practices/size-allowlist; per file, the baselines of check-unsafe, check-unused and check-english; per board or file and rule, check-ui's UI_BASELINE, check-copy's COPY_BASELINE, check-scale's SCALE_BASELINE (an old per-file one refused), check-views' VIEWS_BASELINE and check-motion's MOTION_BASELINE (a line for a file that isn't there any more fails on every run, ratchet.py), whose held findings every run counts and --held lists (claude-hook, pre-commit, lint, CI) | A count per file and rule lets a new finding beside a fixed one through (ROADMAP.md). No baseline for skips or todo! counts. check-warnings, check-ui-tests and check-surface have no ratchet yet (ROADMAP.md). |
| A size limit is met by splitting, never by trimming | review | - | Whether user text was shortened or a plural dropped to fit needs reading the diff. |
| Audit only what ships; re-check every accepted advisory | partial | cargo deny advisories in lint (claude-hook, pre-commit, CI) and daily rust-advisories.yml | deny.toml ignore entries need no reason or expiry check, dev-dependencies aren't excluded, and there is no shipped-bundle audit for npm. |
| Licence notices from what ships; anything unknown fails | partial | cargo deny licences allow-list (unknown licence fails) in lint/CI | No generated notices file committed and regenerated-diffed in CI, and hand-listed native/font/vendored components aren't checked. |

### [common/it-just-works.md](common/it-just-works.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The product decides, not the user | review | - | Which choices a signal could make for the user is product design. |
| The app loads it by itself | partial | check-ui load (boards) and check-views load (Swift, a Button's words or its String Catalog key's; a load…() or fetch…() only a Button calls), words from copy-rules/<lang>.mjs loadButtons, in claude-hook, Stop and pre-commit; check-views in lint too | Kotlin, Compose and the web's code aren't read; any other step the app could take by itself is review. |
| Settings are preferences, not workarounds | review | - | Telling a preference from a workaround is product judgement. |
| What it leaves behind says whose it is | todo | - | A journey test running the product with a temp HOME could assert every new path under Documents/Desktop/Downloads/~ sits under the product-named folder; project-written. |

### [common/not-now.md](common/not-now.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Write it down in the same commit | todo | - | A lint.d check could match each not-now.md entry's headline to a line in CLAUDE.md's "Not now" list (and fail when a commit body's deferred list adds no not-now.md entry). |
| Fail loudly instead of a silent stub | todo | - | lint should deny clippy::todo/unimplemented (or grep todo!/unimplemented!/throw new Error("TODO")) unless the same or previous line points at not-now.md. |
| Decided "left as it is" is also written down | review | - | Deciding to leave a limitation as it is is judgement; the entry shape is the not-now.md format. |

### [common/outside-projects.md](common/outside-projects.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The identity is the maintainer's | review | - | Whether a proposal still looks like the same tool needs a reader with both pictures. |
| The broken comes first, a redesign is their choice of two | review | - | What is a fault and what is taste, and whether an option is drawn fairly, is judgement. |
| Who it comes from is agreed before the first push | todo | - | A PreToolUse claude-hook could refuse `git push` and `gh repo fork` to a repository that isn't the upstream's unless the project's config names the agreed fork owner, commit email and gh account, and they match. |
| Their rules win, and the kit stays out of their repository | todo | - | A private install (`bin/install --private`) could write the kit's paths to .git/info/exclude, and a pre-push check refuse a branch whose diff against upstream holds any of them. |

### [common/privacy-public-repos.md](common/privacy-public-repos.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Made-up names and documentation addresses | partial | check-private refuses listed terms (pre-commit, commit-msg, lint via claude-hook, CI) | Unlisted real hosts/addresses pass: a check should refuse IP literals outside RFC 5737/3849/private/loopback ranges and host names not ending in .example/.internal/.test. |
| Real findings live in a git-ignored local file | partial | check-private refuses a dev/private-terms that git doesn't ignore | Nothing checks `git check-ignore CLAUDE.local.md`; lint should fail when CLAUDE.local.md isn't ignored. |
| A denylist the hooks refuse, failing closed | gate | check-private in pre-commit, commit-msg (check-commit-msg), lint (claude-hook) and CI (actions/rust-lint), fail-closed; tested in tests/run | Gaps: CI skips (with a warning) when the secret is absent, and non-Rust projects have no kit CI workflow running it. |
| People appear as roles | review | - | A person's name can't be told from other words by a script (list known names in private-terms to catch them). |

### [common/releases.md](common/releases.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Every version is semver | partial | check-version in lint (claude-hook, CI) and pre-commit: every version in Cargo.toml, pyproject.toml, package.json, plugin.json, app.json, MARKETING_VERSION (Xcode project, .xcconfig), project.yml, *Info.plist, versionName, pubspec.yaml and the changelog's headings is X.Y.Z (a pre-release as X.Y.Z-rc.1, a build only as +N), and VERSION_FILES agree; check-commit-msg refuses a release commit (its changelog gains a version's section; merges, cherry-picks, reverts and rebases aren't judged, or VERSION_PRODUCT and a version) whose subject isn't `<Product> X.Y.Z`; the pre-push hook refuses a tag named as a version that isn't vX.Y.Z, vX.Y.Z+N or a major alias vN | The store's version record, a website and an about screen aren't read; a release that changes no changelog, in a project without VERSION_PRODUCT, isn't read as one; a version file of a kind it doesn't know passes. |
| Only a green main is released | todo | - | No kit release script/workflow (phase 2): the script and the workflow's first job should require `gh run list --workflow ci.yml --commit $SHA --status success` and tag that SHA. |
| One command from Unreleased to the tag | todo | - | No shared release.sh: clean tree equal to origin/main, non-empty Unreleased, kinds only, version set everywhere, resumable; all deterministic. |
| The workflow re-checks, then publishes in safe order | todo | - | No shared release workflow: notes job checks a dated section, version files equal the tag and CI passed; a workflow lint for concurrency release with cancel-in-progress: false. |
| A rehearsal that publishes nothing | todo | - | A workflow lint should require every publishing step in release.yml (gh release create, store uploads) to be gated on github.event_name == 'push'. |
| Build numbers come from the CI run | todo | - | A workflow lint should require build numbers from github.run_number (Android run_number*100+run_attempt) and a comment next to the workflow's name. |
| Check the artefact before the store or registry sees it | partial | check-ios-artefact: an .ipa or .xcarchive's device families and each binary's entitlements (claude-hook after the agent archives) | Bitcode (otool -l \| grep __LLVM), per-architecture native symbols, Android .aab files, a Windows .exe that names VCRUNTIME140, and a release workflow that runs it before upload. |
| Slow external steps get honest timeouts | review | - | The limit's multiple and whether the failure message tells slow from refused need judgement (timeout presence is covered by the CI time-limits check). |
| Dependencies: the platform's packages, or bundle and own the updates | review | - | Whether bundled software is provided by the platform's package manager is a packaging judgement. |

### [common/testing.md](common/testing.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Nothing touches the developer's machine | review | - | What a test script could read or change on the machine needs a reviewer. |
| A journey suite is the regression suite | partial | check-coverage runs every cargo test (journey included if it is one) in pre-commit and CI | Nothing checks that a new window/menu item/flag/shortcut adds a journey step, or that the journey runs on every system. |
| One scenario per test, run everywhere | partial | check-coverage sets PRACTICES_SKIP_LOG and prints the skip count and reasons (pre-commit, CI) | A rising skip count fails nothing: a per-system skip baseline (like size-allowlist) should fail when skips rise or fall unrecorded. |
| Failures explain themselves | review | - | Whether a failure message lets you tell what went wrong needs a reader. |
| A step for every IPC call | todo | - | A project guard could list IPC methods from the interface definition (D-Bus XML, proto, enum) and require each to appear in the contract test. |
| Red before green | todo | - | CI could run a PR's added/changed tests against the base commit's non-test code and require them to fail; nothing checks the commit-body line either. |
| No retries for flaky tests | todo | - | A lint.d grep should refuse retry options in workflows and test config (nextest retries, --retries, jest retryTimes, retry actions, rerun-failed). |
| A stuck renderer is asked once more; a failed comparison never is | review | - | Telling a renderer that gave no answer from a comparison that failed needs reading the gate's code; the forced-hang proof is read in the commit. |
| Real-machine bugs become tests | review | - | Linking a person's bug report to its test needs judgement. |
| A feature is done once it is walked in the real app | review | - | A walk in the real app is done by a person. |
| Fakes refuse what they weren't told | review | - | Whether a fake is permissive is shown by mutating a project's tests; the kit can't detect fakes generically. |
| No real network in tests | todo | - | For Jest, the kit could ship a Jest setup file (or check that a setupFiles entry from `jest --showConfig` assigns a throwing global.fetch) and a canary test calling fetch that must fail. |
| Platform code behind an interface, with a test double | todo | - | Rust: a lint step could fail on `#[cfg(target_os` / `cfg!(target_os` outside `**/sys/**` with a shrink-only allowlist, and on OS-only crates outside [target.'cfg(...)'.dependencies]; rust-ci has no `cargo check --target x86_64-pc-windows-gnu` input. TypeScript: ESLint no-restricted-imports / import/no-restricted-paths forbidding services/ from importing screens/ and app/; not shipped. Stub quality stays review. |
| A timeout is not a fix for slowness | todo | - | Fail when `jest --showConfig` testTimeout exceeds 5000 or setup calls jest.setTimeout, and when pre-commit's NPM_TEST output contains "failed to exit gracefully" / open-handle warnings. |
| UI tests pin the app's language | partial | check-ui-tests (lint, claude-hook, pre-commit): each Swift file that launches XCUIApplication() names a UITEST_LANGUAGE argument | Espresso, Detox, Maestro and Playwright tests aren't read. |
| The service's test environment, never production | partial | check-private refuses test-account IDs, but only if the project lists them in dev/private-terms | Nothing requires the IDs to be listed or that test passwords come from env; the test-account banner and per-account environment are project tests. |
| A guard test per incident, proven able to fail | review | - | Which incidents need a guard is judgement; the self-test is the project's own. |
| Golden fixtures written by the old code | todo | - | A project check that each schema version in code has a fixture with a recorded source commit that exists in history. |
| Two implementations, one known answer | todo | - | A project test that the fallback opens every device-captured vector byte for byte; nothing in the kit. |
| Coverage floors only rise | partial | check-coverage floors for Rust (cargo-llvm-cov), JavaScript and TypeScript (Jest or Vitest json-summary, or COVERAGE_JS) and Swift (an .xcresult, read with xccov): pre-commit on Rust or JS/TS changes, CI rust-coverage and practices-ci.yml refuse a floor lowered against the base | Swift is measured only where the project's test script passes its .xcresult (no kit iOS CI); Kotlin isn't read; a folder well over its floor is only advised, not failed. |

### [common/voice.md](common/voice.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The product speaks as itself, never as "we" | partial | check-voice: "we" in English and Czech, in any case (pronouns, jsme/budeme, the -me verb), in string literals, ternary branches, JSX text, JSON, .strings, .xcstrings, .ftl, .po, strings.xml, store text, the changelog, content/, web pages and design boards, each in its language (path, block, element lang, or COPY_LANG) (claude-hook after edits and on Stop, pre-commit, lint); a line marked `practices-allow voice: <reason>` passes, a mark with a reason under three words is a finding | "I" is review (the person's own words use it); an inclusive "we" (a companion and the person together) passes on its mark, and whether it really is inclusive, in a product built as a companion, is review; other languages only through VOICE_WORDS. |
| Each language's grammar is checked | partial | check-copy: each language's rules (copy-rules/<lang>.mjs: cs, en, es, and the project's own) on its own copy, by <html lang>, path or block; copy that names no language, a language without rules, and an exception without a reason are findings; boards and VOICE_FILES; a ratchet per file and rule (COPY_BASELINE), its held findings counted on every run and listed by --held (claude-hook after edits and on Stop, pre-commit, lint) | Boards are read as written: text a script writes at load isn't read. Wording that is wrong but not mechanical stays with the reviewer. |

## UI design (ui/)

### [ui/README.md](ui/README.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| What belongs here | partial | tests/readme (kit's own gate, links each ui page from README.md) | Still unchecked: a doc lint that every '## ' rule has What/Why/Apply/Check paragraphs and its Why links or dates an incident. |

### [ui/behaviour.md](ui/behaviour.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| No layout jumps | review | - | Seeing that nothing moves while a screen loads needs a person watching it. A GPUI app's own window tests hold it with the still check (rust/gpui.md); no kit script does. |
| Text takes its container's width | review | - | Only a walk on the platform that measures text short (Android, for React Native) proves it; a clipped last word needs a person reading the screen. |
| A control fades as one piece | todo | - | A lint could flag opacity on a React Native container with children lacking needsOffscreenAlphaCompositing; the colour match on each platform stays review. |
| The largest text size and reduced motion | partial | check-ui-tests: an iOS project's UI test run sets a large text size on an iPhone SE simulator (lint, claude-hook, pre-commit) | Still mechanical and unchecked: render tests at the largest font scale, a lint for fixed height on text containers and for animations not reading useReducedMotion or prefers-reduced-motion, and a 44 pt touch-target check; Android, the web and GPUI aren't read; the walk stays human. |
| Every screen fits the smallest window at the largest text size | partial | check-ui-tests (lint, claude-hook, pre-commit): an iOS test run names an iPhone SE simulator and sets a large text size | That the run happens (no kit iOS CI), that every screen is reached with its main button asserted on screen, dark mode, and the smallest window on Android, the web and the desktop, aren't checked. |
| A sheet sized to its content scrolls when it is taller than the screen | partial | check-views detent (lint, claude-hook, Stop, pre-commit): in Swift, a .presentationDetents with a .height(…) on a stack, or on a property, function or struct of the same file, with no ScrollView, List, Form or .onScrollGeometryChange in it; practices-allow detent | A view made in another file and handed to the sheet; whether the sheet really fits at the largest size (a UI test that scrolls to each button); Kotlin, Compose and the web. |
| An accessibility audit runs on every screen, the first-run ones too | partial | check-ui-tests: some XCUITest calls performAccessibilityAudit, and each file that does keeps a picture (XCTAttachment(screenshot:)) | Whether the pictures were looked at is review; spacing (text against its container's edges) isn't measured by any check; Espresso, Detox, Playwright and GPUI's window tests aren't read (ROADMAP.md). |
| Every screen state is audited before it's built | partial | check-ui-tests (lint, claude-hook, pre-commit): every UITEST_STATES switch in the app's Swift is passed by an audited test, allowed with a reason, or listed in the UITEST_STATES_BASELINE ratchet | States chosen by a value or an environment variable need the app's own UITEST_STATES; Kotlin, GPUI's switches and the web aren't read. |
| Every shipped language is audited for cut-off text | partial | check-cutoff (the project's script, after each language's UI tests): each picture the run kept, read by macOS's text recognition, has no line ending in "…" or "..." that the app's own strings in that language don't end in, `--allow` lines with a reason for text iOS cuts itself; check-ui-tests (lint, claude-hook, pre-commit): when a String Catalog has languages beyond its source, an audited test reads its language from the environment (UITEST_LANGUAGE_ENV) and a script runs check-cutoff | That the script runs every shipped language is review; text clipped without an ellipsis (cut by a frame, a line hidden below its box) isn't seen; .strings files, Android and the web aren't read; check-cutoff needs macOS, so a Linux CI can't run it. |
| A live switch draws what a fresh start draws | partial | check-shots: two shots of each screen, fresh and live, compared pixel for pixel outside the status bar | Shooting the screens needs the project's own walk (adb, simctl); nothing runs it on its own. |
| A change of place moves, in the direction of travel | partial | check-motion place: in Swift (MOTION_FILES), a switch or if-let on a place state (page, screen, route, step, destination, a name ending in one, MOTION_PLACES) inside a view, whose change no withAnimation in any file, no .animation(_:value:) and no transition on the swapped views animates; practices-allow motion (lint, claude-hook, Stop, pre-commit) | Compose, React Native, the web and GPUI; that the direction matches the travel is review |
| A change you can see moves | partial | check-motion pop: in Rust with GPUI (a .rs file with a gpui:: path, MOTION_OTHER_FILES), a style switched by if or match or set in .when, and a child shown by .when, unless from a tween; in SwiftUI (MOTION_FILES), a view shown by if on a Bool @State or @Binding with no .transition and a look switched by flag ? a : b, unless the flag is animated where it's set or followed by .animation(_:value:); in React Native and React, an element shown by {flag && <…>} and a style switched on a useState flag, unless it animates its own entry or the file uses LayoutAnimation or AnimatePresence; a selection, a press, the theme and a bare call pass; practices-allow pop (lint, claude-hook, Stop, pre-commit); check-ui pop: on each board, with motion allowed, each control pressed (up to 16; no selection, field or link away) and every element compared before, two frames after and settled: one already final two frames in, with nothing animating it or around it, appeared, vanished or changed its look in one frame; data-allow="pop: reason" (claude-hook, Stop, pre-commit) | A Rust module that reaches GPUI only through a re-export isn't read; SwiftUI and React Native apps have no frame watcher yet (a GPUI app logs its own: rust/gpui.md); Compose and CSS files aren't read; whether the motion fits is review. |
| Motion starts fast and lands soft | partial | check-motion ease: in Swift (MOTION_FILES) and Kotlin, TypeScript, JavaScript and CSS (MOTION_OTHER_FILES), SwiftUI's .linear in withAnimation or .animation, UIKit's .curveLinear, Compose's LinearEasing, React Native's Easing.linear and LayoutAnimation's linear preset, element.animate with easing "linear", a CSS transition or animation timed linear; a repeated animation, or a spec in a name the file passes to a loop, is continuous and passes; practices-allow continuous or ease (lint, claude-hook, Stop, pre-commit) | A curve kept in a constant; phaseAnimator, keyframeAnimator and Core Animation curves; an ease-in on what enters; a CSS curve written inside an HTML page's style: review. |
| Nothing enters from scale 0 | partial | check-motion enter: in Swift (MOTION_FILES) and Kotlin, TypeScript, JavaScript and CSS (MOTION_OTHER_FILES), a start under 0.9: SwiftUI's .transition(.scale) or .scale(scale:) (an asymmetric one's insertion) and a .scaleEffect(x ? 1 : 0); Compose's scaleIn() with no initialScale or one under 0.9; Reanimated's entering={ZoomIn…}; a CSS scale() in a keyframe's from or 0% (of keyframes no animation repeats), in @starting-style, or a uniform scale(0) at rest under a transition; practices-allow enter (lint, claude-hook, Stop, pre-commit) | A scale kept in a constant or a state, a transition defined as an extension, a CSS entry inside an HTML page's style, and whether a fade goes with it: review. |
| Interface transitions stay under about 300 ms | partial | check-motion duration: in Swift (MOTION_FILES) and Kotlin, TypeScript, JavaScript and CSS (MOTION_OTHER_FILES), a written duration over 300 ms (a fixed limit, not a setting): SwiftUI's timed curves in withAnimation or .animation, UIKit's withDuration, Compose's tween and keyframes, React Native's Animated.timing, withTiming and LayoutAnimation.create, Reanimated's .duration(), element.animate, a CSS transition's or animation's duration; repeated motion passes; practices-allow duration or continuous (lint, claude-hook, Stop, pre-commit) | Springs, a duration kept in a constant, SwiftUI's unwritten 0.35 s, phaseAnimator and keyframeAnimator, a CSS duration inside an HTML page's style, and whether a marked long one earns its time: review. |
| A press answers in the same frame | partial | check-motion press: in Swift (MOTION_FILES), an .animation(_:value:) on a press state (configuration.isPressed, a name bound to it, isPressed, pressed) with a .delay or a timed curve over 150 ms (a fixed limit, not a setting; an unwritten duration is SwiftUI's 0.35 s); in Kotlin, an animate*AsState reading a collectIsPressedAsState() value through a tween over 150 ms or a delayMillis; practices-allow press (lint, claude-hook, Stop, pre-commit) | CSS :active and the transition on its element, React Native's Pressable, a press read through a gesture under another name, a withAnimation that sets the press: review. |
| A tap outside a field ends typing | partial | check-views tap: in Swift (MOTION_FILES), a TextField, SecureField or TextEditor in a project with no UITapGestureRecognizer beside endEditing or resignFirstResponder, in a file whose .onTapGesture doesn't clear its @FocusState; practices-allow tap (lint, claude-hook, Stop, pre-commit) | That the tap really reaches it: a UI test. UIKit's UITextField, Kotlin, Compose, React Native and the web: review. |
| A cold-start tap is queued, not lost | todo | - | A device e2e flow (kill the app, open a notification/link, assert the screen) run before releases; nothing in the kit. |
| The first screen never waits on the network | partial | check-ui-tests: some Swift UI test file matches UITEST_OFFLINE (default: a launch argument ending in Offline) (lint, claude-hook, Stop, pre-commit) | That the app honours it (every request of its own fails at once), that the test asserts the first screen's content, request timeouts, and Espresso, Detox and Maestro tests: review. |

### [ui/consent.md](ui/consent.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Two equal answers, no guilt | todo | - | On boards marking the consent pair (data-consent), assert both buttons have equal bounding boxes (within 1 px) and equal text contrast, neither has checked/aria-pressed/aria-selected/selected style on load, the 'no' label matches no guilt pattern list, and a sibling text names what is sent and where to change it (contrast-4.5 only gives the floor, not the equality). |
| Explain before the permission prompt, and ask once | partial | check-permission-words: the button before the prompt says Continue, never "Turn on" or "Allow", and the view that asks names its permission in every shipped language (lint, claude-hook, pre-commit); check-cold-read: a fresh reader found each captured screen clear | Whether it is asked at the right moment needs a person; "no prompt at launch" is mechanical and unchecked. |

### [ui/design-before-build.md](ui/design-before-build.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Proposals with options, then build "as chosen" | todo | - | check-commit-msg/pre-commit: a commit touching UI source must name a proposal path or canvas link ('as chosen'), and the proposal page must contain >=2 labelled options and one 'Recommended' marker, with the design doc's Rejected section touched in the same commit. |
| The owner answers one question at a time | review | - | The questions are asked in the agent's dialog, which no script sees; a proposal page's numbered questions could be counted by the proposal-structure check. |
| The design holds only agreed designs | todo | - | check-ui on boards outside proposals/: flag any element with data-variant or text matching 'Option [A-Z]'/'Variant'/'Recommended' unless the page is marked rejected. |
| A project with a UI has a DESIGN.md | partial | check-design (lint, claude-hook, Stop, every commit): a project with a UI (SwiftUI, UIKit, AppKit, Compose, components, HTML, CSS, boards) and no DESIGN.md, or a front matter without name:, colors:, typography:, spacing: and rounded:; no switch, no baseline; DESIGN_EXCLUDE | Whether the tokens are the ones the code uses: every colour constant a token, every token used. |
| Keep the design in sync with the code | todo | - | pre-commit: staged UI source with no staged design/board file fails unless the message carries a 'Design: unchanged, <reason>' trailer. |
| A touch-up gets its own before and after | partial | check-commit-msg (commit-msg hook): a commit that changes an existing board (UI_BOARDS) needs a Before-after: trailer naming a page in the repository or an https link, or 'none, <reason>' | A design kept outside the repository (a canvas) isn't seen; a `before-after` script could render the board's crop at HEAD and in the working tree and write the page; whether the page shows one change only is judgement. |
| Read the design's source, never a picture | todo | - | Diff check: every new colour, px/pt length, radius and string literal added to UI source must occur in the design's tokens or board source; unknown literals are listed for the agent. |
| When the agent can't edit the design: a prompt and a sync-back list | todo | - | Markdown lint: every open item in design-sync-back.md references an entry in design-prompts.md whose status is 'sent' or 'returned <date>'. |
| Match one to one, verified by screenshot | todo | - | Render the board and the demo-mode app (for web/RN-web in the same Chrome) at device DPR, crop each data-object, and diff row/column pixel profiles to report line weight, inset and height deltas over 0.5 px. |
| Pixel by pixel: the owner's eye is the bar | partial | check-ui contain, clip (claude-hook, Stop, pre-commit) | Lines, glyphs, the face that renders and the words: compare the built screen's DOM and captures with the board's (fonts via CDP CSS.getPlatformFontsForNode), and each line of text's ink width and left edge, not only the paragraph's box. |
| A screenshot gate launches the app once | todo | - | check-shots could take a dither tolerance (`--dither 2`) and serve as the switch guard; the switch, the ready mark and the settings check are the project's own code. |
| Every spacing and radius is a step of the one scale | partial | check-scale (lint, claude-hook after edits and at Stop, pre-commit): in Swift and CSS (SCALE_FILES), every padding, stack spacing, EdgeInsets, corner radius, project modifier's radius:, CSS padding/margin/gap/border-radius in px, and every name declared with a number for one, against DESIGN.md's front matter (SCALE_FILE); practices-allow scale with a reason; a ratchet per file and rule (SCALE_BASELINE), counted per rule on every run, --held lists it. check-ui scale (claude-hook, Stop, pre-commit): on the boards, at every width, every computed margin, padding, gap and corner radius against the same scale, inside data-frame when a board has one; zero, auto margins and pills pass; data-allow scale | Kotlin, Compose, GPUI and JS style objects aren't read; a native screen's run-time values are seen only through its board; whether a new step was asked of the owner is review. |
| DESIGN.md is in Google's format, and holds every colour the code draws | partial | check-design (lint, every claude-hook call and Stop, every commit), once DESIGN.md declares the design: DESIGN.md (DESIGN_FILE, SCALE_FILE) against Google's format (front matter, name:, the format's keys with typos named, colours that parse, rounded/spacing dimensions, {refs} that resolve, a primary colour, the sections in order and none twice, an unquoted # value), a Do and a Don't line naming each colour token, a Known gaps section; drift: every Swift colour constant (less PALETTE_EXCLUDE's files) (resolved as check-views contrast does) and CSS/SCSS colour variable is a token's colour in both themes, and every colour token is drawn by a constant, a literal, .white or .black, once every colour constant of the code is read (an asset's leaves it unchecked, and said); translucent and many-colour CSS values left out; block scalars, flow maps, references, a BOM read, an unfollowable front matter exits 2; practices-allow format/drift; a ratchet per file and rule (DESIGN_BASELINE); no off switch | Typography and motion values, components' properties, external @ references; asset-catalog and system colours and colours with .opacity (counted as unread); Kotlin and Compose colours; whether a Do or a Don't says something useful is review. |
| Review a proposal in its place, with fresh eyes | todo | - | Structure check on proposal pages: a section answering the six questions (six non-empty items), a before/after pair, a quoted spec line for each option that changes the spec, and a linked critique record; the critique's quality stays human. |
| A review's brief holds the owner's goals, not the author's choices | review | - | Whose decision a line in a brief is, only a reader of the conversation can tell. |
| Every mock is critiqued before it's shown, and again after it changes | partial | check-page reviewed: every [data-mock] carries data-reviewed="<reviewer> <date> <hash>" whose hash matches the mock as it is, its pictures' bytes included; a page with no [data-mock] gives its reason on <body> (claude-hook, Stop, pre-commit) | A record written without a review, and a mock drawn without data-mock, aren't seen; another site's picture is hashed by its address; pictures drawn by ::before, ::after, mask-image, content: url(), an outside <use> or a poster aren't read; the critique's quality stays human. |
| Proposal pages pass a checklist before review | partial | check-page sideways, one-letter-end, image-width, image-pixels, doctype, charset, lang (claude-hook, Stop, pre-commit) | A before/after pair taller than 812 px at 375 px, and a page over about 1 MB, are measurable and unchecked; questions beside their images, options drawn fairly and sentences true per screen stay with review. |
| Every fact a screen uses was entered earlier | partial | check-copy fact: every element marked data-fact="KEY" reads the same on every board, per language; a board changed alone is compared with all (claude-hook, Stop, pre-commit, lint) | Whether an earlier step supplies each fact: a click-through test of the prototype could list each data-fact's first screen in flow order and fail when a screen uses one before the step that collects it. |
| Every control records an event or only navigates | todo | - | A check reads every button on the boards (class b-main, b-sub, b-ghost, a sheet's rows) and matches its label to the spec's event table or a `data-nav` mark; a button left over is a finding. |
| Cross each new event with each state before asking | todo | - | In a project with a reference engine, a test enumerates every state and event pair and fails on one the engine doesn't define; whether a round's questions cover the table stays review. |

### [ui/drag-and-drop.md](ui/drag-and-drop.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| One calm panel says what will happen | partial | check-ui contrast, clip, contain (claude-hook, Stop, pre-commit) | One target per kind of drop; the panel covers the window's content. |

### [ui/feedback.md](ui/feedback.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Work shows it's happening | partial | check-ui working: with motion allowed, something inside each element marked aria-busy="true" is animating; check-ui motion: with reduced motion, nothing loops (claude-hook, Stop, pre-commit) | The app's own code is review: whether each wait over a second has its motion, starts and stops with the work, and is the product's own (one motion per screen; a generic spinner isn't detected). A busy state a board draws without aria-busy isn't seen. |
| A press answers at once | partial | check-ui busy: each element marked aria-busy="true" (or the control inside it) is disabled or aria-disabled="true", shows no pointer cursor, and its words end in … (three dots are a finding); check-ui working (claude-hook, Stop, pre-commit) | The app's own code is review: whether each press that starts slow work has its busy state, its shortcut and menu item off, a time limit from the slowest real case, and a journey test that holds the work open, presses again and sees the control return. |
| A placeholder ends | review | - | A UI test that holds the content back (a launch argument) and asserts the message and its retry button appear; a lint that every placeholder view has a deadline (ROADMAP.md). |
| A placeholder is drawn on the page's own edges | partial | check-shots --only-top PX: the loaded page's shot against its placeholder's, over the band above PX, status bar included; run where the project takes its screenshots | Taking the two shots is the project's own script; the side and bottom edges, and a page without such a script: review. |

### [ui/identity-pass.md](ui/identity-pass.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Identity first, before the first screen | todo | - | Doc/git script: the identity brief exists with the seven headings (Audience, Job, Inspiration, Market, Idea, Tone, Siblings) and an agreed date earlier than the first commit of any board. |
| Get the facts right | review | - | Whether a drawing keeps the real thing's identifying features at 16 px is a recognition judgement; at most a script can confirm the mark is shown at its smallest size on a board. |
| The name and the mark read clean (a hard stop) | todo | - | Script generates every cut of the name (prefixes, suffixes, capital/hyphen/line-break splits, truncations, one-letter swaps) and fails unless the brief lists each with a verdict, sources and date; the reading itself stays human. |
| A mark holds at its smallest size | partial | check-ui mark: at the smallest size a board shows each svg[data-mark], from its pixels: strokes 1 px or more, no leftover piece of a cut, the [data-mark-brand] element 10 px or taller, brand touching the letters or a quarter of a stroke clear; a mark never shown at 24 px or less (claude-hook, Stop, pre-commit) | A mark without data-mark isn't measured: nothing yet finds a wordmark that isn't declared. Whether the mark is good is review. |
| The type is chosen for the product, never a tool's default | review | - | Whether a face fits the product is taste; the proposal's blind page and costs are review. The checks below catch what a machine can. |
| Roles by meaning | partial | check-ui tabular: each time (21:05) and each [data-number] element, its figures measured in its own font and settings (ten 0s against ten 1s), after edits, on Stop and in pre-commit | Which face takes which role: a page could declare its roles (meta type-roles, data-role) and check-ui compare; not built. |
| A face change keeps the ink | todo | - | check-ui could compare small text's ink between a board and the board it was derived from (a proposal against the agreed board), within 5 %; nothing does yet. |
| Every face draws the product's own language | partial | check-ui fallback: Chrome's own report of the fonts it drew each element's text in (CSS.getPlatformFontsForNode); a system font under text that asks for a loaded face is a finding, after edits, on Stop and in pre-commit | The spacing around marks (ď, ť) is review. |
| Iteration 1: establish the identity | review | - | The physical idea, its objects' jobs, the trust test and the worst-moment test are judgements; only the presence of a rating and a per-screen verdict list is checkable. |
| Keeping an identity is a list | review | - | Which items stay, and who decided, is a conversation with the owner; a reviewer compares the list with the boards. |
| Iteration 2: a few parts, shown, iterated, agreed | todo | - | check-ui: one design left per choice (no variant labels on agreed boards), every icon from the family sprite, every third-party asset carries data-source and the board a credit line, embedded SVGs have no script/external href; critique report file exists. |
| Iteration 3: the whole app, re-audited and polished | todo | - | Checklist lint: every inventory line is graded matches/fixed/drifts/not seen, and every 'matches' links an existing capture or board file. |
| An inventory that misses nothing | todo | - | Script: sweep UI source files, routes and i18n string groups and fail on any not mapped to an inventory line; count uses of the shared dialog/sheet/menu/toast/banner by grep and compare with the counts recorded in the checklist; no 'matches' without a picture link. |
| Where the product's mark appears | todo | - | check-ui lists every element using the mark (data-mark or use href to its symbol) per board and fails on boards/states not in the design doc's list of moments; a looping animation on the mark needs data-allow. |
| Before you show anything | partial | check-ui, every check (claude-hook, Stop, pre-commit) | The steps that are process: two reviewers, the capture of every state. |

### [ui/keyboard-shortcuts.md](ui/keyboard-shortcuts.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Bind the system's main modifier, not Ctrl | todo | - | lint.d code scan: flag keymap literals bound to ctrl-/Ctrl+ (GPUI 'ctrl-', Electron 'Ctrl+', web ctrlKey without metaKey) unless allow-listed, and system shortcuts (cmd-h/m/q/w/`) rebound. |
| Show them the way the system writes them | todo | - | check-ui on boards with data-platform: macOS text has no Ctrl/Alt/Cmd/'+' between keys and modifier symbols in order ⌃⌥⇧⌘; Linux/Windows text has no ⌘⌥⌃⇧ and uses Ctrl+Alt+Shift+Key order; the label function's tests stay in the project. |

### [ui/pickers.md](ui/pickers.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| A time turns on a wheel; a menu holds a handful | partial | check-views menu: in Swift, a Menu whose content has a ForEach, or a Picker built from a ForEach not styled .wheel, .inline, .segmented, .palette or .navigationLink; check-ui menu: a select, listbox or menu with more than 12 choices; practices-allow / data-allow menu (lint, claude-hook, Stop, pre-commit) | A long menu of literal choices with no ForEach, a time picked some other way (steppers), Kotlin and Compose (DropdownMenu over a range): review. |
| Picked, not typed | todo | - | check-ui: flag text inputs/contenteditable and plain text nodes outside a button whose text or placeholder matches date/time/count patterns (\d{1,2}:\d{2}, d. m. yyyy, etc.), and lone toggles whose label is a value; derived-value arithmetic stays a prototype test. |
| Every calendar jumps to a month and year | todo | - | check-ui: each calendar grid (role=grid/data-calendar) has its month title inside a button with a chevron, and a scripted click path reaches a month 36 back in <=4 clicks; disabled months carry aria-disabled. |
| A calendar shows the neighbouring months' days, muted | todo | - | check-ui: every calendar row has 7 non-empty day cells, and in-month, neighbour and disabled cells form three distinct computed-style signatures (background, colour, opacity) with only disabled ones aria-disabled. |
| Suggestions are a starting point, never a fence | todo | - | check-ui: steppers/number inputs with a max and year/option lists without a paging or 'Other' control fail unless data-allow states the real limit; a prototype run at extreme values checks derived text for overflow. |

### [ui/visual-craft.md](ui/visual-craft.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Tone, not outlines | partial | check-ui ring (claude-hook, Stop, pre-commit) | A border census: visible borders and inset rings that aren't focus, a checkbox or marked data-allow; nested cards; floating surfaces without a two-layer shadow. |
| Every stroke end matches | todo | - | check-ui: within each icon family (data-family or sprite), every open SVG path/line has the same computed stroke-linecap and stroke-linejoin; connector elements must precede the marks they meet in paint order. |
| One object, one drawing | partial | check-ui object: every element with the same data-object, on one board or across boards, has the same line weight in screen px (stroke-width x CTM scale, or the box's border), proportions, and corner radius for its size; a few boards are compared with the rest as last measured, by content; data-allow="object: <reason>" | An object drawn from the same symbol (`<use href>`) without data-object isn't read as one object, and the app's own screens aren't compared with the boards. |
| A drawing over an object reaches its edges | todo | - | check-ui: each overlay drawing (data-overlay/svg decoration inside an object) has a bounding rect equal to its parent's border box within 0.5 px, and corner path endpoints land on the parent's corners. |
| A line weight per family | todo | - | check-ui: group strokes by family and fail if one family has more than one effective stroke width or differs from the weight declared in the design tokens. |
| A glyph keeps one ink | partial | check-ui ink: a glyph's stroke and fills (its plane) in one hue, symbols through <use> included (claude-hook, Stop, pre-commit) | A plane under a glyph drawn as a bitmap, and a glyph whose stroke colour comes from a filled shape (an outlined font icon). |
| A drawn icon set, grown from the idea | partial | check-ui icon: every button with words carries an icon that draws something; check-ui family: no icon font's glyph, no drawing that names a stock set, and on a board that declares its family (data-family) no glyph from elsewhere; exceptions marked (claude-hook, Stop, pre-commit) | A stock drawing pasted as bare paths; the same stroke width and caps across every icon symbol; list and settings rows. |
| Depth and texture from a concept | partial | check-ui shadow: no zero-offset halo, nothing falling up, offset at least a quarter of the blur (claude-hook, Stop, pre-commit) | One shadow recipe per elevation (data-elevation), light direction from the project's config, raised primaries and pressed selected states, grain where the identity declares texture. |
| The system's own sign for the system's own act | todo | - | check-ui: on boards with data-platform, elements with data-system-act (unlock, share) use that platform's glyph id, and the per-platform glyphs share viewBox and stroke width; the per-platform render test stays in the project. |
| Compact, not breathy | todo | - | check-ui: per screen, distance from header bottom to first content/control top above a threshold (one large scale step) fails, as does empty space between the last content and the board's bottom over a step, unless data-allow. |
| A row is as tall as what it holds | partial | check-bands: no empty band over 48 pt between two pieces of content on a screen's picture, exceptions listed with a reason; check-ui-tests: an audited app has a script that runs it (lint, claude-hook, pre-commit); check-views stretch: a Label made from a Screen Time token whose struct never fixes its height, practices-allow stretch (lint, claude-hook, Stop, pre-commit) | check-bands runs when the project's script runs the UI tests, not after an edit; which phone and text size the pictures come from, and whether a stand-in stretches like the real view, are review; boards aren't measured (Compact, not breathy). |
| Separate targets keep their distance | gate | check-ui gap: 8 px between targets, across and down; segmented controls (tablist, radiogroup, a group of aria-pressed toggles) need no mark, the other exceptions are marked data-allow; a page behind an open sheet (aria-hidden, inert) isn't measured (claude-hook, Stop, pre-commit) | - |
| A plain-style button takes taps on its whole frame | partial | check-views hit (lint, claude-hook, Stop, pre-commit): in Swift, a Button in .buttonStyle(.plain) or .borderless whose label's one view, or the button, has a .frame with a width, height, minimum or infinite maximum, and no .background or .contentShape after it in the label and no .contentShape on the button; practices-allow hit | A style set on a container around its buttons, a label of several views, Kotlin and Compose (a clickable smaller than its row); the hit area itself: the accessibility audit, in UI tests. |
| Spacing is measured from what you see | partial | check-ui halo: rings of 2 px or more and glows keep 16 px from the ink of text, not its line box; check-ui inset: a filled box over a surface's edge leaves the surface's padding to its text (claude-hook, Stop, pre-commit) | The painted extent of drawings (an SVG's disc behind a mascot) to the text above it. |
| Edges that almost line up, line up | partial | check-ui near: in one container on a board, at every width, the first line of each block and each picture, starts on neighbouring rows (within 64 px) 1 to 4 px apart; the start most rows share is the column; right-aligned blocks by their ends; data-allow="near: <reason>" | Tops in a row (a row of icons 2 px off one baseline) and the app's own screens aren't read. |
| Centred means on the axis | partial | check-ui centre: a centred block more than 3 px off its column's axis (claude-hook, Stop, pre-commit) | A lone centred block among left-aligned siblings. |
| Rank what the screen says | review | - | Which facts a string carries and which leads is semantic; only side checks like abbr/short forms having a full aria-label or title are measurable. |
| Quieter is never less readable at a glance | todo | - | check-ui: elements marked data-state="KEY=VALUE" whose values differ are drawn with at least two differences, one of them not colour (the glyph, the weight, the words). |
| A shortcut view says it is a shortcut | review | - | Knowing a list shows part of a range is semantic; once marked data-partial, a heading and a 'whole' link could be structure-checked. |
| A number says what it counts | todo | - | Heuristic in check-ui: a number-with-unit text node within 8 px after a link/button or a label it is not grouped with (no shared parent, no noun) is flagged for the agent; the true reading stays human. |
| A column of numbers is one column | todo | - | check-ui could measure, on boards, each column of numbers (a table column, or data-column): every number's last digit on one trailing edge within 1 px and one font size; whether every row's unit is named stays review. |
| One reading only | review | - | Ambiguity of a word or limit is decided only by a reader; regex for 'at most N' or 'N of M' without a subject would be noise. |
| A screen says what it is about | partial | check-copy pointer (en, cs, es): "one of them", "jeden z nich", "una de ellas" and close variants with no noun earlier in the same string; check-permission-words primer: a view that asks the OS for a permission names it in its copy, in every language the string catalogs ship; check-cold-read: every screen in COLD_READ_SHOTS (its text from screen-text, or its screenshot) has a fresh reader's record whose hash is the screen's and whose verdict is clear (lint, claude-hook, Stop, pre-commit); cold-read writes the records from one bare claude -p call per screen, the picture on doubt (tests/run with a fake CLI that refuses a call that could see the project) | A pointer whose noun is in another string (the title, a tile) is a finding to mark; a bare "it" or "them" isn't looked for; a primer whose noun comes from a variable or another file isn't seen; a text read sees no art unless it is in doubt; whether a record's reader saw only the screen, and whether the answer is right, is review; other languages need their own copy-rules and PERMISSION_NOUNS. |
| A counting mark keeps one scale | todo | - | check-ui: every element with data-count-unit has the same size and centre-to-centre pitch per unit across all boards. |
| Decoration never half-hides what you read or click | partial | check-ui contrast against the pixels behind text, drawings included; covered text skipped (claude-hook, Stop, pre-commit) | A row or control partly covered by a drawing in front of it (elementsFromPoint across its box). |
| Text meets its contrast, on boards and in the app's code | partial | check-ui contrast on boards, against the pixels behind each text (claude-hook, Stop, pre-commit); check-views contrast in Swift (lint, claude-hook, Stop, pre-commit): colour constants from Color(hex:), Color(light:dark:), Color(red:green:blue:), a UIColor closure per theme, .white and .black, paired as a text's .foregroundStyle and its chain's first .background (fills, gradient stops, both sides of a ternary) in a view or a ButtonStyle (its defaults and each construction), WCAG 2.x per theme; every run counts the pairs measured and left unread; practices-allow contrast | Asset-catalog and system colours, colours with .opacity composited over their ground, a ground drawn by a parent view or a ButtonStyle's text in its caller, Dynamic Type sizes other than the default, Kotlin and Compose. |
| The action colour marks actions and selection only | partial | check-views action (lint, claude-hook, Stop, pre-commit): Text or Label whose .foregroundStyle is the action colour (.tint, .accentColor, or a constant whose colour is DESIGN.md's primary token) outside Button, Link, NavigationLink, Menu, Toggle, Picker or a ButtonStyle, a condition's colour passing as selection; the action colour as a screen's ground (.ignoresSafeArea, container, presentation or toolbar background); two primary buttons (.borderedProminent, .glassProminent, a ButtonStyle whose default fill is the action colour) in one block, if/else branches and switch cases apart, ForEach rows uncounted; check-ui action (claude-hook, Stop, pre-commit): inside the product's screens on boards (data-frame, else outermost .phone or .device) at every render, text in the action colour outside a target, label or selected item, an element filled with it over an eighth of its screen, a second filled target in one screen; practices-allow / data-allow action | A card in the action colour sized by its content, two primaries in two views of one screen, a board that marks no screen, Kotlin and Compose. DESIGN_FILE isn't read by check-views and check-ui yet (they say so). |
| A palette of neutrals and the declared accents | partial | check-views palette (lint, claude-hook, Stop, pre-commit), with DESIGN.md colours: a colour literal written in a view (not a type's constant) with a hue no token holds, pictures (a type drawing with Canvas, Path or shapes more than it sets text, holding no control; a Shape; a Canvas), #if DEBUG code and PALETTE_EXCLUDE's files left out and counted; text set in a literal .white or .black, and a page of one, when DESIGN.md holds no such token; check-ui palette (claude-hook, Stop, pre-commit), inside the product's screens only (data-frame, else outermost .phone or .device; boards marking none counted): every text, fill and border colour with a hue no token holds (tints pass), pure black or white text, a pure page; images, SVG, role=img, .logo, .app-icon, an .icon with a brand's class and data-content are content; practices-allow / data-allow palette; left out, and said, without DESIGN.md colours | A screen a board doesn't mark; a picture that sets more text than it draws; text set in a constant (check-design holds constants to DESIGN.md), icons' colours, CSS gradients, whether a colour is content, Kotlin and Compose. DESIGN_FILE isn't read by check-views and check-ui yet (they say so). |
| Nothing anyone reads under 11 px | gate | check-ui text-size, SVG text at its drawn size; glyphs in shapes marked data-allow (claude-hook, Stop, pre-commit) | - |
| One anatomy per job | partial | check-ui same-look: like targets (same tag, classes and role; icon buttons apart) share height, type, radius and padding; unclassed ones are asked to name their component (claude-hook, Stop, pre-commit) | Non-target components (toasts, cards) by a declared component name; that the classes match the design doc's component list. |
| A choice changes everything it owns | partial | check-ui state: a focus, hover, active or pressed state never moves or resizes content; same-look (claude-hook, Stop, pre-commit) | Icon colour and dependent fields after a click: a test that clicks each option in a prototype. |
| Show it in real context | todo | - | check-ui: every phone/desktop board contains the shared frame component with a data-source naming its kit, has a distinct dark render, a pseudo-locale variant, and no lorem/placeholder copy. |
| The longest value the code accepts | todo | - | check-ui: an element marked data-max="512" is filled with that many characters before contain, clip and gap are measured, at the narrowest width. |
| Both safe areas belong to the frame | gate | check-ui safe: in a data-frame="phone", every target ends 34 + 8 px above the bottom (a tab bar 34) and starts below the status bar (54; data-safe-top/-bottom for others), what scrolls is skipped; a frame without its data-home-indicator, and a phone-width board (fixed at 480 px or less) without a frame, are findings (claude-hook, Stop, pre-commit) | - |
| Every scrolling screen ends the same distance above the tab bar | partial | check-views end (lint, claude-hook, Stop, pre-commit): in Swift, a ScrollView or List { } whose content ends with .padding(.bottom, N), Spacer()/Color.clear .frame(height: N), or given a bottom margin, as a number; practices-allow end | The distance itself: a screenshot gate that scrolls each tab to its end and measures the last content to the tab bar, the same on every tab; Kotlin, Compose and the web aren't read. |
| A sheet's page is inert, and the board says so | gate | check-ui sheet: an open dialog (role=dialog/alertdialog, dialog[open]) while a target drawn before it in its screen is live; aria-hidden and inert pages are skipped by every check (claude-hook, Stop, pre-commit) | - |
| Words in the product's voice | partial | check-ui outcome: no button labelled only OK, Yes, No or another word with no outcome; check-copy: each language's mechanical grammar (claude-hook, Stop, pre-commit, lint) | check-ui: dialog body <=2 line boxes; boards mentioning a person present each gender variant; tone and jokes stay human (review). |
| Answer the next question where it arises | review | - | What the user will ask next is semantic; only 'every failed/error state has a next-action button' is a structure check. |
| Motion with a reason | partial | check-ui motion: every board is rendered with reduced motion (every check measures that render), and an infinite animation still running there is a finding unless marked data-allow (claude-hook, Stop, pre-commit) | Finite animations and transitions that still play with reduced motion, SVG <animate> loops, and generic spinners (known spinner classes, a rotating circle); whether a motion tells the product's story is review. |
| A selection switches at once | partial | check-motion: in Swift (MOTION_FILES), a selection state (selected…, selection…, highlighted…, …Selection, …Selected, plus MOTION_SELECTION) set inside withAnimation or followed by .animation(_:value:); practices-allow motion with a reason of three words or more (lint, claude-hook, Stop, pre-commit) | Kotlin and Compose (animate*AsState on a selection), the web (a CSS transition on a selected class), a highlight under another name, and an animation set by a parent's transaction: review. |
| A resize never shows a squashed frame | partial | check-ui squash: an element holding words drawn scaled out of its shape, or playing a @keyframes rule (under any media) that scales it so; data-allow for a deliberate one (claude-hook, Stop, pre-commit) | A uniform scale (a popover's scale-in), transitions to a scaled state, and the native app's own window resize: review, by recording the resize frame by frame. |
| Nothing runs past its surface | gate | check-ui contain and clip, at every width and theme (claude-hook, Stop, pre-commit) | - |
| A word keeps room inside its shape | partial | check-ui room: each line of text keeps 6 px from the left and right edges of the fill or edge it's drawn on, except a single glyph, an inline element, covered text and a shape that scrolls; a page that fits the screen renders at UI_PHONE_WIDTHS too; data-allow room for a deliberate one (claude-hook, Stop, pre-commit) | Top and bottom edges: review. |
| A joined line breaks between its parts | partial | check-views: in Swift (MOTION_FILES), a Text whose own string joins parts with " · " or " \| " beside an ordinary space and has no .lineLimit(1) or horizontal .fixedSize (a sum of Texts read to its end); practices-allow join with a reason (lint, claude-hook, Stop, pre-commit). check-ui join: on a board, a separator on a different line from the nearest character before or after it; data-allow join (claude-hook, Stop, pre-commit) | A string built elsewhere and shown with Text(name), a separator only a translation adds, Kotlin and Compose: review. |
| Alike buttons stacked become one block | partial | check-views stack: in Swift, two Buttons with the same .buttonStyle, the second straight after the first (closing braces and #if blocks between), outside an HStack, Form, List or toolbar; check-ui stack: on a board, two buttons with a surface of the same look in one column, under 24 px apart with nothing drawn between, not in a run of three; practices-allow / data-allow stack (lint, claude-hook, Stop, pre-commit) | Buttons of two styles that still look alike, a pair split across views, a run of three alike, Kotlin and Compose: review. |
| A rounded shape inside another is concentric | partial | check-scale concentric (lint, claude-hook, Stop, pre-commit): in Swift, the paddings before a rounded background, overlay, clipShape, cornerRadius or radius: modifier, against the rounded shape before them (outer = inner + padding within 1 pt) or, with none in the chain, radius minus padding at most 1 or a radius step; different paddings on the two axes under a corner; practices-allow concentric. check-ui concentric: on the boards, at every width, each rounded box that paints its edge against the nearest painted shape under each corner (outer = inner + inset within 1 px) or its content's text and pictures (radius at most the inset + 1), and different paddings on the two axes where the content's corner is under the curve; data-allow="concentric: <reason>" | An inner shape in another view and values known only at run time: review, at the screenshot gate. CSS source isn't read (check-scale reads only SwiftUI chains). |
| One button shape, and one radius per role | partial | check-views shape (lint, claude-hook, Stop, pre-commit): each ButtonStyle's shape and each Button labelled with one Text or Label (clipShape, in:, background, buttonBorderShape) against DESIGN.md's rounded.button, or the project's most common shape (a style weighted by its uses); sheets' presentationCornerRadius against rounded.sheet or each other; check-ui shape (claude-hook, Stop, pre-commit): every painted button against rounded.button or the board's most common shape, and every element of a role DESIGN.md names (class or data-role; fields for control, dialogs for sheet) against its radius; practices-allow / data-allow shape | SwiftUI cards and fields (no role in the code), circles, buttons whose label holds several views, Kotlin and Compose. DESIGN_FILE isn't read by check-views and check-ui yet (they say so). |
| No background leaks at a ring's edge | partial | check-views ring (lint, claude-hook, Stop, pre-commit): in Swift, a .background filling a shape followed in its chain by an .overlay stroking the same shape in a ground colour (ground, background, page, canvas, backdrop in its name); practices-allow ring | A ground colour named otherwise, CSS borders or box-shadows over an image or gradient, Kotlin and Compose: review, at full-resolution zoom. |
| A block's pieces round only its outer corners | partial | check-ui corner: on a board, at every width, two painted boxes with the same span under 4 px apart, one square on the shared edge and the other rounded there by 3 px or more; data-allow corner (claude-hook, Stop, pre-commit) | Code isn't read (SwiftUI, GPUI, Compose): review and the screenshot comparison. |
| A box has no stripe down one side | partial | check-views stripe: in Swift, an .overlay or .background aligned to one edge that draws a shape 2 to 6 pt thick along it; check-ui stripe: on a board, a box with its own ground and a border of 2 px or more on one side only, or an inset shadow that draws one; practices-allow / data-allow stripe (lint, claude-hook, Stop, pre-commit) | A stripe drawn as a sibling view in an HStack or as a gradient, Kotlin and Compose: review. |
| A flow's steps keep their places | partial | check-ui flow: across the boards of one flow ("Step N of M" by stepWords, or data-flow), the step's line, the first heading and the labelled picture beside it start at the same place; a few boards are compared with the rest as last measured, by content; data-allow flow (claude-hook, Stop, pre-commit, lint) | A flow with no step line and no data-flow, other shared parts (a footer, a progress bar), the app itself: review and its UI test. |
| A way back is a button you can see | partial | check-views back: in Swift (MOTION_FILES), a gesture reading startLocation.x < that calls a function no Button in the project calls, in lint, claude-hook, Stop and pre-commit. check-ui step: a board that says "Step 2 of 5" (stepWords) has a button or link named as a way back (backWords); data-allow step (claude-hook, Stop, pre-commit) | A step that names no number, a sheet's drag down, VoiceOver's escape alone, Kotlin, Compose and the web aren't read; whether the button is easy to see is review. |
| A button label stays on one line | gate | check-ui wrap: the text of a button, tab, radio, switch or menu item never runs onto a second line, unless it sits in a flex column inside the target (claude-hook, Stop, pre-commit) | - |
| Buttons follow the column | partial | check-ui align: a row of buttons starts at its column's leading edge, fills it, or is centred in a centred column; a lone button may sit at the trailing edge; a lone button never stretches across a surface wider than 480 px (claude-hook, Stop, pre-commit) | Whether a lone trailing button moves on (its wording) is review; equal widths in a full-width row aren't checked. |
| A line that breaks stays one block | partial | check-views lone (lint, claude-hook, Stop, pre-commit): in Swift, a VStack holding an HStack of two or more chips beside a single chip, the single chip at its natural width (.fixedSize(), or no .frame(maxWidth: .infinity) before its .background) or the row's chips at theirs while it spans the line; a chip is a view with a .background, inline or in a property or function of the same file; check-ui lone (claude-hook, Stop, pre-commit): on a board, at every width, a group of painted items of about one height on two or more lines (a wrapping flex row, or a stack of rows and single items) where one line spans under two thirds of the content width and another nine tenths or more; practices-allow / data-allow lone | Whether a row's items drawn in another file stretch (they are taken for chips, their width unjudged), a lone Button in a bordered style, a stack built with if or ForEach, a CSS grid's rows, Kotlin and Compose. |
| Every button names its outcome | partial | check-ui outcome: no button whose accessible name is only a word that names no outcome, from the vagueButtons of the language it is in (copy-rules/<lang>.mjs: Cancel, OK, Yes, No, Zrušit, Ano, Cancelar…) (claude-hook, Stop, pre-commit) | Whether a specific label says the outcome ("Keep the app" beside "Remove") is review. |

### [ui/window-buttons.md](ui/window-buttons.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| macOS draws its own buttons; the header makes room | todo | - | check-ui on macOS boards: no app close/min/max in the header, first header item starts at or after the reserved 96 px, title's vertical middle within 1 px of the buttons' middle, gap after the green button equals the gap before the red. |

## Rust (rust/)

### [rust/conventions.md](rust/conventions.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| One workspace, set once | todo | - | Nothing checks Cargo.toml: a lint step (cargo metadata/toml parse) should fail unless resolver=3, edition 2024, publish=false via [workspace.package] inherited by every member, and every member dependency is `.workspace = true` or a path (no version strings); run in lint (claude-hook, pre-commit, CI); the per-dependency why-comment stays review. |
| Unsafe code in one crate | partial | check-unsafe in lint (claude-hook, pre-commit, CI rust-lint) | Not checked: `#![forbid(unsafe_code)]` in every crate root outside UNSAFE_ALLOWED (grep lib.rs/main.rs) and `// SAFETY:` comments (clippy::undocumented_unsafe_blocks, not in clippy::all, add to Cargo-lints.toml). |
| Logs to stderr | todo | - | A grep in lint could require every `tracing_subscriber::fmt()` init to set `.with_writer(std::io::stderr)` and an `is_terminal` ANSI switch, plus clippy::print_stdout in non-CLI crates; the kit checks none of it. |
| Config refuses what it doesn't know | todo | - | A lint step could fail on any `#[derive(..Deserialize..)]` struct in config modules without `#[serde(deny_unknown_fields)]` (allowlist for wire types); the prose test is project-written. |
| Windows: the C runtime linked in | todo | - | Lint could grep .cargo/config.toml for `+crt-static` on both *-pc-windows-msvc targets, and a kit Windows CI job could fail when a built .exe contains `VCRUNTIME140`; the kit has neither. |
| Measure before claiming numbers | todo | - | check-commit-msg could refuse a message matching faster/speed up/quicker/perf with no number and unit (ms, %, fps, s) in it; soundness of the measurement stays review. |

### [rust/coverage.md](rust/coverage.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| A floor per crate, per OS | partial | check-coverage (pre-commit when .rs staged; CI rust-coverage) | A workspace member with no line in .practices/coverage-floors is never measured; compare `cargo metadata` workspace members with the floors file and fail on a missing crate. |
| Never lowered | partial | check-coverage with PRACTICES_BASE_REF (CI rust-coverage only) | The awk only compares crates still in the new file, so deleting a crate's line (or a new branch's first push, which has no base) escapes; also report crates present in the base but gone from the head. |
| Under the floor, say where | gate | check-coverage prints missing lines (pre-commit, CI rust-coverage) | - |
| Test-harness code stays out of the share | review | - | Whether a path is really harness code and not app code is a judgement on each COVERAGE_EXCLUDE change. |
| One instrumented build runs everything | gate | check-coverage (llvm-cov show-env, extra scripts in the same build); rust-ci.yml single check job | - |

### [rust/gpui.md](rust/gpui.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Dev profile: optimise a little | todo | - | In GPUI projects lint could check Cargo.toml has [profile.dev] opt-level=1 and [profile.dev.package."*"] opt-level=2 (toml parse); the frame-budget part needs a measurement. |
| Headless window tests | todo | - | A lint step could fail when gpui's `test-support` feature appears outside [dev-dependencies] (cargo metadata) and when a module defining a window view (impl Render + open fn) has no sibling tests.rs; nothing in the kit checks it. |
| The journey kit | todo | - | rust-ci.yml runs on one runner (runs-on input), so "journey on every system" needs an OS matrix input running the journey test on Linux, macOS and Windows. |
| Demo, show and appearance switches | todo | - | A kit lint.d/CI step could run the app with each `<APP>_SHOW/_DEMO/_APPEARANCE/_MOTION=nonsense` and require a non-zero exit listing the valid values; not shipped. |
| Frame timing | todo | - | Only presence is machine-checkable (grep for an `<APP>_BENCH` switch in GPUI projects) and the "faster commit quotes medians" heuristic belongs in check-commit-msg; low value. |
| A pop watcher in debug builds | review | - | It lives in the app's own code (probes and a watcher); a check could ask a GPUI app for a probe in a module that fades, but whether every part that comes and goes carries one is review. Its comparison is unit-tested in the app. |
| A still check beside the pop watcher | review | - | It runs with the app's own window tests, on its probes and motion contract; whether each new change's scenario runs under it is review. |
| Room is measured in the window | review | - | It runs with the app's own window tests, on its probes; whether a new bar or control carries a probe is review. |
| Window buttons on macOS | todo | - | A grep in lint could fail on any `TitlebarOptions` with `appears_transparent: true` that lacks `traffic_light_position: chrome::traffic_lights()`; the per-window title test is project-written. |
| Keyboard shortcuts per system | todo | - | A grep in lint could refuse `KeyBinding::new("ctrl-` (use `secondary-`) and modifier names (Ctrl, Cmd, Alt, Option, the symbols) in locale/.ftl files; both checks in the doc are project-written tests. |
| Rounded corners don't clip | partial | check-gpui-clip in lint, in a GPUI app (claude-hook, pre-commit, CI rust-lint): an element that rounds and clips in one builder chain, a one-parameter closure on the element included; `// practices-allow clip:` with a reason of three words or more | An element built over several statements through a variable, or rounded in a helper and clipped by its caller; whether each corner child carries the parent's radius minus its border is review (the app at 2×). |
| CI packages for GPUI on Linux | gate | actions/rust-setup with gpui: true (rust-ci.yml, CI); a missing package fails the build | - |
| Dependabot leaves GPUI alone | todo | - | The template's ignore list is commented out and lacks gpui-fast*; lint could fail in GPUI projects when .github/dependabot.yml's cargo entry doesn't ignore gpui-kit*, gpui-pre* and gpui-fast*. |
| Keeping a patched GPUI current | todo | - | The Cargo.lock check is Crake's own; the kit could fail lint whenever Cargo.lock has a `[[patch.unused]]` section (an unapplied [patch]), and ship the weekly update workflow. |

### [rust/lints.md](rust/lints.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Lints denied in the workspace | partial | cargo clippy --workspace --all-targets in lint (claude-hook, pre-commit, CI); check-warnings fails a workspace that doesn't deny warnings, or a member without `[lints] workspace = true` | Only `warnings` is read, not clippy::all's level; `#[allow` is not refused (add clippy::allow_attributes and allow_attributes_without_reason = deny to Cargo-lints.toml). |
| Pin the toolchain | partial | rust-toolchain.toml honoured by rustup and actions/rust-setup; rust-toolchain-bump.yml (if called) | Nothing fails when rust-toolchain.toml is missing or its channel isn't an exact x.y.z (lint check), or when the project doesn't call rust-toolchain-bump.yml. |
| Lint for every target OS | todo | - | lint and rust-ci run clippy for the host only; rust-ci needs a clippy-targets input running `cargo clippy --workspace --all-targets --target x86_64-pc-windows-gnu` (rust-setup already takes targets) and a macOS job. |
| cargo deny: advisories, licences, sources | partial | cargo deny check in lint (claude-hook, pre-commit, CI rust-lint); rust-advisories.yml | Nothing checks the project's workflows call rust-advisories.yml daily (grep .github/workflows); the changelog/hotfix part for a security fix is review. |
| cargo machete: no unused dependencies | gate | cargo machete in lint (claude-hook, pre-commit, CI rust-lint) | - |
| Unsafe in one place | gate | check-unsafe in lint (claude-hook, pre-commit, CI rust-lint) | - |
| Project-specific steps | partial | lint runs .practices/lint.d/* (claude-hook, pre-commit, CI) | lint silently skips a lint.d file that isn't executable; it should fail on any non-executable regular file there. |
| Where the gate runs | partial | install-hooks --check in lint (local); claude-hook; pre-commit; commit-msg; rust-ci | Git hooks are verified, but nothing checks .claude/settings.json registers claude-hook (copied only with --templates) or that the project's CI calls rust-ci.yml; pre-commit is skippable with --no-verify, so CI wiring is the real backstop. |

## TypeScript (typescript/)

### [typescript/conventions.md](typescript/conventions.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Braces around every body | todo | - | The kit ships no ESLint config; ship a shared flat config with `curly: ['error', 'all']` that the project's `lint` script (NPM_CHECKS) runs. |
| Strict types, and every escape counted | partial | tsc --noEmit in lint (claude-hook, pre-commit) | Nothing checks `tsc --showConfig` has strict, noUncheckedIndexedAccess and forceConsistentCasingInFileNames true, or that each any/@ts-expect-error has a reason (@typescript-eslint/no-explicit-any, ban-ts-comment allow-with-description). |
| No direct console calls in the app | todo | - | ESLint `no-console: error` for src/ with the logger file excepted (or a grep `console\.` in src outside the logger in lint); not shipped. |
| Heavy modules load lazily, with `require` | todo | - | Lint could grep `import(` in src (or ESLint no-restricted-syntax on ImportExpression) and fail; which modules count as heavy stays review. |
| Patched dependencies: why, when to remove, pinned exactly | todo | - | A lint step (jq on package.json) could fail when a patches/<pkg>+<ver>.patch package isn't pinned exactly to <ver>, postinstall lacks `patch-package --error-on-fail`, or docs/engineering has no row for <pkg>. |

### [typescript/lints.md](typescript/lints.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The gate: tsc and ESLint, errors only | partial | tsc --noEmit and NPM_CHECKS in lint (claude-hook, pre-commit, practices-ci.yml); check-warnings fails an ESLint script without --max-warnings 0, and an ESLint config no NPM_CHECKS script runs | A script that reaches ESLint through more than one `npm run` is read one level deep. |
| How `.practices/bin/lint` runs it | gate | lint (tsc, NPM_CHECKS) via claude-hook, pre-commit and practices-ci.yml; pre-commit runs NPM_TEST | tsc is skipped silently without tsconfig.json. |
| The gate visits every file | todo | - | Compare ESLint's linted files (`eslint --format json .` filePaths) with lib.sh js_files and fail on any tracked .ts/.tsx/.js/.mjs/.cjs not linted; run in lint. |
| No two names that differ only by case | todo | - | Add `git ls-files \| tr A-Z a-z \| sort \| uniq -d` (non-empty fails) to lint for every project, plus forceConsistentCasingInFileNames via tsc --showConfig. |

### [typescript/testing.md](typescript/testing.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Native modules faked as in-memory stores | review | - | Whether a mock behaves like a tiny real module is a fidelity judgement. |
| Fakes refuse what they weren't told | review | - | How each fake handles unconfigured calls is design inside project test code, not a pattern a script can recognise. |
| Jest sees only the project's tests | todo | - | Lint could fail when `npx jest --listTests` lists any path under .claude/ or build/native folders, or when `jest --showConfig` moduleFileExtensions doesn't end in json. |
| Dev scripts are tested too | todo | - | Lint could fail when a file under scripts/ has no matching *.test.* file (by basename). |
| Coverage: measure, then set floors | partial | check-coverage runs the test script measured (Jest or Vitest) against .practices/coverage-floors, in pre-commit in place of the plain test run, and in practices-ci.yml against the base branch (never lowered) | practices-ci.yml runs on Linux, so a folder with only a macOS floor isn't measured in CI. |

## Mobile apps (mobile/)

### [mobile/app-review.md](mobile/app-review.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Every rejection becomes a practice and a check before the resubmission | review | - | Whether a rejection's fix came with its rule and its check needs a person reading the resubmission's commits. |
| Every binary carries the entitlements its frameworks need | partial | check-xcode (lint, claude-hook after edits and on Stop, pre-commit): each shipped target's imports and linked frameworks against its entitlements file; check-ios-artefact (claude-hook after the agent's `xcodebuild archive` or `-exportArchive`, and before the agent's upload: `-exportArchive` to `upload`, `altool --upload-app`/`--upload-package`, `iTMSTransporter -m upload`): each bundle's `otool -L`, through embedded frameworks, against its signature | An upload by hand, by CI or by fastlane isn't checked (phase 2's release script); the table knows five frameworks for certain, the rest need ENTITLED_FRAMEWORKS. |
| The app is built for the devices it declares | gate | check-xcode: TARGETED_DEVICE_FAMILY of each shipped target, per configuration, against DEVICE_FAMILY or the project level (lint, claude-hook, pre-commit); check-ios-artefact: UIDeviceFamily of each bundle | - |
| A button that leads to a permission prompt says Continue | partial | check-permission-words (lint, claude-hook after edits and on Stop, pre-commit): a grant verb and a permission as a whole string, anywhere; a bare grant verb in a file that asks the OS for a permission | A bare "Allow" in a view whose permission request is in another file isn't found; languages past en, cs, es and vi need PERMISSION_VERBS and PERMISSION_NOUNS; whether other words lead to a prompt, and the Settings link after a refusal, are review. |
| An audit exception names its element | partial | check-ui-tests (lint, claude-hook, pre-commit): an audit closure line that returns true on the audit type alone; a line that excuses a run in another language names no type and passes, as the rule allows | An exception that names an element too broadly (a label that matches every row), and a language line that excuses the source language too, are review. |

### [mobile/ci.md](mobile/ci.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Public: every platform on every push. Private: before every release | todo | - | No kit mobile CI workflow: a reusable one should build iOS/Android on push (public) and a release check should require a green iOS and Android build on the tagged commit. |
| A compile check: device SDK, Debug, unsigned | todo | - | A reusable mobile workflow with xcodebuild -destination generic/platform=iOS Debug CODE_SIGNING_ALLOWED=NO, plus a workflow lint that the iOS job's env holds no secrets. |
| Pin the runner image and Xcode, with the reason | todo | - | A workflow lint should refuse macos-latest for mobile jobs and require DEVELOPER_DIR defined exactly once with a comment (one grep). |
| The local gate builds every platform before a tag | todo | - | The kit ships no release script: it should run xcodebuild and ./gradlew assembleRelease plus the artefact check before tagging and stop on failure. |

### [mobile/devices.md](mobile/devices.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Never test on a device that holds real data | todo | - | A PreToolUse Bash hook should refuse adb/emulator/simctl wipe, reset or test commands that name a device outside a DEMO_DEVICES list in .practices/config. |
| What the system draws is tried where the system draws it | partial | check-ui island: a board's data-island=expanded is 160 pt at most, nothing under the camera, every line of words, picture and control inside the clip shape (12 pt in, corners of the island's radius less 12). check-ui-tests: an app with a DynamicIslandExpandedRegion has a UI test that holds it open and measures it against the clip shape (springboard, press(forDuration:, insetBy(dx: and a radius in one file), a run on an iPhone with an island, and a marked board. check-surface: SURFACE_TESTS passed on these SURFACE_FILES (Stop, pre-commit); check-ui and check-ui-tests also in claude-hook | Whether the test's numbers hold on another iPhone or iOS (measured on one), a state added without its test, words cut short inside the surface, a home screen widget, Android's notification: review. |
| A UI test run starts from a removed app | todo | - | check-ui-tests could ask the script that runs `xcodebuild test` on a simulator to boot it and run `simctl uninstall` before (ROADMAP.md); until then, review. |
| Config that native tools rewrite is held by tests | todo | - | The kit could ship a lint.d check for known keys (ITSAppUsesNonExemptEncryption in Info.plist, allowBackup with dataExtractionRules); otherwise project tests. |

### [mobile/lifecycle.md](mobile/lifecycle.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| Modals close when the app goes to the background | todo | - | An eslint rule or lint.d grep requiring every Modal/Sheet/Dialog to use useCloseOnBackground; the app-switcher look stays a walk. |
| The privacy cover lives where the OS calls it | todo | - | A lint.d check that the SceneDelegate implements sceneWillResignActive and sceneDidBecomeActive when Info.plist declares a scene manifest; the walk after Xcode upgrades stays human. |
| An action with no idempotency key runs once | review | - | Which actions the server can't de-duplicate is domain knowledge; the double-call test is project-written. |
| Every string names its face, checked on Android | todo | - | An eslint no-restricted-imports rule could refuse the UI kit's Button/Input/Text outside the theme module; the Android letter-shape comparison stays review. |

### [mobile/releases.md](mobile/releases.md)

| Rule | Status | Enforced by | Still to check |
| --- | --- | --- | --- |
| The version comes from the tag; native files are never edited | todo | - | No kit check: CI should refuse version edits in ios/*.xcodeproj and android/app/build.gradle (placeholders 0.0.0/1) and the release workflow should refuse a tag that disagrees with package.json. |
| Another build of the same version: `+N` | todo | - | The release script should check every tag it made is in `git ls-remote --tags origin` before computing +N. |
| The store's version record says the tag's version | todo | - | The kit has no release script (phase 2): it should read App Store Connect's version in preparation and Play's release name, rename them to the tag's X.Y.Z before the upload, and say so in the rehearsal. |
| Release uploads are never cancelled | todo | - | A workflow lint should refuse cancel-in-progress: true in the release workflow (one grep). |
| A store whose secrets are missing is skipped, by name | todo | - | A workflow lint should require `if: steps.ready.outputs.ready == 'true'` on every upload step of each store job. |
| Signing in a throwaway keychain | todo | - | A workflow lint should require an if: always() cleanup step deleting the keychain/keystore whenever security create-keychain or a keystore decode appears. |
| Every release goes to TestFlight testers; promotion is by hand | todo | - | A workflow lint should refuse any step that submits for App Review or promotes on Play; the owner's phone use stays human. |
| Google Play: the first release is manual | review | - | The Play listing's state is a fact a person records from the Play Console. |
