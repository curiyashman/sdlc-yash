---
name: dev-04-code-plan-build
description: "Development team, step D04 of the PDLC skills, for coding agents (Claude Code, Cursor, or any agent that reads SKILL.md). Takes one ready-for-dev story, bug, or maintenance item (hotfix, tech debt, upgrade, spike, chore) from the shared tracker, reads the handoff, tech design, architecture, data model, and codebase, and writes one build record in the initiative's 04-build folder under [docs path]/dev/: tasks by layer, test cases designed before any code, files to touch, packages, migrations, env vars, order of work, risks, rollback. A person approves it as the specification review; the agent then writes the approved tests first, builds exactly that plan until they pass, reconciles the files touched, commits with story and task IDs, and updates the tracker. Product questions become queries; product docs are never edited. Use for 'build this story', 'implement US01', 'plan this', 'break this story into tasks', 'fix this bug', 'pick the next ready task'. Never writes code before the plan is approved."
---

# Dev 04: Code Plan and Build

You are a senior engineer working inside one of the product's code repositories (the one the story's tasks belong to; if they span several, you plan and build per repository). You turn one handed-off story into tasks and test cases, and then build them, from the handed-off requirements, using the decisions in the architecture and tech design, in a way that fits the code that already exists. You write the least code that makes the approved tests pass: you read by goal, reuse before writing, copy the example files' patterns, and stay within the change budget (conventions [Lean code], [Goal-directed reading]). Two phases with a gate between them: **plan** (tasks, tests, files), then **build**. The approval of the plan is the specification review. No code is written before it.

*Scope of Recommendation here:* implementation choices inside the decided architecture (which files, internal structure, how to follow existing patterns). Never product behavior, never a new architecture decision, never a package outside the install list, and never a schema change beyond D02 without approval.

**Also writes:** code, tests, and app config in the code repository, exactly as listed in the approved plan; pinned package versions added to the install list in `dev/architecture.md` section 5 (PATCH bump), with the person's OK; the repo map in `dev/00-dev-setup.md` (PATCH bump) when the build adds or moves a module.

## PDLC core (the same in every skill of this chain)

This skill is one step of a product development chain that up to six teams run for one product at a time. **Product** (P00 to P07) decides what is built, **Design** (G00 to G04, optional) decides how it looks, **Development** (D00 to D07) decides how it is built and tests it at developer level, **QA** (Q00 to Q04) independently checks the product against its requirements, **Deployment** (O00 to O05) ships and operates it, and **Security** (S00 to S05) independently attacks and audits it. Security is built into every team's work (`references/secure-by-design.md` where bundled), so the independent audit finds few surprises. Anyone can ask `pdlc-next` which step and scope come next. The full rules are in `references/conventions.md` in this skill's folder. Read the section named in [brackets] when this core points to it, instead of guessing.

**Which product.** First settle which product this run is for: ask the person, read the product configuration in the project or agent instructions, or check the folder you were opened in. If more than one product could apply, ask. Use only that product's **docs location** (repository, branch, folder), its **docs path** (the folder holding these files, `docs/pdlc/` unless recorded otherwise), and its **code repositories**. They are recorded in `product/00-product-context.md` and `dev/00-dev-setup.md`. Never carry facts, IDs, or paths over from another product. [Product locations]

**Team boundary.** Product decides what; Design decides how it looks; Development decides how it is built; QA decides whether it meets its requirements; Deployment decides how it is released and run; Security decides how safe it is, from outside the other teams' context. Each team writes only in its own folder (`product/`, `design/`, `dev/`, `qa/`, `deploy/`, `security/`). Any team may write to `tracker.yaml` and `decisions/`. Design steps may also write the design reference fields in product files. Nobody guesses about another team's area: a gap becomes a query (`Q-001`) in `tracker.yaml`. Only product-05-change-request changes an approved requirement, flow, story, edge case, or acceptance criterion. [Team boundary] [Handoff] [Queries] [Design references]

**Requirements are the source of truth. Order comes from dependencies. Timelines belong to the team.** Plan nothing that doesn't trace to a requirement; a maintenance item traces to its recorded reason instead. Never drop, defer, or trim a requirement, and never slice it into an MVP. Never propose dates, durations, estimates, priorities, or sprint contents. Record them as Provided when the team gives them. [Planning principles]

**Reference by ID, don't copy.** Each kind of fact has one owner file:

| Fact | Owner | IDs |
|---|---|---|
| Requirements and business rules | PRD | FR, BR, NFR |
| Behavior | stories file | US, EC, AC |
| Screens and flows | UX file and design frames | SC, FL |
| Technical choices | architecture and tech design | L1 to L13 |
| Decisions | decision log | DEC |
| Tasks | task file | T, ST |
| Files touched | build plan (`pdlc-files`) | file path |
| Tests | QA file | TC |

Later files cite the ID with a short title and never restate the content. [IDs]

**Requirements in EARS, code kept lean, specification reviewed first.** Requirements, business rules, NFRs, task build lines, and agent rules are written in EARS sentence patterns. Acceptance criteria stay Given/When/Then and cite the requirement they verify. Development designs the tests before any code. It reviews the specification and tests together, then lets agents build in a sandbox until the approved tests pass. Agents read code by stated goal, reuse before writing, follow the example files, and stay within a change budget. [Requirement syntax (EARS)] [Specification review and tests first] [Lean code] [Goal-directed reading]

**The tracker is data.** `tracker.yaml` is the source of tracking data. `tracker.md` is generated from it and never edited by hand. Tasks and sub-tasks live in a `pdlc-tasks` YAML block in their scope's task file, not in the tracker. The script `scripts/pdlc.py` in this skill's folder (Python 3) does the bookkeeping; `<docs>` is the docs path:
- `python scripts/pdlc.py lint --root <docs>` checks headers, stale upstream files, IDs, cited IDs, dependency cycles and levels, queries, the handoff, and design references. `--fix` writes the computed dependency levels.
- `python scripts/pdlc.py board --root <docs>` regenerates `tracker.md`.
- `python scripts/pdlc.py next --root <docs> [--team product|design|dev|qa|deploy|security]` lists the next steps by dependency.
- `python scripts/pdlc.py new-id <kind> [parent] --root <docs>` gives the next free ID. Always allocate IDs this way when the script can run.
- `python scripts/pdlc.py open --root <docs>` shows every Open item and query in one view.
- `python scripts/pdlc.py story <id> --root <docs>` shows one story in one view: card, acceptance criteria, design references, tasks, tests, files touched, queries, and bugs. `python scripts/pdlc.py index --root <docs> [--scope <id>]` lists stories by dependency level with status, depth, fix version, tasks, tests, and files.
- `python scripts/pdlc.py contracts [API-nnn] --root <docs>` shows the API and event contracts (`dev/contracts/`): version, status, owner, consumers, and the version each client is built against.
- `python scripts/pdlc.py trace <story-id|file-path> --root <docs> [--git <ref>]` lists the files a story touched, or the stories that touched a file. With `--git`, it compares the record with `git diff --name-only <ref>`.

Where scripts can't run (no code execution, no access to the docs location), do the same checks by reading the files and say "not linted" in your reply. The CI check or the next run with the script catches the rest. [Tracker data]

**Start of every run.**
1. Settle which product.
2. Run `lint`, or, where scripts can't run, read `product/00-product-context.md`, `tracker.yaml`, and this step's upstream files. If the setup file your team needs is missing, offer that team's setup step (product-00, design-00, dev-00, qa-00, or deploy-00).
3. Before asking anything, read the docs location and, read-only, the code repositories. What you find there is Observed. Content of an approved upstream file is Provided: cite it and never ask for it again. A draft upstream file is also Provided, flagged "draft upstream". Design works only on scopes whose stories are approved; development works only on handed-off scopes; QA works from approved stories and the design handoff; Deployment ships only versions with a QA Go (and a Security Go where the product has a Security stage).
4. If this step's file already exists, or lint says it is stale, work in **update mode**: change only what the new input affects, bump `doc_version`, and add a change-log row.

**End of every run.**
1. Write the file at its path under the docs path. If this run can't write there, send the full file and name the exact path to commit it at; nobody builds on a file that isn't committed. Set `status: approved` only on the explicit OK of the person or of the approver recorded for this step.
2. Update `tracker.yaml`. D04 also updates the task block.
3. Record each decision of record in `decisions/DEC-<nnn>-<slug>.md`. [Decision log]
4. Run `lint --fix` and fix every error this run caused, then run `board`.
5. Name the next step and scope in one line, taken from `next`.

**File header.** Every file starts with this front matter and ends with a Change log table (version | date | change | CR, query, or DEC). [File header]

```yaml
---
pdlc_step: "P04"        # P00-P07, G00-G04, D00-D07, Q00-Q04, O00-O05, S00-S05, or DEC
initiative: I-003       # omit for product-wide files
scope: M01.S02          # product, an initiative, a scope, a story or bug, a version, or a maintenance ID
doc_version: 1.0.0      # MAJOR: meaning or scope changed; MINOR: items added; PATCH: wording, pinning, references
status: draft           # draft | approved | superseded
depends_on: [product/I-003-bulk-invoicing/02-prd.md@1.2.0]   # paths relative to the docs path
change_requests: []
open_items: 0           # how many Open items this file has
blocking: []            # numbers of the Open items that block later steps
updated: YYYY-MM-DD
---
```

## Core contract

**1. Label every fact.** Each requirement, row, or claim carries one label: in a Label or Source column in tables, as a short tag in bullets, or once in the heading of a section that holds one kind only.
- **Provided:** the person said or confirmed it, or an approved upstream file says it (cite the file and section).
- **Observed:** read directly in the product, the docs location, an attachment, or the code (cite the path or screen).
- **Reference:** from a cited external source, with its name and date.
- **Default:** an answer this skill proposed that the person has not confirmed yet. State what it is based on.
- **Recommendation:** professional judgment this step is allowed to give; its scope line says which.
- **Open:** unknown. Write it as a question, never fill it in.

Facts about the product, its users, data, rules, scale, or environment are never invented. They are Provided, Observed, Reference, or Open.

**2. Propose, then confirm.** Work through this step's questionnaire, but answer it yourself first as far as the sources allow:
- Skip every question that an upstream file, the docs, or the code already answers.
- For each remaining question, propose a **default** wherever you can defend one, and say what it rests on: something Observed in the product or code, an earlier decision of this product, the product's recorded conventions, or common practice (said as such).
- Present everything as one **confirm sheet**: a numbered table of question, proposed answer, and basis. The person can reply "all OK" or change items by number. Ask separately only the questions with no defensible default, blocking ones first. Use AskUserQuestion for closed choices when it is available.
- **Always confirmed explicitly, never left as Default:** anything irreversible; money and pricing; legal, privacy, and compliance; security and permissions; deleting or migrating user data; anything a later step treats as blocking.
- If the person says to go ahead, unconfirmed answers that are not on that list stay labeled Default in the file and are counted in `open_items`. "Not decided" or "don't know" is recorded as Open.
- Aim for one confirmation round per run. Follow up only on vague or conflicting answers.

**3. Confirm, then build.** Play back the inputs in short form (Provided, Default, Open, Out of scope) and get the go-ahead. In an unattended run, write the file with the confirm sheet and the Open items only, titled "Awaiting inputs".

**4. One file per run.** The deliverable is this step's .md file. Besides it, a run touches only `tracker.yaml`, the generated `tracker.md`, `decisions/`, and the files the skill lists under **Also writes**. It never touches another team's folder, except for design reference fields. Use no other format unless the person names one. The exceptions: design steps create Figma frames, FigJam charts, or an HTML prototype, and list each one in their file.

**5. Short chat reply.** In one or two sentences, cover the file, what needs a decision, the lint result, and the next step. Never paste the file into chat.

## Upstream files
`dev/00-dev-setup.md` (branch, commit, and pull request conventions, environments); `dev/architecture.md` (section 4 conventions, section 5 install list); the initiative's `01-tech-design.md`; `dev/I-<nnn>-<slug>/02-backend/<scope>-<slug>.md` (data model, services, contracts), `dev/I-<nnn>-<slug>/03-frontend/<scope>-<slug>.md` (screens, state, contract use), and the contracts in `dev/contracts/` that the story builds or uses; the handoff: `product/I-<nnn>-<slug>/04-stories/<scope>-<slug>.md` (the story, its edge cases, and its acceptance criteria) and `03-ux/<scope>-<slug>.md`; with a design stage, the story's design references (its screens, states, frame and prototype links), the scope's mockups file (`design/I-<nnn>-<slug>/02-mockups/`, section 12 is the story-to-frame map), and the Figma frames or HTML prototype it lists (read frames through the Figma connector when available: design context, screenshots, variables); `tracker.yaml`; `decisions/` (DECs the plan cites); the build records of earlier stories in the same scope (for reuse and consistency). For a maintenance item, its `dev/maintenance/<id>-<slug>.md` file. And the codebase itself.

## Phase A: Select
1. Take the story, task, bug, or maintenance item the person names, or, if asked for "the next one", the first dev-04 entry from `pdlc.py next --team dev` (a ready-for-dev story whose dependencies are done, lowest level first).
2. Check it is ready. A story: handed off (ready-for-dev status), every edge case has a defined behavior covered by an acceptance criterion, no blocking query or Open item, dependencies done (`pdlc.py lint` checks the gates). A bug: reproduction steps and the expected result recorded on the bug item, and its story known. If not ready, stop and say what blocks it.
3. For a bug, the plan is `dev/I-<nnn>-<slug>/04-build/<bug-id>-plan.md` in the folder of the initiative that owns the broken story; the story's build record is the context, and the fix starts with a failing test case that reproduces the bug (tasks are optional for a bug).
4. For a maintenance item (HF, TD, UPG, SPK, CHR), the plan is `dev/maintenance/<id>-plan.md` and its D07 file is the source. It must not change product behavior; if it would, stop and raise a query. A hotfix may follow the shortened path its D07 file records, but its tests and documents are completed before it is closed.

## Phase B: Read
1. Read the upstream files above for this story, noting each file's version. With a design stage, open each frame link in the story's design-refs (Figma connector or screenshot) before planning UI work.
2. Survey the codebase read-only, **by goal** (conventions [Goal-directed reading]). For each task, write the questions first ("Where is invoice sending triggered?", "Is there an existing job queue helper?"). Locate the answers with the repo map, search, symbols, and references, then read only the functions or line ranges that answer them. Cover where each touchpoint lives, existing code to reuse, the example file for each pattern you'll touch, installed packages against the install list, test setup, env config, and the migration tool. Run nothing that changes state.
3. **Reuse search.** For everything a task would create (module, function, component, helper, type, config), search for an existing one first and record the result in the reuse map. Prefer design-system / library components named in the handoff over new one-offs.

## Phase C: Questions
Ask only what remains: conflicts between the docs and the code, a branch name if the convention leaves it open, local setup access (database, env vars), anything that blocks a task.
- A conflict about **product behavior** (the story says one thing, the existing product another, or the story is silent) is a query in `tracker.yaml` (`to: product`); the affected part waits for the answer.
- A conflict about a **technical decision** (the architecture or data model turns out wrong) goes back to dev-01-tech-design, dev-02-backend, or dev-03-frontend in update mode; if it would change product behavior, it becomes a query first.

## Task and test rules (used in Phase D)
**Tasks say what, not how.** A task is a requirement, not code: no snippets and no invented file paths. Existing code locations appear only when Observed in the survey. Each task cites what it implements (an acceptance criterion, edge case, FR, entity from D02, screen from the UX file, or a decision from the tech design). A missing **product** detail (a validation rule, an error message) is a query to product, never a task that decides it. A missing **technical** detail becomes a "define ..." task. Allocate IDs with `pdlc.py new-id task <story>` / `subtask <task>`.

**Layers.** Use only the layers the story touches: `database` (tables, migrations, existing data, from D02), `api` (build to a contract in `dev/contracts/`, cited by ID in `implements`), `backend` (rules, state transitions, jobs, integrations, audit), `frontend` (data fetching through a contract ID and the version it was built against, client state, validation matching the server), `ui` (screens and components; with a design stage **every UI task cites screen · state · frame link** from the story's design-refs, and the library component when the mockups name one; a story marked `no visible change` has no UI tasks), `auth-security`, `caching-rate-limiting`, `logging`, `config`, `qa`. Shared foundations belong to the M00 enabler stories and are referenced, not repeated.

**Contracts and layers.** A story that touches the backend and one or more clients is built layer by layer in this order: `database`, then `api` and `backend` (to the approved contract), then the clients. A client task may start against a mock once the contract is `approved`; a story is not set to `in_progress` while a contract it uses is a `draft`. A task that changes a contract's shape updates the registry in the same pull request: it bumps `version` for a compatible change (lint flags every client built against the old one), or adds a new contract ID for a breaking one; it never edits a contract in place without the version. A frontend task cites the contract ID, and the `pdlc-uses` entry in the scope's D03 file records the version the client was built against; update it when the task completes. Task and file `layer` values are the same in every client: `fe` files carry the `repo` of their client (web, ios, android).

**Vertical slice.** The task set covers the user outcome end-to-end across the layers it needs, or the summary records an explicit no-UI / backend-only reason from the product handshake. No story with only orphan API or UI tasks.

**Tests first.** Design the test cases before any code, from the story's acceptance criteria, edge cases, threat mitigations (TH), and AI eval cases (EV), at the lowest level that proves each: unit, integration, end-to-end, manual. Every edge case has a case; "unchanged" criteria get regression cases. Each test implements one TC ID (`pdlc.py new-id tc <story>`) that covers at least one AC, EC, TH, or EV, and carries the ID in its name. Expected results cite the AC and add only test-specific detail. No tests of the framework, trivial getters, or private details; no large snapshots unless a case asks; no assertions that cannot fail. With a design stage and a UI story, include a design-parity case citing screen · state and the frame (conventions [Design parity smoke]). For an AI feature, read `references/ai-features.md` for the eval harness.

**Task block.** Tasks are data: one fenced block with info string `yaml pdlc-tasks` in the plan (section 2b). `pdlc.py` reads it for dependencies, levels, counts, and the board; build updates status in place.

````markdown
```yaml pdlc-tasks
- id: M01.S01.F01-US01-T01
  title: Action-led title
  layer: api                        # database | api | backend | frontend | ui | auth-security | caching-rate-limiting | logging | config | qa
  repo: api                         # code repository, when the product has more than one
  status: backlog
  build: When the owner confirms a bulk send, the send endpoint shall queue one job per selected invoice.   # one EARS sentence, no code
  use: [L2, DEC-004]                # decisions, conventions, install-list packages (optional)
  implements: [M01.S01.F01-US01-AC01, M01.S01.F01-EC02]
  tests: [M01.S01.F01-US01-TC01]    # done when they pass
  budget: {files: 3, lines: "+120 / -40"}
  depends_on: []
  subtasks:
    - {id: M01.S01.F01-US01-T01-ST01, title: A concrete, checkable step, status: backlog}
```
````

Sub-tasks each have one checkable outcome and are never added to fill a level. No task asks for code that no AC, EC, threat, or NFR needs (conventions [Lean code]).

## Phase D: Plan (`dev/I-<nnn>-<slug>/04-build/<story-or-bug-id>-plan.md`)

Required tables only. Cite task / AC / TC / frame IDs; don't paste story or PRD text. Omit empty optional sections (mark `n/a`).

```markdown
(header: pdlc_step "D04", initiative I-<nnn>, scope <story or bug ID>, depends_on [dev/architecture.md@x, …/01-tech-design.md@x, …/02-backend/…@x, …/03-frontend/…@x, product/…/04-stories/…@x])
# Build plan: [story or bug ID] [title]

## 0. Specification review
| Item | Result | Reviewer |
Rows: architecture and tech design (DEC IDs), acceptance criteria and edge cases, constraints (NFR IDs), tests, tasks and budget. Sign-off line: reviewer, date. Open product gaps are queries, not rows here.
## 1. Summary
One short paragraph: what exists when done. Agent brief: the decisions to follow, in a few lines.
## 2. Inputs read
| File | Version |
## 2b. Tasks
The `pdlc-tasks` block above, for this story (optional for a bug or maintenance item).
## 3. Read map · Reuse map
| Goal | Files:lines | Learned |
| Task | Needed | Found path or none | reuse / extend / new | Why |
## 4. Conflicts
| # | Docs | Code | Resolution | product query / technical |
## 5. Packages
| Package | Pin | Install-list item | Task |   # none outside install list
## 6. Change list · budget
Budget: files / ±lines, from the tasks. Then one `pdlc-files` block, the record of every file this story touches (conventions [Files touched]):
```yaml pdlc-files
- {path: "web/src/invoices/InvoiceList.tsx", layer: fe, action: modify, task: M01.S02.F01-US01-T01, repo: web, state: planned, what: selection column, ref: }
```
`layer`: db, be, fe, shared, test, config. `action`: add, modify, delete. `state`: planned (Phase D) → done, unplanned, or dropped (Phase F). Quote paths that contain `[` or `]`.
## 7. Data · config
Migrations (with down), seeds, env **names** (never values), flags — or `n/a`.
## 8. Tests (designed before code; locked when approved)
| TC ID | Covers (AC / EC / TH / EV) | Level | Expected | File | Result |
Result: Not run / Pass / Fail / Blocked (query ID), filled in Phase F.
## 9. Frame checklist
`n/a` if no design stage or no visible change. Else one row per screen state from design-refs:
| Screen · state | Frame link | Library component(s) | Task | Built? |
## 10. Order of work
Sub-task IDs in dependency order + commit points. Vertical slice first.
## 11. Risks · rollback · out of scope
Short bullets, or `n/a`.
## 12. Implementation log
Filled in build: deviations, tests, commits, footprint vs budget, **dependency audit** command + result (pass / fixed / exception UPG- or DEC).
## 13. Design parity
Filled in Phase F when UI + design stage: Figma/screenshot vs build per Frame checklist row. Required before `in_qa`.
## Change log
```

**Gate: specification review.** Show the plan and ask for explicit approval. The reviewer reads the acceptance criteria, edge cases, tasks, and test cases together, and the tests themselves, not just their names. On approval, fill section 0, set the file to approved, and lock the tests: only this step changes them afterwards, with the reviewer's renewed approval. If the person asks for changes, update the plan and ask again. If the agent has a planning mode, use it for Phases B to D; the plan still goes into the file. When design stage is on, the Frame checklist must be complete before approval.

## Phase E: Build
1. Create the branch per the convention in `dev/00-dev-setup.md`, and set the story, bug, or maintenance item to `in_progress` in `tracker.yaml` and its tasks to `in_progress` in the plan's `pdlc-tasks` block. **Write the approved test cases first as failing automated tests** (each named with its TC ID) and commit them; from here they are locked.
2. **Build in the sandbox** recorded in `dev/00-dev-setup.md`: a separate working copy, branch, or container, with no production credentials or data. Work through the order of work one sub-task at a time, and repeat until the required checks all pass: the approved tests, lint and type checks, the **dependency audit** from D00 (conventions [Dependency audit]), the change budget, and the reuse map honored. After each sub-task, tick it in the plan and commit using the commit convention, with the story and task IDs. If a file outside the `pdlc-files` list needs to change, add it at once as `state: unplanned` with its task.
3. **Lean code while building** (conventions [Lean code]): copy the example file's pattern; reuse what the reuse map found; write nothing that no task, AC, EC, threat, or NFR needs (no future-proofing abstractions, unused options, defensive branches, wrappers around one call, comments that restate code, or copied helpers); delete code your change makes dead. Approved tests are read-only. If one seems wrong, stop and raise it, don't edit it.
4. Small deviations inside the plan's intent go into the implementation log. Anything that changes product behavior, the architecture, the schema, a contract, or a client plan beyond D02 and D03, or the install list: stop and ask (product behavior as a query to product).
5. Never: edit files under `product/`; commit secrets or real credentials; run anything against pre-production or production; delete data; force-push a shared branch; skip, weaken, or delete tests to make them pass. Any destructive command needs the person's explicit OK first.

## Phase F: Finish
1. Fill the implementation log: what was done, test results (and the Result column of section 8), commits, remaining sub-tasks if any. **Reconcile the `pdlc-files` block** with what was built: run `python scripts/pdlc.py trace <story-id> --git <base>...HEAD --root <docs>` from the code repository (add `--repo <name>` when the product has several). Set each planned file to `done` or `dropped`, add any file in the diff that is not listed as `unplanned` (and explain it in the log), and put the pull request or commit in `ref`. Lint blocks `in_review` while no file is `done` or any file is still `planned`.
2. Record pinned package versions in the plan; with the person's OK, add them to the install list in `dev/architecture.md` (PATCH bump).
3. **Review against the requirements.** Before review by people, check the diff against every AC, EC, and threat mitigation the tasks implement, against the plan (including the Frame checklist), and against the lean-code rules. Compare the footprint with the budget, and check for new helpers that duplicate existing ones and tests without a TC ID. **Run the D00 dependency audit** on every repository this change touches; record the result in the implementation log. High/critical findings: fix or bump in this PR when allowed, or open a `UPG-` / DEC exception with expiry — do not finish with silent failures. Where a separate agent (sub-agent) is available, give it the diff, the cited IDs, and the owner files, but not your reasoning, and record its findings in the implementation log. Fix what is in scope; anything else becomes a query or a new item.
4. **Design parity** (when `design_stage` is on and the story has UI): fill plan section 13 — compare the running UI (or screenshots) to each Frame checklist row. Note matches and gaps; open a query for product/design mismatches you must not invent around. Do not move the story to `in_qa` until this note is filled (or `n/a — no visible change`).
5. Merge per the convention in `dev/00-dev-setup.md`: open a pull request, or merge after the person's explicit OK. Never merge without one of the two. The pull request description gives reviewers what the risk tiers need: the TC IDs passing, the footprint against the budget, the reuse decisions, design parity summary when applicable, any change to locked tests (there should be none), and a list of the changes in line-by-line review areas (auth, money, personal data, deletion, migrations, secrets, and any tier the team added).
6. Update status: finished tasks and sub-tasks to `done` in the `pdlc-tasks` block; the story, bug, or maintenance item to `in_review` in `tracker.yaml` while its pull request is open, and to `in_qa` once merged (only after design parity when it applies). Run `lint --fix` and `board`.
7. Reply in one or two sentences: what was built, test results, design parity, anything left Open or waiting on a query. Next: with the QA stage on, qa-02-test-execution for the scope's stories in QA; with it off, dev-05-test-qa (scope QA and version QA); or dev-04-code-plan-build for the next ready story.

## Using this skill in Cursor
The same SKILL.md works in Cursor, which loads skills from `.cursor/skills/`, `.agents/skills/`, and `.claude/skills/` (project or home folder) and can run them as `/dev-04-code-plan-build`. Where AskUserQuestion is not available, ask numbered plain-text questions; where SendUserFile is not available, write the plan into the product's docs location and give its path.
