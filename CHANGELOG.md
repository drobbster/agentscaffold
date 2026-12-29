# Changelog

All notable changes to AgentScaffold are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/). From
1.0.0, documented CLI commands, MCP tools, and configuration are covered by the
[stability commitment](docs/stability.md). Experimental features and internal
Python APIs are not covered.

## [Unreleased]

## [1.0.1] - 2026-12-29

**Upgrade action.** Restart the MCP server after upgrading. Run
`scaffold agents hooks` in each project so generated SessionStart hooks use
`./.cursor/hooks/scaffold-session.sh`. No graph rebuild is required.

### Fixed
- Generated SessionStart hooks now run `./.cursor/hooks/scaffold-session.sh`
  instead of `scaffold orient`. Cursor loads Claude project SessionStart
  hooks and requires JSON stdout. The adapter returns Claude
  `additionalContext` and Cursor `additional_context`. `scaffold orient` is
  also available as an alias for `scaffold graph orient`.

## [1.0.0] - 2026-12-28

**Upgrade action.** Restart the MCP server after upgrading. Run
`scaffold agents hooks` in each project (or `scaffold upgrade`) so generated
edit hooks use the mixed-editor adapters. No graph rebuild is required.

This release does not change documented CLI, MCP, or configuration APIs.

### Added
- Production/Stable release. PyPI development status is Production/Stable.
- [Stability commitment](docs/stability.md): documented `scaffold` CLI
  commands, documented MCP tools, and documented `scaffold.yaml`
  configuration stay compatible across 1.x. Experimental features and
  internal Python APIs are excluded.

### Fixed
- Mixed-editor edit hooks stay JSON-safe. Cursor `PostToolUse` skills
  generation drains stdin, writes `{}` on stdout, and maps advisory exit 2
  to 1. Duplicate index work is skipped when Cursor and Claude Code share
  a routed index hook.

## [0.15.0] - 2026-11-11

**Upgrade action.** Restart the MCP server after upgrading. Claude Code users run `scaffold mcp install --client claude` (or `scaffold mcp install` with no flag when `~/.claude` exists). That registers the user-scope server. It does not edit `~/.claude.json`. No graph rebuild is required.

### Added
- `scaffold mcp install --client` registers Cursor and, when `~/.claude` exists, Claude Code. Claude is registered with `claude mcp add --scope user`. Doctor reports each client. The user-scope install writes allow rules for the read-only AgentScaffold tools.

## [0.14.0] - 2026-11-06

**Upgrade action.** Restart the MCP server, then run
`scaffold agents generate-all` so agent files list the new `scaffold_inventory`
tool. The graph schema is unchanged (13); no rebuild is needed. To turn the
inventory on in an existing project, run `scaffold inventory enable`.

The system inventory contract moves to v2 (ADR-030). Version 1 inventory files
are read unchanged; the first `refresh` writes a derived file next to yours.
Before downgrading, run `scaffold inventory refresh --pin-derived`.

### Added
- **`scaffold inventory enable`.** One command turns the inventory on in an
  existing project and writes only what is missing: the `scaffold.yaml` block
  (warn mode, `review_overdue: error`, the roadmap path, detected collectors),
  the inventory and its derived file, the architecture review prompt, the
  Component Lifecycle manual section, and the review workflow. `--dry-run`
  reports each step.
- **Derived owners, layers and stages.** `init`, `refresh` and `enable` write
  `docs/ai/system_inventory.derived.yaml`: each component's owner plan (from a
  source annotation, the plan whose File Impact Map creates its entrypoint, the
  latest Complete plan that lists it, or a plan-citing commit), layer, roadmap
  stage, `touched_by`, and the current roadmap stage from a Stage / Gate met
  table. A value in the inventory file pins a field. New entries get `since`
  from git.
- **Source annotations.** Compose labels (`agentscaffold.owner_plan`,
  `agentscaffold.layer`, `agentscaffold.roadmap_stage`), Prefect tags
  (`plan:<n>`, `layer:<id>`, `stage:<id>`) and a workflow comment line
  (`# agentscaffold: owner_plan=<n> layer=<id>`) map a component where it is
  defined.
- **`scaffold inventory review`** (`--format markdown|json`, `--record`,
  `--exit-code`): lifecycle debt, health ("not evaluated" without a snapshot),
  unresolved owners and layers with the cheapest fix, duplicate and
  unreferenced-entrypoint candidates, and derivation coverage. `scaffold ci`
  writes a monthly `inventory-review.yml` workflow that keeps one issue open
  while there is debt.
- **INV-011** (unresolved owner plan or layer; a warning, an error after
  `inventory.mapping_strict_after`) and `inventory.review_overdue` (INV-009
  severity).
- **`scaffold_inventory` MCP tool** (read-only; `mode: check | review |
  component`). Orientation recommends the architecture review when it is
  overdue or unrecorded. `scaffold doctor` gains an `inventory` check.
- `scaffold agents generate-all` installs shipped governance prompts a project
  lacks; `scaffold agents diff-manual --apply` inserts missing sections into an
  unstamped manual without changing existing ones.

### Changed
- Collector default sources search the whole project (`**/prefect.yaml`,
  `**/compose.yaml` and the docker-compose variants), skipping what the indexer
  ignores. A collector that matches nothing is reported as a notice.
- A compose service with an `image` and no `build:` records the image and
  satisfies INV-003 with it; its entrypoint is `command`, else `entrypoint`,
  else the Dockerfile. A `command` that only passes flags to the image
  (`-config.file=...`) is not treated as a file.
- Notices in `inventory check --format json` and in the review packet are
  objects with `kind` and `message`.
- The strategy roadmap template has a Stage / Gate met table.
- PyPI development status is Beta. The package is in regular use and released
  on purpose; before 1.0 a minor version may still change behavior.

### Fixed
- The generated CI workflow no longer repeats the inventory steps.

## [0.13.0] - 2026-11-05

**Upgrade action required.** Run `scaffold agents hooks` in each project so
existing hook scripts are regenerated as one-line shims, before any
`scaffold agents install --scope user`. The next `scaffold index` rebuilds the
graph (schema 13), exporting and re-importing preserved findings, sessions,
backlog items and review stamps; restart the MCP server afterwards. The `mcp`
extra now requires `mcp>=1.3.0`. The system inventory stays off until
`scaffold.yaml` enables it, so existing projects see no new lint findings.

### Added
- **System inventory and component lifecycle.** `docs/ai/system_inventory.yaml`
  lists every runtime component (scheduled and manual jobs, services, apps,
  config families, models, workflows, scripts) with an owner plan and a
  lifecycle (experimental, active, shadow, paused, deprecated). New commands:
  `scaffold inventory init` and `refresh` generate it from collectors
  (`prefect`, `compose`, `github_workflows`, `pyproject_scripts`) without
  overwriting fields a human set, and `scaffold inventory check` runs checks
  INV-001 to INV-010 (`--format json`, `--changed-files` for paused or
  deprecated components a change touches). `enforcement: warn` exits 0;
  `warn_until` switches to `fail` after an adoption window. Off unless
  `scaffold.yaml` has an `inventory:` block that enables it; `scaffold init`
  writes one (warn mode), the inventory, and
  `docs/ai/prompts/architecture_review.md`. The `data_engineering`, `mlops`
  and `trading` domain packs enable the `prefect` collector, including in
  existing projects whose `inventory:` block lists no `collectors`.
- **Components in the graph, reviews and orientation** (inventory enabled).
  `Component` nodes with `OWNED_BY`, `ENTRYPOINT` and `READS` edges;
  `scaffold_impact` lists the components that read or run a file in
  `governance_impact.components`, and `scaffold_context` lists them for the
  symbol's file. The pre-implementation review raises one `COMPONENT`
  challenge per paused or deprecated component the plan's File Impact Map
  touches; these are not capped, always shown and always recorded, and a
  row in the plan's Component Lifecycle Changes table answers each. The
  post-implementation review gains an `inventory_lifecycle` row (warn by
  default). `scaffold_orient` adds `session_brief.lifecycle_debt`: expired
  reviews, overdue deprecations, failing jobs and zombie candidates (from an
  optional health snapshot), stale drafts and an overdue architecture review,
  ten items per category. `scaffold validate` runs the inventory check.
- **`scaffold plan normalize-status`** proposes a Status line for plans that
  lack one from their checked steps, lists the ambiguous ones for a human,
  and writes only with `--apply`.
- **Monorepo projects can own files outside their folder.** The new
  `graph.extra_paths` setting lists globs, relative to the git root, such as
  `airflow/dags/team_x/**/*.py`. Matching files are indexed with the project
  as `@repo/<path>` and take part in imports, callers, impact, search, grep,
  plan change lists, precedent and File Impact checks. Edit hooks route edits
  to those files to the owning project. Files inside another registered
  project, or claimed by two projects, are left out with a warning. Projects
  that do not set `extra_paths` index exactly as before.
- **Monorepo-absolute Python imports resolve.** A project at
  `<repo>/company/team_x/` that imports its own code as
  `company.team_x.foo` now gets IMPORTS edges for those imports. The prefix is
  inferred from the project's path below its git root
  (`graph.infer_module_prefix`, default on), and `graph.module_prefixes` maps
  further prefixes to directories. Each IMPORTS edge records the lookup that
  resolved it in a new `strategy` column, and `scaffold_validate`
  (`check=coverage`) reports the counts as `import_strategies`. Existing graphs
  gain the column when next opened for writing; their edges show as
  `unrecorded` until the next full index.
- **The MCP server delivers the working procedure itself.** The initialize
  result now carries short instructions (start a session, orient, route by
  intent, close the session; at most 1,500 characters), so agents follow the
  procedure in repositories whose rule files AgentScaffold does not own.
  Tool `meta` gains `session_open`, and `scaffold_orient` plus the governance
  write tools add `procedure_hint` while no session is open for the resolved
  project. Session tools, `scaffold_projects` and error responses carry
  neither key. The `scaffold_session_start` and `scaffold_orient` descriptions
  now state the call order. Set `AGENTSCAFFOLD_MCP_INSTRUCTIONS=off` to turn
  all of this off.
- **`scaffold_session_start` accepts `force_new`**, which closes the current
  project's open session and starts a new one.
- **`scaffold_orient` flags stale state.** `workflow_state` gains
  `last_updated`, `stale` (more than 14 days since the file's Last Updated
  line) and `contradictions` (plans listed In Progress whose plan file says
  Complete or Superseded). Orient adds `session_warning` when the open session
  is older than `sessions.warn_after_hours`. The idle-next row of
  `plan_progress` now carries the plan's title and status.
- **New `sessions` config section** with `idle_hours` (default 12) and
  `warn_after_hours` (default 24). See `docs/configuration.md`.
- **The MCP server delivers the project's governance manual.** `scaffold_orient`
  adds a `governance` block with the manual's table of contents and its Hard
  Prohibitions and Approval Gates sections. The review, implementation,
  completion and backlog tools add `governance_sections` with the sections
  that govern that step. Each block has a character budget and lists sections
  it could not fit (`truncated`) or find (`missing`). The new read-only
  `scaffold_governance` tool returns the table of contents or any one section.
  The manual path and the step-to-section mapping are configurable under
  `agents.manual_path` and `agents.governance`.
- **`scaffold doctor` adds a `governance_mapping` check** that names mapped
  sections the manual lacks, and warns when the manual itself is missing.
- **Plan templates carry an `- Approved: Pending` metadata line.**
- **`scaffold agents install --scope user`** delivers routing guidance, a
  per-project pointer and edit hooks from your home directory, so they reach a
  registered project that is not the editor's workspace root, and a repository
  you cannot add files to. Cursor gets generated plugins selected by a
  `workspaceOpen` hook; Claude Code gets `SessionStart`, `PostToolUse` and
  `PreToolUse` hooks. Shared settings files are merged with a backup;
  `--uninstall` removes what the install recorded.
- **Pre-edit hooks guard read-only paths.** Agent edits to a project's
  `semi_autonomous.safety.read_only_paths` are refused with a message naming
  the setting. Turn off with `agents.protect_read_only_paths: false`.
- **`scaffold-hook` console script**, the light entry point generated hooks
  run, and new config `agents.durability` (`committed` or `local`).
- **`scaffold doctor` adds `guidance_reachable` and `hooks_ran` checks**, and
  its drift check covers user-scope copies.
- **`scaffold agents repair --prefer-managed`** drops unmarked copies of the
  managed block's headings even when they differ, which recovers an
  `AGENTS.md` that carried routing before 0.12 (it adds the managed block
  first). Headings `agents.governance` reads from are kept and named.
  `--apply` saves `AGENTS.md.bak`.
- **`agents.claude_md: import`** writes `@AGENTS.md` as the `CLAUDE.md`
  managed block instead of a second copy of the routing. Ignored, with a
  message, in a shared-layout workspace, where `AGENTS.md` is only a stub.
- **`scaffold doctor` adds an `unstamped_rows` check** counting graph rows with
  an empty `project` in a multi-project workspace, and `state_location` now
  also reports leftover `.scaffold/graph.duckdb` files in project folders.
- **Reviews bring up earlier findings, learnings and ADRs about the same
  files.** The pre-implementation review adds up to five `PRECEDENT`
  challenges and a `precedent` section in the brief;
  `scaffold_prepare_implementation` returns a short `precedent` list;
  `scaffold_impact` adds an uncapped `governance_impact` section (argument
  `include_precedent`). Matches come from graph links, the paths stored on
  findings and learnings (new), earlier plans that changed the same file, and
  ADRs governing them, read from this project, `implementation_project` and
  `precedent.sources`. Automated dependency, consumer and test-coverage
  notices from earlier reviews are left out (`precedent.automated_skip_categories`).
  `PRECEDENT` challenges are kept beside the summary's challenge cap and
  recorded at any severity. `scaffold review precedent <path>` shows the same
  from the CLI. Semantic matching is behind `precedent.semantic` (off).
- **Findings take a disposition.** `scaffold_resolve_finding` accepts
  `disposition` (`resolved`, the default; `deferred`; `not_applicable`, the
  last two needing a reason) and `backlog_id` for the item that carries
  deferred work. Deferred findings are never pruned.
- **Rule checks in the post-implementation review.** Verification gains
  `pre_review_disposition`, `workflow_state_updated`,
  `architecture_changelog`, `package_changelog`, `contract_with_interface`
  and `read_only_paths` rows, judged on the files the plan changed in git
  (its merged or open branches, else the commit recorded at the
  pre-implementation review, else the File Impact Map). Configure them under
  `compliance`. The rows are off by default: set
  `gates.in_progress_to_complete.compliance` to `warn` to report them, or to
  `block` to make a failing row stop `scaffold_complete_plan` before anything
  is written. `scaffold review verify` takes `--plan` and `--base-ref`,
  as do the MCP retro and completion tools (`base_ref`).

### Changed
- **Graph schema 13** adds the `Component` table and its three edge types.
  The next `scaffold index` rebuilds the graph, exporting and re-importing
  preserved findings, sessions, backlog items and review stamps as for
  earlier schema changes.
- **`scaffold plan status` reads the plan's Status line** (through the same
  vocabulary as the orient plan cards) and falls back to checkbox inference
  only when there is none, so a plan marked Complete with unchecked steps
  reports Complete. Plan templates gain `- Status:` and `- Created:` lines;
  with the inventory enabled they also gain `- Roadmap Stage:`,
  `- Components:` and a Component Lifecycle Changes table, and
  `scaffold plan lint` checks the Status vocabulary, the fields on plans
  created on or after `inventory.plan_adoption_date`, and component ids.
  Projects without the inventory see no new lint findings.
- **Always-shown review categories are one shared set** (`PRECEDENT`,
  `COMPONENT`) read by the recording filter, the summary's challenge trim and
  the pre-implementation disposition row.
- **Generated hook scripts are one-line shims into a Python router.** The
  project-level `.cursor/hooks/scaffold-index.sh` and git post-commit and
  post-merge hooks no longer contain shell logic. Single-flight locking and
  coalescing now live in the graph's state directory (under the user state
  directory for a registered workspace, not the project's `.scaffold/`), and
  lock age is read the same way on macOS and Linux. Re-run
  `scaffold agents hooks` to regenerate existing scripts. The
  `write_cursor_hooks` and `write_embedding_commit_hooks` functions take
  `hook_command` in place of `scaffold_bin` and `min_interval_seconds`; the
  interval now comes from the project's config when the hook runs.
- **The `mcp` extra now requires `mcp>=1.3.0,<2`** (was `>=1.0.0`), the first
  SDK release whose server accepts initialize instructions.
- **`scaffold_prepare_implementation` enforces approval.** For a plan with
  `Approval Required: Yes` and no recorded approval, it returns only a `gate`
  naming the question to ask the human and how to record the answer (an
  `- Approved: YYYY-MM-DD by <name>` line in the plan, or an entry under
  `## Approvals` in the workflow state file). This applies on every call, not
  only with `gate_transition`; set
  `gates.ready_to_in_progress.approval_gates: false` to turn it off. While such
  a plan is in Draft, Review or Ready, the session brief's next action is to
  present it for approval.
- **Sessions are per project and close when idle.** Sessions are stamped with
  the resolved project (MCP `working_path`, or the working directory for
  `scaffold session start` and `end`), and lookups match that project exactly,
  so one project's start, decisions and end no longer reuse or close another
  project's session. A session with no session or governance write activity
  for `sessions.idle_hours` is closed the next time a session starts or a
  decision is recorded, with ` [closed: idle]` appended to its summary;
  sessions written before this release (no project) are closed the same way
  once idle. Until then they are not reported as the project's open session,
  so the first chat after upgrading sees `session_open: false` and should call
  `scaffold_session_start`. Set `sessions.idle_hours: 0` for the previous never-expire
  behavior. The graph gains an additive `Session.lastActivity` column; no
  re-index is needed.
- **Workflow blockers match zero-padded plan numbers**, so a blocker naming
  `Plan 090` is attributed to plan 90.
- **The workspace-root `AGENTS.md` router is written only where AgentScaffold
  already manages it.** A team-owned root `AGENTS.md` is no longer appended to,
  and a missing one is no longer created, by `generate-all` or
  `workspace migrate-layout`; both report the skip. Pass
  `scaffold agents generate-all --include-workspace` for the old behavior.
- **`scaffold index` refuses a directory that only contains projects** (an
  unregistered monorepo root above a registered team folder, or a
  multi-project workspace root that is not itself a project) and names the
  projects inside, instead of building one graph over all of them or failing
  with a scoping error. The check is in `agentscaffold.graph.index()`, so the
  edit hook and background refresh refuse too. `--force-root` overrides it.

### Fixed
- **File Impact Map cells that list several files are read as several files.**
  A cell such as `` `src/a.py`, `src/b.py` `` was dropped, and an unquoted
  `a.py, b.py` was read as one path. Cells are now split on commas,
  semicolons, and on `+`, `/`, `and` and `or` with spaces around them, and
  `{a,b}` lists expand. A bare file name after a path takes that path's
  folder. Parenthetical notes and code names that are not paths are ignored.
  Plan impact edges, precedent, the review rows and `diff_plan_vs_code` all
  see the extra files after the next governance reindex.
- **The test-coverage rows find tests that are not named after the file.** A
  source file now counts as tested when a test module imports it, through the
  graph's import edges or, when `tests/` is not indexed, by reading the imports
  of the test modules on disk. Before, only `test_<stem>.py` counted. The
  post-implementation `test_delta` row also skips documents and config, as the
  pre-implementation finding already did, and reports `skip` when the change
  has no source files.
- **The pre-implementation review stamp survives reindexing.** It was stored
  on the `Plan` row, which every governance reindex rebuilds, so a reviewed
  plan read as unreviewed after any plan edit and the strict gate refused it.
  The stamp now lives in a preserved `PlanReview` table (schema 12), which also
  records each repository's HEAD at review; stamps on older graphs carry over
  when they are upgraded.
- **File Impact Map rows with a note after the path are read.** A row such as
  ``| `docs/x.md` (shared docs) | MODIFY |`` was skipped, so those files
  were missing from plan impact, verification and the rule checks.
- **`scaffold_prepare_retro` verifies with the project root and config.** It
  ignored `implementation_project` before.
- **Single-to-multi-project migration re-keys session rows already stamped
  with the project name.** Sessions written since project-scoped sessions
  carry the project on a bare id even in a lone repo; the migration skipped
  them, leaving rows that failed the multi-project integrity check.
- **A marker-less `AGENTS.md` with pre-0.12 routing** now refuses with the
  `scaffold agents repair --prefer-managed --apply` remedy instead of
  suggesting `--allow-append`, which would have added a second copy.
- **Generated workspace router and project stub omit the "Security templates"
  line** when `paths.security_dir` is empty, instead of rendering a blank path.

## [0.12.0] - 2026-09-07

Upgrade: after installing 0.12.0, point Cursor MCP back at the published
`scaffold` (Homebrew / `uv tool`) instead of the sibling `.venv` pin.
No graph schema bump. Operators with a custom `graph.overlap_noise_paths`
list are unchanged (an explicit list replaces the defaults).

### Added
- **MCP responses carry a C3 guidance stamp.** Every tool `meta` includes
  `guidance_rule_path` and `guidance_is_generated`. `scaffold_orient` and
  `scaffold_projects` also return a `guidance` object with copy paths.
  Paths are workspace-relative. The summary view still omits diary keys
  (`stats`, `hot_files`, `recent_plans`, `recent_studies`, `active_adrs`).
  Clients that assert an exact top-level key set will need to allow the
  new `guidance` object and stamp fields.
- **Generated rule files open with an `@generated` banner** (generator,
  workspace-relative source, content hash). `AGENTS.md` gets a create-if-absent
  guidance pointer outside managed markers. `scaffold doctor` warns when
  those files are gitignored; remediation is `.cursor/*` plus
  `!.cursor/rules/`, not a file-level negation under a directory exclude.
- **`dry_run` on every graph write tool.** begin/complete already had it;
  record/resolve finding, record_findings_batch, record/resolve backlog,
  and session start/end/record_decision now honour it too.
- **`scaffold_orient` returns `session_brief`.** Current work, blockers
  for that work, related items, and idle-next come from an open Session
  and plan-file Status, not the Current Implementation table. Summary
  omits diary bodies. `recommended_actions` never suggests
  `scaffold_orient`. Approval Required plus Draft/Review means present
  for approval, not implement.
- **File Impact paths can resolve to a named sibling project.** Optional
  `implementation_project` in `scaffold.yaml` is a registered project
  name, not a filesystem path. Review brief/verify/diff read the plan
  markdown first, then local disk, then that sibling's disk and graph.
  Unresolved paths are `skipped`, not a pass. Unregistered names error
  without walking `$HOME`. `open_graph` / `graph_available` take
  `start=` so the sibling hop opens that project's DuckDB, not cwd's.
- **`scaffold graph impact`** prints importers and callers for a file or
  symbol. It is the CLI stand-in for MCP `scaffold_impact`, used by the
  equipped benchmark arm.

### Changed
- **Benchmark equipped-arm wrappers follow the current CLI.** Container
  scripts call `scaffold graph orient`, `scaffold graph search`,
  `scaffold review prepare`, and `scaffold graph impact` from `/testbed`.
  Equipped setup now runs `scaffold agents generate-all` before
  `scaffold index` so situational routing lands in the container.
  Live LLM smoke is still opt-in and requires a provider key.
- **Generated routing maps job class to the first tool, not a call count.**
  `Situational Tool Use` replaces `High-Value MCP-First Routes`. Call
  compression applies only to fused fields already on the response.
  A short Architectural Research Gate is generated; the full procedure
  stays in project-owned `AGENTS.md`. Run `scaffold agents generate-all`
  to refresh managed blocks.

### Fixed
- **Plan-vs-code symbol spot-checks skip ALL-CAPS filenames and `test_*`
  stems.** `CHANGELOG`, `README`, and `test_assembly` were reported as
  missing symbols because the filename stem was always checked. Title-case
  prose was already filtered; stems now use the same identifier
  rule.
- **`scaffold_staleness_check` plan-card checkbox counts match the plan file.**
  The card only reads Execution Steps when `root` is set. Diff, begin-plan,
  and orient already passed the project root; staleness (and rewrite, which
  clones it) did not, so a live plan could show `0/0` on staleness and
  `17` checked on diff. It now passes `root=default_start()` at that call
  site only.
- **Contract-only overlap no longer marks a complete plan stale.** The MCP
  pack contract is on the overlap-noise denylist with the other
  governance hubs. Contract-only overlap is not stale; mixed overlap with
  real code still is. Operators with a custom `graph.overlap_noise_paths`
  list are unchanged (an explicit list replaces the defaults).
- **`scaffold_orient` no longer lists the same backlog item twice.**
  Qualified `project::bi::hex` and unqualified `bi::hex` rows collapse to
  one id (qualified preferred). `open_backlog_count` uses the same unique
  suffix. The fetch window is wider than three so a leading duplicate
  pair does not starve the unique top-3.
- **Code-intel and governance retrieval tell the truth on a parsed repo.**
  Class context lists `HAS_METHOD` rows (`methods` / `method_count`).
  Function context drops self-CALLS (same name and filePath). Impact
  same-file callers are labelled `self: true`. `scaffold_query` errors
  name `CALLS` / `EXTENDS` / `IMPORTS` instead of `pg_views`. Finding
  search hits use finding text as `name` and `plan::<n>` as `path`.
  `find_studies` matches title tokens as well as tags. ADR ingest
  accepts `**Status**` / `**Date**`. Symbol spot-checks skip Title-case
  prose (`Added`, `Listed`).
- **Review and validate checks no longer certify absence as a pass.**
  TEST_COVERAGE / `test_delta` look on disk for `test_<stem>.py` when
  `tests/` is not in the graph. Layers with a thin mapped subset
  (`unmapped >= 10 * checked`) and contracts with `total_declared == 0`
  return `not_evaluable`. `has_full_decision_chain` requires an ADR or
  spike. Retro `plan_compliance` with zero resolved files is `skip`.
- **`scaffold_validate` staleness checks the call's project root.** The
  check opened the scoped graph and then tested `File` paths under
  `_effective_mcp_root()` (launch-cwd heuristics). A `working_path` call
  could report every file missing while `meta.freshness_status` was
  `fresh`. It now uses `default_start()` so existence follows
  `active_root`.
- **A no-op incremental no longer holds DuckDB exclusive for a full-tree
  walk.** Incremental indexing prunes ignored directories (`.venv`,
  `node_modules`, `.scaffold`, ...) instead of `rglob`ing them, walks
  with no graph connection, and takes `graph.write.lock` only when there
  is work. The edit hook ignores state-dir `file_path`s and stops
  coalescing after `index.last_result=noop`, so MCP hybrid search can
  run while embeddings sit on disk. `graph.embeddings` still ORs into
  CLI incrementals (including the hook) if that flag is on.
- **`scaffold_orient` is a session router again on diary-style
  `workflow_state.md`.** Focus comes from Current Implementation (`Next on
  Plan N`), not the first historical "In Progress" sentence. Standing
  Blockers escalate only when they name the focus plan. `plan_card`
  refetches `filePath` when `get_all_plans` omitted it. Status normalize
  uses the leftmost token. Embeddings `policy_off` is not a next action.
  Summary caps workflow prose at 2,000 characters and adds `workflow_live`.
  `Next on` / `Next:` are the only live Next-on forms (`Next week Plan N`
  is not).

## [0.11.0] - 2026-09-05

**Upgrade action required.** Run `scaffold agents generate-all` so the managed
block becomes routing instead of a second copy of the manual (a `.bak` is
kept). If `AGENTS.md` already has duplicated headings, run
`scaffold agents repair --apply` first. Then `scaffold index` and restart the
MCP server. Re-index is required: the graph schema is now 11.

### Breaking
- **`AGENTS.md`'s managed block is routing only.** The governance manual is
  scaffolded once by `init` and never regenerated. On upgrade, `generate-all`
  lifts the old managed manual out of the markers (keeps a `.bak`) and writes
  the smaller routing block, including Session Working Rhythm. Ownership is
  `<!-- agentscaffold: managed=false -->`. A marker-less file that already
  looks generated refuses unless you pass `--allow-append`. `--force` still
  replaces the entire file and is not that escape. `scaffold agents repair`
  de-duplicates existing copies (dry run by default; refuses when the copies
  differ). `scaffold agents diff-manual` offers template updates against the
  provenance stamp. `scaffold doctor` reports heading overlap. Domain-pack
  references in the manual travel with that stamp: after `init`, pull them
  with `diff-manual`, not `generate`.

### Added
- **Session MCP surface.** `scaffold_session_start`, `scaffold_session_end`,
  `scaffold_session_list`, `scaffold_session_context`, and typed
  `scaffold_session_record_decision` (`kind`: strategic / architectural /
  operational). The generated routing block includes a Session Working
  Rhythm stanza.
- **Plan execution steps in the graph.** `PlanStep` nodes and `PLAN_HAS_STEP`
  edges. Optional plan metadata `Step dependencies:` writes
  `DEPENDS_ON_STEPS`. `scaffold_compare_plans` returns pairwise
  `dependency_cycle`: `none`, `apparent`, or `genuine`.
- **Evidence on findings and learnings.** `evidenceKind` / `evidence` on
  ReviewFinding and Learning. Omit means `unspecified`. Resolving a finding
  against a Plan vertex writes `FINDING_ADDRESSED_BY`.
- **Class hierarchy edges.** Python `EXTENDS` is populated from the existing
  parse capture. `IMPLEMENTS` is still deferred.
- **Governance ingest.** Learnings and `BELONGS_TO_LAYER` rows are written
  from populated source files instead of silently yielding zero.

## [0.10.8] - 2026-08-13

### Fixed
- **The graph extra no longer installs DuckDB 1.5.5.** That version has no
  community `duckpgq` build, so a fresh extras install opened the MCP server
  and then failed every graph read with a 404 on the extension. The extra is
  now `duckdb>=0.10.0,<1.5.5`. Restart the MCP server after upgrading.

## [0.10.7] - 2026-08-13

### Fixed
- **The MCP extra no longer installs `mcp` 2.x.** 0.10.6's extra was
  `mcp>=1.0.0` with no upper bound, so a fresh `uv tool install
  'agentscaffold[all]'` pulled the 2.0 SDK. That SDK's `Server` has no
  `list_tools`, and the process exits before handshake. The extra is now
  `mcp>=1.0.0,<2`. Restart the MCP server after upgrading.

## [0.10.6] - 2026-08-13

**Upgrade note (multi-workspace installs only).** A tool call that omits both
`working_path` and `project`, made against a server whose launch directory
contains several registered projects, now refuses with `ambiguous_project` where
it previously answered. The previous answer came from a project that does not
exist in your registry, so it was describing a different codebase than the one
you asked about. Pass `working_path` (the file or directory you are working on)
or `project=<name>`; `scaffold_projects` lists what the server can answer for.
Single-workspace installs are unaffected. This is a breaking contract change.

### Fixed
- **A no-argument MCP call can no longer be answered from the wrong project.**
  With several workspaces registered, a call carrying no `working_path` was
  answered from a project synthesised out of the launch directory's basename:
  well-formed, plausible, and about somebody else's code. One field report saw
  942 files and 0 plans returned for a project holding 274 files and 23 plans.
  Two things composed into it -- a one-level-deep glob that could only ever find
  a shallow workspace, so "exactly one match" reflected directory layout rather
  than intent, and a marker check that accepted any directory holding a
  `scaffold.yaml` or `.git`, including a home directory with a dotfiles repo. A
  directory with registered project roots beneath it is now treated as a place
  that *contains* projects rather than being one, and the glob stands down once
  the registry has something better to say.
- **A relative `working_path` now resolves against your registered roots.** It
  was joined onto the server's own launch directory, which is a launch artefact
  unrelated to your workspace, so `src/main.py` matched nothing and the call
  quietly fell back to the anchor. A relative path is accepted when exactly one
  registered root explains it, and left unmatched when several do.
- **A synthesised project uses the name its `workspace.yaml` declares.** Falling
  back to the directory basename let resolution succeed while every scoped read
  filtered on a name no row had been written under: results were empty and
  nothing said why.
- **Refusals name commands that exist.** `ambiguous_project` and
  `unknown_project` pointed at `scaffold workspace list`, which reports the
  current workspace manifest rather than the registry the candidates come from;
  a registry error pointed at `scaffold workspace register`, which is not a
  command. They now name `scaffold project list` and `scaffold_projects`.

### Added
- **Responses say which project answered and why.** Tool `meta` now carries
  `project`, `project_root`, `resolution_source` and `project_registered`, plus
  `working_path_unmatched` when a supplied path resolved to no project and was
  therefore ignored. Previously only `scaffold_projects` disclosed any of this,
  which is why a mis-scoped answer was indistinguishable from a correct one.
- **`ambiguous_project` carries `retry_with`**, naming the arguments that would
  make the same call succeed.
- **Package docs match the refusal.** `docs/multi-project.md`,
  `docs/platform-integration.md`, `docs/cli-reference.md`, `docs/user-guide.md`
  and the README now say that a no-argument call with several workspaces
  registered is refused, and that `--workspace` in a shared `mcp.json` is a
  single-workspace option only.

## [0.10.5] - 2026-08-13

**Upgrade note.** Restart the MCP server after upgrading. Writable opens apply
any missing additive columns (including `BacklogItem.resolution` from 0.10.4)
automatically; no re-index or hand ALTER is required. Schema version stays 10.

### Fixed
- **Opening a graph now applies additive columns that `init_schema` used to own.**
  0.10.4 added `BacklogItem.resolution` only inside `init_schema`, so MCP writes
  against a pre-0.10.4 graph raised `BinderException: Referenced update column
  resolution not found in table!`. Writable opens now reconcile
  `ADDITIVE_COLUMNS`; `scaffold doctor` reports a graph that is still behind
  without writing anything. No rebuild; schema version stays 10.

## [0.10.4] - 2026-08-12

**Upgrade note (superseded by 0.10.5).** 0.10.5 applies the missing
`BacklogItem.resolution` column on writable open. On 0.10.4 alone, re-index
(`scaffold index`) or run
`ALTER TABLE BacklogItem ADD COLUMN IF NOT EXISTS resolution VARCHAR DEFAULT ''`
on `.scaffold/graph.duckdb`. No graph rebuild is required.

### Fixed
- **Resolve tools no longer report success for writes that did not happen.**
  `scaffold_resolve_backlog_item` and `scaffold_resolve_finding` used to echo
  `archived` / `resolved` after a zero-row `UPDATE`, and backlog `resolution`
  notes were accepted then discarded (`BacklogItem` had no column). A miss now
  returns `status: not_found` with `error_code: not_found`. Backlog resolution
  notes are stored. Human IDs like `DQ-043` archive a uniquely matching title;
  ambiguous prefixes refuse rather than guess.

## [0.10.3] - 2026-08-07

### Fixed
- **Abandoned graph write locks no longer block every writer for ten minutes.**
  When a holder dies without cleaning up `.scaffold/graph.write.lock/`, waiters
  (MCP writes at 8s, index at 30s) used to fail with `graph_locked` while the
  reaper waited for a 600s mtime gate. The reaper now clears the lock immediately
  when `owner.json` records a dead pid, keeps the mtime fallback for missing
  metadata / unknown liveness, and releases the directory if owner metadata
  cannot be written after acquire. Timeout and `GraphLockError` messages name the
  lock path and stop claiming a writer is "still running" when clearing may be
  what is needed.

## [0.10.2] - 2026-08-07

Fixes a regression, reported from the field, in which the last step of the documented
0.10 upgrade undid the first one.

**Upgrade note.** If you already ran `scaffold agents generate-all` after migrating,
check for a `.cursor/mcp.json` in your project roots and delete any that contain an
`agentscaffold` entry. `scaffold doctor` now finds them for you. They are not removed
automatically because these files are per-repo and often committed, so deleting one on
your behalf could travel into a colleague's checkout through version control.

### Fixed
- **`scaffold agents generate-all` recreated the per-project MCP config that
  `scaffold mcp install --migrate` exists to retire.** Running the two commands in the
  documented order left you back where you started, and the README recommends
  `generate-all` right after `index` — the closing step of the upgrade sequence. Two
  plans had drifted apart: one taught the generator to write a per-project config pinning
  the resolution anchor, and 0.10 replaced per-project servers with a single shared one
  without retiring that writer. The contradiction was already sitting in the source,
  where `mcp/install.py` classifies the very same file as a deprecated registration and
  asks you to delete it.

  The generator now skips the per-project config when a shared server already covers the
  repo — when the root is registered, or when the canonical entry is installed. A lone
  repo with neither still gets the file, so `scaffold init` continues to work with no
  further setup.

- **`generate-all --dry-run` wrote `.cursor/mcp.json` for real.** The writer took no
  dry-run argument, so the caller had nothing to pass and the guard was bypassed rather
  than mislabelled. It also ran its own `mkdir`, so a dry run created `.cursor/` as well.
  Both now touch nothing. `scaffold init --dry-run` was never affected.

- **`scaffold doctor` could not see a stray per-project config** and reported the
  migration as clean while one sat on disk, making the regression invisible to the
  command meant to verify it. It now scans registered roots, and flags a per-project
  config only when a shared server exists to make it redundant — a lone repo whose
  per-project config is its only registration is not misconfigured.

  The one existing warning about these files was emitted through the logger from inside
  the MCP server process, where no human reads it.

## [0.10.1] - 2026-08-07

A documentation-accuracy release. Nothing here requires action on upgrade.

The README on PyPI described a system a version behind in the places that matter most
to a new user, and correcting it turned up one live defect — the reviewer hint below,
which had been silently dead since the Cursor rules file was renamed.

### Fixed
- **The Cursor routing-policy reviewer hint never fired.** `scaffold_prepare_review`
  looks for `.cursor/rules/agentscaffold.md` and adds it to the reviewer hints. Cursor
  only loads `.mdc` rule files, so the generator writes that extension and deletes any
  stale `.md` beside it — meaning the file being looked for is one no current project
  has. The lookup now prefers `.mdc` and falls back to `.md` for projects that have not
  regenerated since the rename.

  The existing test passed throughout, because it created the `.md` file itself and
  asserted on the world the code expected rather than the one the generator produces.

### Documentation
- Corrected `.cursor/rules/agentscaffold.md` to `.mdc` across the README, getting
  started, platform integration, and user guide, plus the source docstrings. Every one
  named a file that is removed on each run.
- Fixed two README commands that did not exist: `scaffold retro check` and `scaffold ci
  setup` are `scaffold retro` and `scaffold ci`.
- The README documents all 31 MCP tools (13 were missing, including the
  `scaffold_begin_plan` / `scaffold_complete_plan` lifecycle pair), the 0.10.0 setup
  path (`scaffold mcp install`, `scaffold project register`, `scaffold doctor`,
  `scaffold gc`), where the graph actually lives now, and what skills are.

## [0.10.0] - 2026-08-07

**One MCP server for a whole workspace, and a graph that sees your relative imports.**

The headline: AgentScaffold no longer needs one MCP server process per
project. A single project-aware server resolves which project each call belongs to from
the path you are working on, which is what makes monorepos and multi-repo workspaces
practical. Alongside it, generated guidance and mutable state stop being copied into
every project root.

The shared server and its diagnostic ship together deliberately. The server alone would
have delivered a breaking change to MCP registration plus a state migration with no tool
to tell you whether the migration worked. That tool is ``scaffold doctor``. Releasing a
migration a version ahead of its diagnostic would create exactly the kind of invisible
failure this work exists to remove.

Because the shared server changed how *every* tool resolves the project it answers from,
the release was gated on a per-tool conformance sweep rather than on the unit suite alone.
That sweep is what produced most of the fixes below, including two defects it found in
the graph itself.

Also included: the finding-extraction fix, the relative-import fix, and two pieces the
conformance sweep depended on — the ``layers`` check and the scoping conformance suite.

**Two things to know before upgrading.** Your graph rebuilds on the first ``scaffold
index`` (see *Fixed*, relative imports). And if you have been running one MCP server per
project, see *Changed* for the migration — old registrations keep working behind a
deprecation notice rather than breaking.

### Added
- **``scaffold doctor``** diagnoses an installation: registered roots
  that no longer exist, a workspace recorded under two different ids, generated rule
  files that have drifted from their canonical source, legacy or interpreter-pinned MCP
  entries, version skew between the MCP server and your CLI, and where the graph
  actually resolves. It only reads — it never repairs — so it is safe to run on a setup
  you already believe is broken. The default exits 0 whatever it finds, so it is safe in
  a shell profile or a hook; ``--strict`` exits non-zero and is the CI gate.
- **``scaffold doctor --tools``** calls every MCP tool once and reports how each behaved,
  answering the question the configuration checks cannot: whether the tools work in your
  installation right now. A graph held by another process reports as ``busy`` rather than
  as a failure, because an index running in the next terminal is routine and a diagnostic
  that cries wolf during it stops being read. Write tools are skipped by default;
  ``--include-writes`` exercises them against a temporary throwaway project with its own
  database, so the command cannot leave findings or backlog items in your governance
  record either way. A database predating the current schema reports once as "graph schema
  is out of date" rather than as a dozen broken tools.
- **``scaffold_validate`` with ``check="layers"``** now works. It was advertised in the
  tool schema and returned "not yet implemented" when called. It enforces the layering
  rule your ``AGENTS.md`` states — a component consumes the layer directly below it and
  does not bypass intermediate ones — reporting both shapes that break it: an
  **inversion**, where a lower layer imports a higher one, and a **skip**, which reaches
  past an intermediate layer.

  It has a third answer besides pass and fail. The check needs layer definitions from
  ``system_architecture.md`` and code files matching their path patterns in the *same*
  graph, and plenty of repositories have one without the other — an architecture document
  governing a codebase that lives elsewhere, for instance. In that case it returns
  ``not_evaluable`` with a reason and a remediation, rather than an empty violation list.
  "No violations found" from a graph containing no layered files would be a claim about
  nothing while reading as a clean bill of health, which for a drift-detection check is
  the most convincing way it could mislead you. Treat ``not_evaluable`` as unknown, never
  as fine.
- **``scaffold graph prune --malformed-findings``** removes findings created by the
  extraction defect described below. Removal covers both the graph and the
  ``governance.json`` artifact that re-indexing restores from — purging only the graph
  would let the next index bring them straight back. Dry run by default, like the rest of
  ``prune``; a clean project reports nothing to remove.
- **The version-skew check** compares what each MCP entry actually launches against the
  running CLI. An entry naming an absolute interpreter keeps launching whatever is left
  at that path after a virtualenv rebuild; the server still starts, just with an old
  AgentScaffold, and nothing says so. It reads the console script's shebang and asks that
  interpreter directly, so it works against installs too old to answer ``--version``.
- **``scaffold gc``** reclaims state directories for workspaces that are gone and
  registry entries pointing at missing roots. It reports only; ``--apply`` is required to
  delete. It removes only what it can *prove* is orphaned, from a record each state
  directory keeps of the root it was created for — a workspace absent from the registry
  is **not** treated as an orphan, because the manifest is the source of truth and its
  graph is live. Directories predating that record are reported and kept.
- **``scaffold --version``**.
- **``scaffold workspace migrate-state``** moves an existing graph out of the working
  tree, with copy-verify-remove semantics and ``--restore`` to go back. Dry run is the
  default. It refuses while any process holds the database, so a live MCP server cannot
  have a file moved out from under it.
- **``scaffold init --dry-run``** reports what init would write without writing it.
- **Canonical routing guidance.** A workspace using the shared asset layout gets one
  committed source of routing policy at its root, and each project's generated rule files
  carry a copy stamped with its content hash. The policy stays inline rather than being
  replaced by a pointer — an agent has to act on the rules without a tool call to fetch
  them — and the stamp is what makes the duplication safe, since a copy that has fallen
  behind becomes detectable rather than merely different. Also served as the
  ``agentscaffold://guidance/routing`` MCP resource. Single-project repositories are
  unaffected and emit byte-identical output to 0.9.x.
- **One project-aware MCP server**. A single MCP entry now serves
  every registered project, replacing one server per repository. New user-level registry
  at ``~/.agentscaffold/registry.yaml`` (or ``$AGENTSCAFFOLD_HOME``), maintained with
  ``scaffold project register/unregister/list``.
- ``scaffold mcp install [--migrate] [--dry-run] [--config <path>]`` writes exactly one
  entry: ``{"command": "scaffold", "args": ["mcp"]}``. No ``cd`` binding, no launcher
  hook, no hardcoded interpreter path, so it survives a virtualenv rebuild and resolves
  ``scaffold.exe`` through ``PATH`` on Windows. Unrelated entries in a shared
  ``mcp.json`` are verified unchanged before anything is written, and an unparseable
  config is refused rather than guessed at.
- ``scaffold_projects`` MCP tool enumerates registered projects and reports which one a
  call resolved to and why. It is the recovery path from an ``ambiguous_project``
  refusal.
- Opt-in federated discovery: ``all_projects=true`` extends from ``scaffold_search`` to
  the governance discovery tools, with ``project`` provenance on every hit.
- ``--restrict-to`` limits a server instance to an explicit allowlist of projects.

### Changed
- **The graph now lives outside your working tree — for registered projects only.**
  A registered workspace resolves to
  ``~/.local/state/agentscaffold/<workspace-id>/graph.duckdb`` (honouring
  ``$XDG_STATE_HOME``; ``%LOCALAPPDATA%\agentscaffold\State`` on native Windows),
  created readable and writable by you alone. An unregistered repository is unchanged
  and keeps ``<repo>/.scaffold/graph.duckdb``. ``AGENTSCAFFOLD_DB_PATH`` and an explicit
  ``graph.db_path`` still take precedence, in that order.
- **Upgrading does not move your graph.** An existing in-tree database keeps winning over
  an empty state directory, because flipping a default is not a migration: doing so
  would point resolution at nothing, silently re-index from scratch, and leave your
  populated database orphaned in the tree. Move it deliberately with
  ``scaffold workspace migrate-state --apply``.
- ``scaffold init`` inside a workspace now joins it — registering the project in both the
  manifest and the registry under one shared id — instead of cloning the workspace's
  shared assets into the project. Re-running it reports "no changes" and writes zero
  bytes.
- **Breaking: an unscopeable tool call is now refused, not federated.** A call that
  cannot be narrowed to exactly one project returns a structured ``ambiguous_project``
  error naming the candidates and the remediation, instead of quietly searching
  everything. Silently answering from the wrong project is worse than an actionable
  error.
- Tool calls scope per call through a context variable rather than by ``os.chdir``, so
  two projects can be active at once and the graph handle pool is actually reachable.
- Embedding weights resolve to one user-level cache (``~/.cache/agentscaffold/models``,
  honouring ``XDG_CACHE_HOME``) instead of one copy per repository. Measured at 87 MB
  per project across four projects on one machine. Repositories with an already-warm
  local cache keep using it, so existing installs do not re-download.
- Registry roots are compared as paths rather than strings, and matching is
  path-flavour correct: case-insensitive for Windows and UNC roots, case-sensitive for
  POSIX and WSL ``/mnt/<drive>`` roots. Windows and WSL roots do not cross-match, since
  the two have separate registries and ``/mnt`` mappings cannot be known from here.

### Deprecated
- **Per-project MCP entries.** They keep working. The server names them once at startup
  along with the command that collapses them. Entries in your shared ``mcp.json`` are
  removed by ``scaffold mcp install --migrate``, which backs the file up first;
  per-repository ``.cursor/mcp.json`` files are reported but never edited
  automatically, because they are often committed and a deletion could reach another
  checkout.

### Fixed
- **Finding extraction matched ``[CATEGORY]`` tokens anywhere in a line**,
  instead of only at the start where a real finding marker sits. Ordinary prose that
  happened to mention one produced a garbled finding with truncated text — including,
  with some irony, the plan documents that described the bug, which regenerated the bad
  rows on every re-index. The pattern is now anchored to the line start and a write-time
  guard rejects malformed text before it reaches the graph. Existing bad rows are not
  removed automatically; see ``scaffold graph prune --malformed-findings`` above.
- **Relative Python imports produced no ``IMPORTS`` edge**, so ``scaffold
  impact`` under-reported blast radius on any package that uses them — 22.8% of ``from``
  statements across 88 real packages, with 75 of the 88 affected. ``from .core import x``
  built a candidate path with a doubled separator (``src/pkg//core.py``); ``is_file()``
  normalised that and returned true, so the resolver reported success and returned a
  string the file map could never match, and the import was filed unresolved. Relative
  imports now resolve by counting the leading dots — one dot is the importing file's own
  package, each further dot ascends a level — within that package only. A relative import
  naming a module that is not there stays unresolved rather than matching a same-named
  file elsewhere in the tree.

  AgentScaffold's own source contains no relative imports at all, which is why indexing
  itself constantly never revealed this.

  **Existing graphs are affected and heal automatically.** A graph built before this fix
  is structurally valid and quietly missing edges, which is the worst state for impact
  analysis: an under-reported blast radius is indistinguishable from a small one. The
  graph schema version is bumped from 9 to 10 so those graphs rebuild on the next index,
  preserving findings, sessions and backlog items as any schema rebuild does. No action is
  required beyond running ``scaffold index`` as usual; the first run after upgrading will
  take a full-rebuild's time rather than an incremental one.
- A workspace could end up recorded under two different ids: ``scaffold workspace
  onboard`` generated one into ``workspace.yaml`` while registration independently minted
  another for the registry. Resolution prefers the manifest, so the graph kept working
  while the registry reported an id that keyed nothing — and removing the manifest would
  have re-keyed state and orphaned a populated graph. An id that already exists in either
  place is now adopted rather than regenerated.
- ``scaffold workspace migrate-state`` left the freshness watermark and governance
  fingerprint behind, so a freshly migrated graph looked stale and re-indexed on first
  use — the exact failure the sidecar handling existed to prevent. It carried a list of
  two filenames (``freshness.json``, ``graph_meta.json``) that nothing in the codebase
  has ever written, and the test seeded those same invented names, so both agreed with
  each other and neither matched the disk. The filenames now come from one shared
  constant that the writers and the migration both import.
- ``mcp/freshness.py`` resolved the database path itself instead of going through the
  shared resolver, so freshness could be tracked against a different file than the graph
  was read from.
- Registry writes are serialised by a lock spanning the whole read-modify-write cycle.
  Atomic writes (added earlier in this phase) ruled out torn reads but not lost updates:
  registering is read-modify-write, and two interleaved cycles could discard one
  workspace while leaving a well-formed file.
- ``scaffold workspace onboard`` now mirrors its manifest into the user-level registry,
  so the existing onboarding path does not need a second registration step.

## [0.9.6] - 2026-07-15

### Fixed
- MCP ``detail=summary`` trim: ``apply_detail`` no longer raises
  ``AttributeError: 'int' object has no attribute 'endswith'`` when a review payload
  contains an evidence dict keyed by non-string values (e.g. the ``similar_plans``
  gap evidence keyed by plan number). This crashed ``scaffold_begin_plan`` for any
  plan whose review produced a ``SIMILAR_PATTERN`` gap, since begin-plan always runs
  ``prepare_review`` through the default summary trim. Non-string keys are now
  preserved and recursed into; string-key markdown-stripping and list caps are
  unchanged, and ``detail=full`` was never affected.

## [0.9.5] - 2026-07-14

### Added
- Workspace shared asset layout: a first-class ``asset_layout`` policy
  in ``workspace.yaml``. ``layout: shared_workspace`` promotes reusable *process*
  assets (prompts, standards, templates, collaboration protocol, commands, shared
  security templates) to a single committed copy at the workspace root while each
  registered project keeps its own system of record (plans, ADRs, contracts,
  spikes, state, backlog, architecture, vision). The default remains
  ``project_local`` (fully backward compatible; a workspace with no
  ``asset_layout`` block is unchanged).
- MCP resolution anchor: ``scaffold mcp --workspace <root> --project
  <name>`` and the ``AGENTSCAFFOLD_WORKSPACE_ROOT`` / ``AGENTSCAFFOLD_PROJECT``
  environment variables pin the project resolution anchor so no-argument tools
  (``scaffold_orient``, staleness validate) resolve the intended project even when
  the IDE opens a parent folder. Generated ``.cursor/mcp.json`` emits the
  ``--workspace`` / ``--project`` args in a multi-project workspace.
- Stub-first agent files: under ``shared_workspace`` the project
  ``AGENTS.md`` is a thin pointer to shared process assets, and a thin
  workspace-root router ``AGENTS.md`` is generated. Managed ``.gitignore`` block
  now also ignores personal overlays (``AGENTS.local.md``,
  ``.cursor/rules/local.*.mdc``) without untracking team files.
- ``scaffold workspace migrate-layout``: brownfield migrator with
  ``--dry-run`` (default) / ``--apply`` / ``--prefer-project`` / ``--keep-diverged``
  / ``--force`` / ``--json``. Promotes identical/unique process assets, requires an
  explicit policy for diverged copies, never moves project system-of-record files,
  refuses a dirty worktree without ``--force``, and is idempotent. ``scaffold
  workspace onboard --shared-layout`` writes the ``asset_layout`` block directly.

## [0.9.4] - 2026-07-12

### Added
- MCP call-compression hardening: empty ``scaffold_search`` /
  ``scaffold_impact`` / missing-symbol ``scaffold_context`` responses inline
  ``why_empty`` + bounded ``grep_fallback``; ``scaffold_orient`` embeds
  ``recommended_actions``, ``plan_progress``, and ``next_action_focus``;
  compare/staleness expose ``lead_shared_files`` / ``lead_overlap`` with
  frequency demotion for ubiquitous paths; ``diff_plan_vs_code`` returns
  ``next_unchecked_step`` and symbol spot-checks. Checkbox counts are scoped
  to the Execution Steps section only. Shared agent rule policy (Cursor,
  Claude, Windsurf, prompt) teaches call-compression: prefer fused fields
  over redundant ``why_empty`` / ``grep_graph`` / ``next_action`` hops;
  mid-impl progress routes to ``scaffold_diff_plan_vs_code``. Eval harness
  covers the new tools, fused empty-result fields, adoption intents, and a
  call-compression efficiency scenario; README efficiency figures refreshed
  from ``eval/reports/latest.md`` (120 scenarios).
- Agent MCP tool pack: ``scaffold_diff_plan_vs_code``,
  ``scaffold_grep_graph``, ``scaffold_why_empty``, ``scaffold_next_action``;
  embedded ``plan_card`` (no full plan dump); ``dry_run`` on begin/complete;
  ``detail=summary|full`` on heavy read composites; fail-loud required-arg
  validation (e.g. empty ``scaffold_impact`` target).

### Fixed
- MCP read tools no longer block ~20s+ on the exclusive graph write lock while
  an in-process incremental refresh runs. ``open_graph(read_only=True)``
  skips the AgentScaffold writer wait; same-process DuckDB concurrent readers
  succeed and set ``meta.read_during_refresh`` / ``freshness_status=refreshing``.
  Cross-process DuckDB file locks still soft-fail quickly with
  ``refresh_in_progress`` rather than the old multi-retry hard wait. Write tools
  keep exclusive lock semantics.
- Staleness / compare / prior-experiment overlap signals ignore ubiquitous
  governance docs by default: ``docs/ai/contracts/README.md``,
  ``workflow_state.md``, ``backlog.md``, and ``architectural_design_changelog.md``.
  Meaningful code/config overlaps still drive ``is_stale`` and ``conflict_risk``;
  filtered noise is reported via ``overlap_noise_filtered*``. Override with
  ``graph.overlap_noise_paths`` in ``scaffold.yaml``.
- Keyword / hybrid code search no longer misses symbols outside a blind
  ``LIMIT`` window. ``_keyword_search`` filters candidates with
  SQL ``contains(lower(...), term)`` before capping rows, then keeps Python
  scoring. Fixes empty ``scaffold_search`` results for names like
  ``normalize_feeds`` on large graphs when embeddings are absent.

## [0.9.3] - 2026-07-11

### Fixed
- MCP stdio transport no longer breaks when async freshness or embedding refresh
  runs an in-process incremental index. Rich progress / Index Summary
  output is suppressed via `index(..., quiet=True)` in background workers, and
  MCP server startup installs a quiet pipeline console so stdout stays JSON-RPC
  only. Symptom was Cursor logging `Unexpected token 'I', "Incrementa"... is not
  valid JSON` followed by `Not connected` on tools like `scaffold_orient`.

## [0.9.2] - 2026-07-10

### Added
- Auto `.gitignore` managed block in the install sequence. `scaffold
  init` and `scaffold agents generate-all` now ensure the project `.gitignore`
  contains an AgentScaffold-managed section that ignores the runtime artifacts
  the package writes into a consumer repo (`.scaffold/` -- graph DB, model cache,
  hook logs, index lock/stamp, schema-migration exports -- plus the
  `.venv-scaffold/` dedicated-venv convention and `*.duckdb`/`*.duckdb.wal`
  globs). The writer uses `#`-comment markers and is never destructive: it
  creates the file if absent, refreshes only the region between its markers, or
  appends the block to a pre-existing `.gitignore` without touching any user
  lines (there is deliberately no wholesale-replace path, even under `--force`).
  These entries were previously hand-added by consumers; they now ship for every
  generated project.
- Generic governance controls in the generated `AGENTS.md` template.
  The shipped `agents/agents_md.md.j2` now documents the Two-Phase Governed
  Lifecycle (begin-plan/complete-plan agent action checklists, the
  `freshness.gate_strict` strict-mode deferral, and the "tools own graph state;
  agent owns file state" boundary), an Architecture Changelog Scope section
  (durable architecture changes only), Session Handoff Hygiene, an
  immediate-fix-vs-backlog decision rule, and a Study Artifact Naming convention.
  A parity one-line changelog-scope prohibition is added to the Cursor rules
  summary. These were previously hand-added by consumers; they now ship for every
  generated project.

### Fixed
- Query escaping, search provenance, and coverage honesty. SQL string
  literals are now escaped consistently and correctly for DuckDB via a single
  `sql_escape` helper (quotes are doubled; backslashes are left literal), fixing a
  latent bug where identifiers containing an apostrophe (file paths, study
  outcomes, spike titles, session summaries, contract symbol names) could break a
  query or slip past the ad-hoc backslash escaping used in most of the review
  query layer. Federated `scaffold_search` now reports project provenance:
  `SearchResult` carries a `project` field and `format_search_results` shows a
  Project column for multi-project results (single-project output is unchanged).
  The plan/governance read tools are more honest about an empty graph:
  `scaffold_orient`, `scaffold_compare_plans`, `scaffold_staleness_check`, and
  `scaffold_decision_context` attach a `graph_warning` when the graph has 0 files
  and 0 plans so a confident negative (`is_stale: false`,
  `has_full_decision_chain: false`) is not mistaken for a confirmed absence, and
  `compare_plans` labels `conflict_risk` with its heuristic basis.
- Graph-tool rendering and signal hygiene. `scaffold_staleness_check`
  and the rewrite context no longer miss completed plans whose status carries a
  trailing date or note (e.g. `COMPLETE (2026-07-09)`); completed detection now
  uses tolerant status normalization. `scaffold_orient` no longer lists an ADR
  with a descriptive status like `Superseded by ADR-012` as active. The
  plan/governance composites (`orient`, `prepare_review`, `decision_context`,
  `prior_experiments`, `find_studies`, `find_adrs`) now strip internal
  `alias.field` query-column prefixes from agent-facing output, matching
  `search`/`context`/`impact`, and tools that echo plan status expose a
  normalized value alongside the raw string.

### Added
- Architecture-layer and contract-to-file graph ingestion. The
  `system_architecture.md` baseline is now parsed into `ArchitectureLayer` nodes
  and each source file is linked to its most-specific layer via `BELONGS_TO_LAYER`
  (matching the machine-readable path globs in the doc's Components tables). This
  activates the previously-inert LAYER challenge, INTEGRATION_POINTS gap, and the
  brief's `layer_coverage` signal for repos whose graph contains both the
  architecture doc and the source tree. Contracts additionally gain a direct
  `CONTRACT_ABOUT_FILE` edge (derived from the files declaring their functions and
  classes), and `get_contracts_for_file` resolves via that edge with a fallback to
  the declares-join. Governance freshness now also watches
  `docs/ai/system_architecture.md`.

### Changed
- Pre-review signal quality. `scaffold_begin_plan` now persists only
  high-value findings (high severity, de-duplicated against already-open
  findings) instead of writing every generated challenge and gap, so repeated
  reviews no longer flood the finding graph. The full challenge/gap lists remain
  in the returned payload.
- Modification-frequency ("architectural instability") challenges and the brief
  frequency signal, plus missing-test-coverage gaps, now apply only to parsed
  source files. Append-only governance/docs artifacts (workflow_state, contract
  registries, studies, runbooks) are no longer flagged as unstable or untested.
- `LEARNING` challenges are capped and ranked per file (unincorporated first,
  then most recent) with an explicit disclosure that linkage is by plan
  co-occurrence, not semantic relevance.
- The compact orient summary in `scaffold_begin_plan` now reports methods,
  classes, and import/call edge counts (not just top-level functions), and the
  brief surfaces `layer_coverage`/`contract_link_count` so absent layer and
  contract data reads as unconfirmed rather than a clean result.
- Prior-plan status is normalized to a known vocabulary and a trailing
  `(YYYY-MM-DD)` date is recovered from status text in review briefs.

## [0.9.1] - 2026-07-08

### Fixed
- Added shared graph write coordination across indexing, MCP graph opens, and
  runtime governance writes. `scaffold_begin_plan`, `scaffold_complete_plan`,
  and other MCP graph-backed paths now retry transient DuckDB lock contention
  before returning `graph_locked`, while generated Cursor edit hooks defer their
  background incremental index when lifecycle/governance writes are active.
- Governance freshness now watches `docs/ai/backlog.md`,
  `docs/ai/backlog_archive.md`, and `docs/ai/state/governance.json`, preventing
  backlog/governance artifact edits from staying invisible to graph-backed
  orientation and review tools.

## [0.9.0] - 2026-06-23

Multi-project workspace hardening discovered while running AgentScaffold against
real multi-project workspaces. Five related fixes; all preserve single-project
behavior (scoping is a no-op there, and `project=None` reproduces prior IDs and
queries byte-for-byte).

### Added
- MCP tools accept an optional `working_path` argument (advertised on every
  object-schema tool). In a multi-project workspace the server resolves the
  owning project root from that path and scopes the call to it, so reads follow
  the file the agent is editing even though the editor launches the MCP server
  from one fixed directory. Empty/unresolvable `working_path` keeps the default
  root; explicit `project` / `all_projects` still take precedence.
- `_route_root_for_working_path` resolves a project root from an absolute or
  workspace-relative path; `_dispatch_tool` chdir's into it per call so all
  cwd-derived project scoping retargets without per-tool changes.

### Fixed
- MCP: a federated fail-open default. When the effective root is not a
  registered project and the caller did not scope explicitly, the call now
  federates across all projects instead of raising `ScopingError`.
- MCP: accurate `retrieval_status` for cold tools (e.g. `scaffold_stats`). The
  embedding weights cache is now pinned from config in `_dispatch_tool` before
  the retrieval-status probe, so cold tools no longer report `degraded` while
  semantic search actually works.
- Findings: review findings are now project-scoped. `_finding_id` folds the
  owning project into its hash key (plan numbers are not unique across
  projects), `record_finding` / `record_findings_batch` stamp the `project`
  column and scope `File` lookups, and `resolve_finding` / `get_open_findings`
  accept a `project` filter. MCP finding handlers and `scaffold_prepare_review`
  resolve the active project via `_current_project_or_none()`.
- Backlog: same class of fix on the backlog path. `_backlog_id` folds the
  project into its hash key; `record_backlog_item` / `record_backlog_items_batch`
  stamp the `project` column and scope the `Plan` lookup; `resolve_backlog_item`,
  `get_open_backlog_items`, and `get_backlog_items_for_plan` (in both
  `graph/backlog` and the `review/queries` wrappers) accept `project`. The
  orient open-backlog count is project-scoped to match the list.
- Agent rule delivery: the generated Cursor routing rule is now written as
  `.cursor/rules/agentscaffold.mdc` with `alwaysApply: true` (Cursor only loads
  `.mdc` rules), per-reviewer rules are written as `<reviewer>.mdc`, and stale
  `.md` files from older generations are removed. The `AGENTS.md` template gains
  "AgentScaffold MCP Tools" and "Multi-Project Workspace Discipline" sections so
  the `working_path` discipline reaches every agent platform.

### Migration
- Code stamps `project` only on new writes. Graphs that already hold findings or
  backlog items written before this release will have rows with an empty
  `project` column; backfill them per project (regenerate the project-scoped ID,
  rewire the `BACKLOG_ITEM_OF` edges, then re-sync governance write-through) or
  rebuild with `scaffold index`. Existing projects should re-run
  `scaffold agents` / `scaffold agents cursor` to adopt the `.mdc` rule outputs.

## [0.8.0] - 2026-06-16

### Added (async embedding lane and resident embedder)
- Added `graph.async_embeddings` (`off | idle | interval | commit`, default
  `off`) so projects can opt into background embedding refresh without changing
  historical behavior. With `off`, AgentScaffold schedules nothing and never
  loads the embedding model.
- MCP responses now include async embedding lane state and can schedule a
  single-flight background embedding refresh when retrieval is degraded (for
  example, no embeddings are indexed) and the structural index lock is idle.
- The embedding scheduler reuses the existing process-level model cache, making
  the resident model lazy and opt-in, and honors
  `graph.embedding_min_interval_seconds` for debounce.
- Generated git `post-commit` and `post-merge` hooks can request a non-blocking
  `scaffold index --incremental --embeddings` reconcile for the `commit` policy.
- Incremental `--embeddings` can now reconcile missing embeddings even when
  there are no structural changes, while changed-file runs remain scoped to the
  affected neighborhood.
- Tightened the embedding-lane validation target by typing legacy MCP
  decorator/helper signatures and isolating the governance migration test from
  the repo-level governance artifact; the package suite is back to all-green.
- Live benchmark execution now validates the expected mini-swe-agent Docker API
  before constructing a live environment, so unsupported mini-swe-agent releases
  fail closed instead of starting a container and then crashing on a missing
  method.

### Changed (incremental indexer scoping and hook debounce)
- `scaffold index --incremental` now keeps per-edit work proportional to the
  changed-file neighborhood: unchanged files use an `(mtime, size)` metadata
  prefilter before hashing; empty changesets exit as explicit no-ops; import and
  call re-resolution are scoped to changed files plus direct importers; config
  references refresh only for changed configs or configs that referenced refreshed
  code; and community detection is skipped on content-only edits by default.
- Incremental `--embeddings` runs now pass the changed-file scope into
  `generate_embeddings`, preserving the existing content-hash skip while avoiding
  per-node existence checks across the whole store.
- Generated edit hooks remain non-blocking and single-flight, and now honor
  `graph.incremental_min_interval_seconds` as an optional interval guard. Claude
  Code built-in freshness hooks route through the same wrapper script instead of
  launching a blocking raw `scaffold index --incremental` command.
- Generated collaboration protocol docs are richer out of the box: prompting
  patterns, communication patterns, quality checkpoints, future-regret triage,
  escalation triggers, anti-patterns, and human-readable review terminology now
  ship in the package template. Domain review sessions render only when domains
  are configured.

## [0.7.0] - 2026-06-16

Foundation work plus its follow-on features:
multi-project / durability groundwork, shared-policy inheritance, namespaced
multi-project workspaces, collaboration ergonomics, semantic search quality,
eval harness coverage, and the AgentScaffold Benchmark CLI.

### Fixed (trust/safety: never clobber org/user-owned agent or skill files)
- **Project-owned agent docs are never overwritten -- guidance is appended into a
  managed block.** `scaffold agents generate-all`, `scaffold agents generate`,
  `scaffold agents cursor`, and a fresh `scaffold init` previously overwrote
  `AGENTS.md`, `CLAUDE.md`, `.windsurfrules`, and `.cursor/rules.md`
  unconditionally, silently destroying hand-authored content (a real footgun for
  established repos and multi-user/org teams). These project-owned docs are now
  written via a new `write_managed_block` helper that delimits generated guidance
  with sentinel markers
  (`<!-- BEGIN AGENTSCAFFOLD MANAGED SECTION -->` ... `<!-- END ... -->`):
  - **File absent** -> created with the managed block.
  - **File has the markers** -> only the region between them is refreshed;
    everything outside is preserved (idempotent, no duplication on re-runs).
  - **File exists WITHOUT markers (org/user-owned)** -> a fresh managed block is
    **appended** to the end; not one existing byte is touched.
  - `--force` rewrites the whole file, saving a `.bak` snapshot first.
- **User/org-authored skills are never overwritten.** Generated `SKILL.md` files
  now carry a `managed_by: agentscaffold` frontmatter marker. `scaffold agents
  skills` writes a skill only when it is absent or previously generated by
  AgentScaffold; a same-named file lacking the marker is preserved (a warning is
  logged). `--force` overwrites it after saving a `.md.bak` snapshot.
- Machine-owned files (`.cursor/rules/agentscaffold.md` routing/trust policy,
  per-reviewer rules, enforcement hooks, agent stubs) are still regenerated every
  run so policy/config updates land; `.cursor/mcp.json` remains skip-if-exists.
- Added `--force` to `scaffold agents generate`, `agents cursor`,
  `agents generate-all`, and `agents skills`.
- These safety guarantees are documented in `docs/platform-integration.md`
  ("File Safety: What AgentScaffold Will and Will Not Overwrite") and summarized in
  the README.

### Changed (agent guidance for new capabilities)
- **Multi-project workspace discipline in generated rules**: the shared rule
  policy rendered into `.cursor/rules/`, `CLAUDE.md`, and other platform agent
  files now teaches project scoping -- reads default to the current project,
  plan numbers and file paths are not unique across projects, `--project` /
  `--all-projects` widen scope (with provenance on federated hits), and
  `scaffold graph duplicates` finds cross-project reuse candidates. The section
  is a no-op for lone single-project repos. Run `scaffold agents generate-all`
  to refresh existing agent files.
- **Multi-project docs now show real-time agent scoping.** README and
  configuration docs include a two-repo example showing that the agent's current
  working directory determines the default project, while `--project` and
  `--all-projects` are explicit cross-project scope wideners.

### Added (semantic search quality, Tiers 2-3)
- **Embedding model is configurable and its weights cache is workspace-pinned.**
  New `search:` config block (`search.embedding_model`, default `all-MiniLM-L6-v2`;
  `search.cache_dir`, default `.scaffold/models`). Indexing and querying now load
  the model from the same pinned cache so they always agree.
- **`scaffold graph warm`** provisions (downloads + caches) the embedding model
  once, deliberately. This fixes a real fragility: installing the `[search]` extra
  gets the *library* but not the model *weights*, which sentence-transformers
  otherwise downloads lazily on first index/search -- a runtime failure when
  offline/air-gapped/CI/sandboxed. `scaffold graph warm` makes that step explicit.
- **`scaffold graph model-status`** reports readiness: package installed? weights
  cached (offline-ready)? cache dir? and tells you exactly what to run.
- **Offline-graceful degrade.** When the package + embeddings are present but the
  model weights are not cached (and there is no network), semantic/hybrid search
  now degrades to keyword-only with an actionable message ("run `scaffold graph
  warm`") instead of failing mid-query. `scaffold graph search`/MCP `scaffold_search`
  surface this via the existing `retrieval_status`/`retrieval_reason`.
- **Model provenance and mismatch safety.** `EmbeddingStore` now records the
  embedding model and input-text hash for each row (schema v9). Search filters to
  the active configured model and reports a re-index instruction rather than
  comparing incompatible vectors after a model swap.
- **Governance recall.** Plans, learnings, review findings, studies, ADRs, spikes,
  and backlog items now have embedding text builders and can be searched with
  `scaffold graph search --kind governance` (or `--kind all`). MCP clients get a
  dedicated `scaffold_recall_governance` tool plus `kind` support on
  `scaffold_search`.
- **Incremental embedding skip.** Embedding input text is SHA-256 hashed; rows
  whose `(node_id, node_type, model, text_hash)` already exists are skipped during
  embedding generation, avoiding unnecessary re-encoding.
- **Optional precision/performance paths.** DuckDB `vss`/HNSW index creation is
  attempted best-effort when the extension is available, with exact cosine as the
  correctness fallback. CrossEncoder reranking is implemented behind `--rerank`
  / `search.rerank` and remains off by default.
- Note: forcing the `[search]`/torch dependency at install time would NOT solve
  the weight issue (weights are not bundled in the wheel) and would bloat every
  install; the `[search]` extra stays optional, and provisioning is the explicit,
  offline-safe fix. Documented in `docs/configuration.md` and
  `docs/platform-integration.md`.

### Added (eval harness coverage and rigor cost-benefit)
- **Multi-project eval scenarios** for scoped/federated search, duplicate
  detection, and single->multi migration integrity.
- **Search-quality eval scenarios** for keyword vs hybrid retrieval, embedding
  normalization, and model-readiness reporting.
- **Rigor cost-benefit proxy scenarios** comparing minimal/standard/strict
  governance settings.
- **Thread-safe governance writes** via a shared DuckDB write lock, fixing a
  pre-existing concurrent-write crash in the eval harness.

### Added (AgentScaffold Benchmark foundation)
- **`scaffold benchmark` preflight and dry-run commands.** The new benchmark CLI
  group includes `models`, `doctor`, and `run --dry-run` so users can inspect
  selectable model configs, verify Docker/dependency/API-key/pricing readiness,
  and preview a two-arm benchmark plan without starting containers or live model
  calls.
- **Optional benchmark dependency extra.** Live-run dependencies
  (`mini-swe-agent`, `litellm`, `datasets`) are behind
  `agentscaffold[benchmark]`, keeping the base install light while making live
  benchmark setup explicit.
- **Cost-source transparency.** Built-in benchmark model metadata records provider,
  API-key env var, and pricing source (`litellm`). The docs distinguish provider
  API pricing from Cursor subscription/usage pricing, which requires a separate
  adapter before any Cursor-specific savings claims.
- **Benchmark task and report contracts.** Added deterministic task graders for
  tests-go-green and planted-defect review tasks, a serializable `summary.json`
  result schema, per-arm metric aggregation, and `scaffold benchmark compare` /
  `report` commands for saved results. Live execution will write into these
  contracts in a later release.
- **Guarded live-runner adapter boundary.** Added baseline/equipped arm
  definitions, isolated task workspace setup, container-local `scaffold-*`
  wrapper scripts, trajectory metric extraction, and a guarded mini-swe-agent
  adapter that fails closed with actionable dependency/setup messages until the
  concrete Docker run loop is completed.
- **Concrete mini-swe-agent Docker adapter.** The guarded adapter now builds the
  selected model config, starts a mini-swe-agent Docker environment, copies the
  isolated task workspace into `/testbed`, installs equipped-arm wrappers, runs
  the agent, executes task validation, extracts trajectory metrics, and writes
  benchmark summaries. Reports now include seed pass-rate ranges when multiple
  seeds are present.

### Changed (semantic search quality, Tier 1)
- **Richer embedding text**: code embeddings now include each definition's
  docstring or leading comment (read from its source slice at index time), not
  just `name + signature + module`, so semantic search matches on intent rather
  than identifiers alone. Best-effort and additive -- when source is unavailable
  the text falls back to the previous representation.
- **Store-time vector normalization**: embeddings are L2-normalized before
  storage, so cosine similarity equals the dot product and a future L2 ANN index
  ranks identically. Re-index to regenerate vectors in the new representation.
- Hybrid retrieval (lexical/symbol + vector via reciprocal-rank fusion) remains
  the default search mode; `--mode keyword|semantic` are the escape hatches.

### Added (namespaced multi-project workspace)
- **Multi-project workspaces**: several projects can share one knowledge-graph
  cache. A `workspace.yaml` at the workspace root lists member projects; every
  node is then namespaced by project (`{project}::{raw_id}`) and stamped with a
  `project` column. A lone repo with no `workspace.yaml` is byte-for-byte
  unchanged (single synthesized project, no ID prefixing, every scope predicate a
  no-op).
- **`scaffold workspace` commands**: `workspace list` shows the workspace mode
  and member projects; `workspace onboard <dir> [--name]` registers a project
  (creating the manifest on first use) and reports the single->multi transition.
- **Project-scoped reads by default**: in a multi-project workspace, search
  (`scaffold graph search`, MCP `scaffold_search`) and governance reads
  (plans/studies/ADRs/spikes/findings/learnings, including file-path-keyed
  lookups) default to the current project so an agent never misreads a sibling
  project's knowledge. `--project NAME` retargets and `--all-projects` federates
  (federated hits carry per-row project provenance).
- **`scaffold graph duplicates`**: surfaces cross-project near-duplicate
  definitions (federated pairwise cosine over embeddings) to drive shared-library
  reuse. Single-project repos report nothing.
- **Atomic single->multi mode flip**: `workspace onboard --migrate-existing NAME`
  re-keys an existing single-project cache in place (nodes + edges + embeddings
  in one transaction, idempotent, rollback-safe), and `verify_integrity` asserts
  every project-stamped row carries its matching id prefix.

### Changed / Breaking (namespaced multi-project workspace)
- **Schema `SCHEMA_VERSION` 7 -> 8**: additive `Project` node + `project` column
  on node tables and `EmbeddingStore`. The bump triggers the existing fail-closed
  export -> rebuild -> import on the next `scaffold index`; governance is
  preserved. Single-project IDs stay unprefixed.
- **Shared cache location**: a relative `graph.db_path` now resolves under the
  workspace root (the nearest `workspace.yaml`), not each project root, so
  workspace members share one cache. For a lone repo the workspace root is the
  project root, so the resolved path is unchanged.
- **Project names** are restricted to `[A-Za-z0-9._-]+` (no whitespace, quotes,
  or `::`) so they are unambiguous as an ID prefix and safe to inline in scope
  predicates.

### Added (collaboration ergonomics)
- **Opt-in governance-file sharding**: with `collab.sharded: true`, the
  high-contention `workflow_state.md` / `backlog.md` can be stored as per-entry
  fragments so concurrent writers touch different files. `scaffold state split`
  shards an existing file (reversible) and `scaffold state render` reassembles
  the canonical file deterministically (stable order; rendering twice is
  byte-identical). Defaults to `false`, so existing repos are unaffected.
- **Advisory plan claims**: `scaffold plan claim <number> --owner <who>` records
  git-backed, advisory ownership of an in-flight plan; `scaffold plan release`
  clears it. `scaffold plan status` shows an Owner column when claims exist.
  Claims are visibility, not enforced locks (git still resolves concurrent edits).

### Added (config inheritance)
- **`extends:` in `scaffold.yaml`**: a project can inherit shared policy (rigor,
  gates, standards, reviewers, prohibitions, approval rules) from a base config
  instead of copying it into every repo. The base is a filesystem path
  (absolute, or relative to the file that declares `extends`; a directory
  resolves to its `scaffold.yaml`) or the literal `home`.
- **Org/user home**: `extends: home` resolves to `$AGENTSCAFFOLD_HOME` (else
  `~/.agentscaffold/scaffold.yaml`). An absent home config is a no-op, so a repo
  with `extends: home` still works on a machine without shared config.
- **Deterministic precedence** (low -> high): built-in defaults, then the
  `extends` base chain (recursively), then the project `scaffold.yaml`, then
  environment overrides (e.g. `AGENTSCAFFOLD_DB_PATH`). Deep-merge per field;
  lists are replaced wholesale, not concatenated. Cycles and missing explicit
  bases raise a clear error; an absent `home` base is silent.
- **`scaffold config show`**: prints the inheritance chain (base-first) and the
  effective merged configuration, so precedence is debuggable.
- Repos without `extends:` are unaffected (resolution is byte-for-byte today's).

### Changed
- **Path/root unification**: all CLI commands now resolve governance
  paths through one project-root rule (nearest `scaffold.yaml`, then nearest
  `.git`, then the working directory) and one `ResolvedPaths` accessor derived
  from `GraphConfig`. Commands that previously hardcoded `docs/ai/*` literals
  (`plan create/lint/status`, `spike create`, `study create/list/lint`,
  `retro check`, `metrics`, `validate`, `domain add`) now honor customized
  `graph.*` paths. Defaults equal the previous literals, so an uncustomized repo
  is unaffected.
- **`db_path` resolves from the project root**: `open_graph` and the
  index pipeline now resolve a relative `graph.db_path` against the project root
  instead of the bare working directory, so querying the graph works from any
  subdirectory and matches where `scaffold index` writes it. Repos that relied on
  a relative `db_path` resolving against a subdirectory should set an absolute
  `db_path` or run from the project root. Absolute `db_path` values are unchanged.

### Added
- New `graph.*` config fields (additive, defaults = previous literals):
  `backlog_file`, `backlog_archive_file`, `standards_dir`, `prompts_dir`,
  `templates_dir`, `plan_completion_log_file`, `security_dir`.
- **Git-backed governance serialization**: review findings, sessions,
  and backlog items recorded at runtime are now serialized to a versioned,
  git-committed JSON artifact (`graph.governance_artifact`, default
  `docs/ai/state/governance.json`). This makes agent-generated knowledge the
  durable *system of record*; the DuckDB graph becomes a derived index that
  `scaffold index` rebuilds from the artifact plus code. Commit the artifact to
  share findings/sessions/backlog with teammates and to survive cache loss.
  Writes are atomic and emitted in a stable order to minimize git churn.
- New `graph.governance_artifact` config field.
- **Durable/ephemeral storage**: `graph.db_path` now supports
  `${ENV}`/`$VAR` and `~` expansion, and an `AGENTSCAFFOLD_DB_PATH` environment
  variable overrides it entirely -- so one committed `scaffold.yaml` can point
  the cache at a mounted volume on a persistent box and a scratch path on an
  ephemeral devbox. On a fresh/empty cache, `scaffold index` reports when it
  rebuilds governance from the committed artifact (`restored_from_artifact`),
  so an ephemeral devbox reconstructs the full graph from git alone.

## [0.6.0] - 2026-06-14

Trust & Safety Hardening batch.

### Added
- **Schema-migration export safety**: when the graph schema version
  changes, `scaffold index` now preserves governance (review findings, backlog
  items, sessions, and their edges) instead of silently wiping it. It exports to
  `.scaffold/graph_export_v{old}.json` before the rebuild and re-imports the
  schema-compatible data afterward (per-table column-intersection check;
  incompatible data is kept in the export file and reported rather than dropped).
  The migration is **fail-closed**: if the export step fails, the rebuild is
  aborted and the existing graph is left intact, so knowledge is never lost.
- **`scaffold index --force-rebuild`**: opt-in escape hatch that rebuilds anyway
  when an export error is unrecoverable. This permanently discards the preserved
  governance and is never the default.
- **`scaffold graph prune`**: selectively prune old governance
  (resolved findings, archived backlog items, and sessions past an age cutoff).
  Status-aware and **dry-run by default**; requires `--apply` to delete.
- **Retrieval degradation contract**: a capability oracle reports
  retrieval status (`available` / `degraded` / `unavailable`) plus the effective
  vs requested search mode. MCP tool `meta` and `scaffold graph search` now
  surface when semantic search has degraded to keyword (e.g. embeddings missing
  or `sentence-transformers` not installed) instead of failing silently.
- **Backend connection diagnostics**: a clearer `GraphLockError` with
  bounded retry/backoff on DuckDB lock contention, and explicit logging when the
  `duckpgq` / `vss` extensions fail to install or load. The MCP server now
  returns a clean `graph_locked` error instead of crashing when the graph file
  is held by another process. README and user guide document the single-writer
  model for teams.

### Changed
- **Single source of truth for the graph schema**: edges are defined
  once in `EDGE_DEFS`; the property-graph DDL, edge/node table-name lists, and
  the clear/governance helpers are all derived from it, eliminating schema drift
  between definitions. No on-disk schema change -- `SCHEMA_VERSION` remains 7.
- Removed the unused `rank-bm25` dependency from the `[search]` extra.

## [0.5.0] - 2026-06-12

### Added
- `scaffold init` now generates the complete platform rule set on a fresh init
  (previously it only wrote the static `AGENTS.md` and `.cursor/rules.md`).
  A fresh init now also emits `.cursor/rules/agentscaffold.md` (the MCP routing +
  graph trust-discipline policy, including the context-blindness
  mitigations), `.cursor/mcp.json`, `CLAUDE.md`, per-reviewer subagent files,
  `.windsurfrules`, and lifecycle hooks. Generation is gated on a fresh init
  (when `scaffold.yaml` is first created) so re-running `scaffold init` stays
  idempotent and never clobbers hand-edited rules.
- Generated `AGENTS.md` template gains three generalizable governance rules:
  a worked "When NOT to fix F841" linter example, a "verify integration points
  early" execution rule, and a smoke-test "Plan Template Addition" checklist for
  plans that cross integration boundaries.

### Fixed
- `scaffold agents generate-all` now writes `.cursor/rules/agentscaffold.md` in
  parity with `scaffold agents cursor`. Previously the MCP routing / graph
  trust-discipline doc was only produced by `scaffold agents cursor`, so
  `generate-all` left Cursor without the routing policy.
- `scaffold agents generate-all` now writes `.windsurfrules` (previously it only
  wrote Windsurf agent stubs and hooks, never the main rules file).
- `generate-all` no longer depends on the current working directory: `CLAUDE.md`
  and `.windsurfrules` generation now use the project config passed to
  `run_agents_generate_all_platforms` instead of re-discovering `scaffold.yaml`
  via `find_config()`. This previously caused `scaffold init <dir>` (run from a
  different cwd) to abort rule generation after `AGENTS.md`.
- README "what init creates" list corrected to match actual output.

## [0.4.1] - 2026-06-12

### Fixed
- README documentation links now use absolute GitHub URLs instead of relative paths,
  so they resolve correctly on the PyPI project page (relative links rendered dead on
  PyPI because they resolved against pypi.org rather than the repository).

## [0.4.0] - 2026-06-12

### Added
- **Cursor native hooks** (`scaffold agents hooks --platform cursor`): generates
  `.cursor/hooks.json` plus an `afterFileEdit` wrapper that keeps the knowledge graph
  fresh by running `scaffold index --incremental`. The wrapper is non-blocking and
  single-flight with a coalescing debounce, so rapid multi-file edits never stack and
  Cursor is never blocked.
- **Config-reference indexing**: a new `CONFIG_REFERENCES` graph edge links
  config files (YAML/JSON/TOML) to the code they wire dynamically. References are
  extracted only under an allowlist of keys (`class`, `_target_`, `type`, ...) and
  resolved to files/classes (confidence 0.9 for file+symbol, 0.7 for file-only). Config
  consumers now appear in `scaffold_impact` and `scaffold_context`, closing part of the
  config-driven-dispatch blind spot (e.g. editing a strategy class now shows
  `strategy_registry.yaml` as a dependent).
- **Graph coverage signaling**: `scaffold_orient` reports repository parse
  coverage; `scaffold_impact` / `scaffold_context` attach a coverage caveat when a target
  is in an unparsed language or returns no results, so absence of edges is not mistaken
  for absence of relationships. Generated agent rules include a "graph trust discipline"
  section.
- **Edge-confidence surfacing**: heuristic (low-confidence) call edges are
  annotated in tool markdown and counted (`heuristic_caller_count`), distinguishing
  guessed dispatch edges from resolved ones. `scaffold validate --check coverage` returns
  an on-demand coverage audit.
- **ReviewFinding ingestion**: `[CATEGORY]` markers in plan text are
  parsed into `ReviewFinding` nodes during governance indexing (widened matcher, severity
  support), with findings linked to the files they reference.
- **Incremental governance freshness gate**: governance documents are
  fingerprinted so a code-only edit skips the governance reingest while a doc edit forces
  a refresh.

### Changed
- **Default graph path is now `.scaffold/graph.duckdb`** (was `.scaffold/graph.db`) to
  reflect the DuckDB + DuckPGQ backend. Existing `.scaffold/graph.db` files can be deleted;
  `scaffold index` rebuilds the graph (it is a derived cache).
- **KuzuDB backend fully removed.** DuckDB + DuckPGQ is the only supported backend;
  `open_graph()` rejects any other `graph.backend` value.
- Graph schema bumped to version 7 (new `CONFIG_REFERENCES` edge). The graph rebuilds
  automatically on first run after upgrade.
- `scaffold import --format claude` now reports clearly that Claude import is not yet
  supported instead of writing a placeholder file that looked like a successful import.

### Fixed
- Graph integrity and agent-facing rendering: query alias prefixes are stripped
  from tool output and relationships render as readable markdown.
- `__version__` was stale (`0.2.4`) and out of sync with the packaged version; both are now
  `0.4.0`.
- Documentation corrected across README, getting-started, user-guide, platform-integration,
  and ci-integration to reference the DuckPGQ graph at `.scaffold/graph.duckdb`.

## [0.3.1] - prior

Baseline prior to this changelog. See git history for details.
