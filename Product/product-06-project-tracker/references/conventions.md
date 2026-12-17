# PDLC conventions (reference for every skill of the chain)

This file holds the full rules that the PDLC core in each SKILL.md summarizes. Read the section you need; you don't need to read it all on every run.

## Steps

| Team | Step | Skill | Works on | Writes (under the docs path) |
|---|---|---|---|---|
| Any | – | pdlc-next | product | nothing; regenerates `tracker.md` and answers "what next", "where are we", "what is open" |
| Product | P00 | product-00-product-context | product | `product/00-product-context.md`; creates `tracker.yaml` |
| Product | P02 | product-02-prd | one initiative | `product/I-<nnn>-<slug>/02-prd.md` (intake, approach, and requirements; section 0 holds the origin and feature inventory) |
| Product | P03 | product-03-ux-flows | one scope | `product/I-<nnn>-<slug>/03-ux/<scope>-<slug>.md`, `product/_sitemap.md` |
| Product | P04 | product-04-user-stories | one scope | `product/I-<nnn>-<slug>/04-stories/<scope>-<slug>.md` |
| Product | P05 | product-05-change-request | any time | `product/change-requests/CR-<nnn>-<slug>.md` |
| Product | P06 | product-06-project-tracker | any time | `tracker.yaml` (versions, sprints, statuses, queries, CRs), exports |
| Product | P07 | product-07-launch | one released version | `product/launch/<version>.md` |
| Design | G00 | design-00-design-setup | product | `design/00-design-setup.md` |
| Design | G01 | design-01-sitemap-flows | one initiative | `design/I-<nnn>-<slug>/01-sitemap-flows.md` + FigJam charts |
| Design | G02 | design-02-screen-mockups | one scope | `design/I-<nnn>-<slug>/02-mockups/<scope>-<slug>.md` + frames or HTML prototype; its review phase writes the story-to-frame map (section 12) and, on approval, is the design handoff |
| Design | G04 | design-04-design-system | product (optional) | `design/04-design-system.md` (audit and proposal), then `design/system/` (foundations, token sources, component and pattern specs) |
| Development | D00 | dev-00-dev-setup | product | `dev/00-dev-setup.md` |
| Development | D01 | dev-01-tech-design | baseline, then one initiative | `dev/architecture.md`; `dev/I-<nnn>-<slug>/01-tech-design.md` |
| Development | D02 | dev-02-backend | one handed-off scope | `dev/I-<nnn>-<slug>/02-backend/<scope>-<slug>.md` (data model, services, authorization, jobs), `dev/contracts/<domain>.md` (API and event contracts), `dev/_shared-entities.md` |
| Development | D03 | dev-03-frontend | one handed-off scope | `dev/I-<nnn>-<slug>/03-frontend/<scope>-<slug>.md` (clients, screens, components, state, contracts used) |
| Development | D04 | dev-04-code-plan-build | one story, bug, or maintenance item | `dev/I-<nnn>-<slug>/04-build/<id>-plan.md` (or `dev/maintenance/<id>-plan.md`): the build record with tasks (`pdlc-tasks`), tests designed first, the specification review, and files touched (`pdlc-files`); plus code |
| Development | D05 | dev-05-test-qa | scope QA or one version (only when the QA stage is off) | results in the build records, or `dev/releases/<version>-qa.md` |
| Development | D06 | dev-06-deploy | one version or event (when Deployment stage is off) | `dev/releases/<version-or-event>.md` |
| Development | D07 | dev-07-maintenance | one maintenance item | `dev/maintenance/<id>-<slug>.md` |
| QA | Q00 | qa-00-qa-setup | product (when QA stage is on) | `qa/00-qa-setup.md` |
| QA | Q01 | qa-01-test-plan | one scope | `qa/I-<nnn>-<slug>/01-test-plan/<scope>-<slug>.md` |
| QA | Q02 | qa-02-test-execution | one scope | `qa/I-<nnn>-<slug>/02-results/<scope>-<slug>.md` |
| QA | Q03 | qa-03-release-signoff | one version | `qa/releases/<version>-signoff.md` |
| QA | Q04 | qa-04-nonfunctional-testing | product, scope, or version | `qa/nfr/<slug>.md` |
| Deployment | O00 | deploy-00-deploy-setup | product (when Deployment stage is on) | `deploy/00-deploy-setup.md` |
| Deployment | O01 | deploy-01-environments | product | `deploy/01-environments.md` |
| Deployment | O02 | deploy-02-pipeline | product | `deploy/02-pipeline.md` |
| Deployment | O03 | deploy-03-release | one version | `deploy/releases/<version>.md` |
| Deployment | O04 | deploy-04-observability-sre | product | `deploy/04-observability-sre.md` |
| Deployment | O05 | deploy-05-incident-response | one incident or hotfix | `deploy/incidents/…` or a patch release file |
| Security | S00 | sec-00-engagement-scope | one engagement | `security/<engagement>/00-engagement.md` |
| Security | S01 | sec-01-attack-surface | one engagement | `security/<engagement>/01-attack-surface.md` |
| Security | S02 | sec-02-vulnerability-assessment | one engagement | `security/<engagement>/02-vulnerabilities.md` |
| Security | S03 | sec-03-privacy-compliance-audit | one engagement | `security/<engagement>/03-privacy-compliance.md` |
| Security | S04 | sec-04-audit-report-remediation | one engagement | `security/<engagement>/04-report.md` |
| Security | S05 | sec-05-retest-signoff | one engagement or version | `security/<engagement>/05-retest-signoff.md` |
| Any | DEC | (written by any step) | one decision | `decisions/DEC-<nnn>-<slug>.md` |

## Flow

- **Product:** P00 once. Then, per initiative, P02 (intake, approach, and PRD in one step). Then, per scope, P03 and P04.
- **Design** (when the product has a design stage): G00 once. G04 when a design system is needed (`config.design_system` not `none`): audit/proposal, then **foundation phase** (foundations, core atoms, page shells/templates) before story-level screens when the verdict is Create or Refine; Adopt may open the foundation gate immediately. Development builds approved G04 phases as M00 foundations. Then G01 per initiative, then G02 per scope (mockups, review, and handoff in one step; it waits on the foundation gate when that applies).
- **Development:** D00 and the D01 baseline once. Then D01 per initiative. Per handed-off scope:
  1. D02, the backend: data model, services, and the contracts every client will use; then D03, the frontend plan for each client, written against those contracts (a client may start against mocks once its contracts are `approved`). A scope with no backend or no client work marks `na` for that step.
  2. D04 per story, plan phase: the tasks, the developer-level test cases (unit, integration, contract; from acceptance criteria, edge cases, and threats), and the files to touch, in one build record. A person approves it as the specification review, which approves the design, criteria, constraints, and tests together.
  3. D04 per story, build phase: the approved tests are written first, then the agent builds in a sandbox until they pass, and reconciles the files touched.
  4. Stories then move to `in_qa`. With the QA stage on, independent QA (Q01–Q02) takes over. With it off, D05 records scope QA and version QA.
- **QA** (when `config.qa_stage: true`): Q00 once. Q01 may start once stories are approved (in parallel with build). Q02 runs when stories are `in_qa`. Q03 is the release Go / No-go in pre-production. Q04 covers non-functional work as needed.
- **Deployment** (when `config.deploy_stage: true`): O00 once, then O01 environments and O02 pipeline; O04 observability when environments exist. O03 runs releases. O05 handles incidents. When this stage is on, D06 is not used for release or incident work (except as a pointer to Deployment).
- **Security** (when `config.security_stage: true`): independent engagements S00–S05. Security does not read other teams' docs for findings. A Security Go (S05) is required before production promote when the stage is on.

**Ownership when stages are off (default for small teams):** developer tests and release Go stay in D05; environments, CI/CD, release, and incidents stay in D06. Turning a stage on moves that work to the matching team without rewriting history: new work follows the new path.

**Release order (Deployment and QA stages off):**
1. The team chooses a version's items, and P06 checks them against dependencies.
2. D06 deploys the version to pre-production.
3. D05 tests it there and issues Go / No-go.
4. D06 promotes it to production on a Go.
5. P07 prepares the launch kit for the released version.

**Release order (Deployment and QA stages on):**
1. P06 checks the version's items.
2. O03 deploys the version to pre-production (`status: staged`).
3. Q03 (and S05 when the Security stage is on) issues Go / No-go.
4. O03 promotes to production only after those Go verdicts and recorded approval.
5. P07 prepares the launch kit.

**Any time:**
- P05 handles change requests.
- P06 handles tracking.
- D07 handles maintenance items: hotfixes, tech debt, upgrades, spikes, and chores.
- O05 (or D06 when Deployment stage is off) handles incidents.
- pdlc-next answers "what next".

## Product locations

The skills name no repository. Every product has its own locations, and every run uses only those of the product it works on.
- **Docs location:** where this product's documentation lives, as a repository (or other store), a branch, and a folder. It can be a docs folder inside a code repository, a separate docs repository, or a path in a monorepo. The folder that holds the chain files is the **docs path**: `docs/pdlc/` unless `product/00-product-context.md` records another.
- **Code repositories:** zero or more per product (for example a web app, an API, a mobile app, infrastructure). They are recorded in `product/00-product-context.md` (name, link, what each holds) and detailed in `dev/00-dev-setup.md`. When a product has more than one, every task, plan, and QA item names the repository it belongs to.
- **Read first:** before asking, read what the docs location already says (existing specs, architecture notes, ADRs, READMEs, earlier chain files). Where it helps, also read the code repositories, read-only, to learn how the product works today. Facts found there are Observed: cite the path, and never ask for them again. Product and design steps read code only to understand current behavior; they never choose implementation.
- **Generated anywhere, kept in the docs location:**
  - A file may be generated anywhere (a laptop, a chat, a Claude project), but it must be committed to its path under the docs path.
  - `depends_on`, tracker sources, and cross-references always use paths relative to the docs path.
  - The other teams build nothing on a file that isn't committed. `pdlc.py` lists such files as "not committed".
- **One product at a time:** facts, IDs, paths, and files of one product are never used for another.

## Team boundary

Product decides what; Design decides how it looks; Development decides how it is built and tests it at developer level; QA decides whether the product meets its requirements independently; Deployment decides how it is released and run; Security decides how safe it is from outside the other teams' context. Each team writes only in its own folder (`product/`, `design/`, `dev/`, `qa/`, `deploy/`, `security/`). Any team may write to `tracker.yaml` and `decisions/`. Design steps may also write the design reference fields in product files. Nobody guesses about another team's area: a gap becomes a query (`Q-001`) in `tracker.yaml`. Only product-05-change-request changes an approved requirement, flow, story, edge case, or acceptance criterion.

**Stage flags** in `tracker.yaml` `config` (default off unless the matching setup file is approved):
| Flag | When true / values |
|---|---|
| `product_mode` | `greenfield` \| `brownfield` — set in P00; brownfield protects Live behavior with "unchanged" ACs |
| `design_stage` | Design team (G00–G04) is in the chain |
| `design_system` | `planned` \| `adopt` \| `refine` \| `create` \| `none` — G04 status; unset means no foundation gate (legacy) |
| `design_system_foundation` | `pending` \| `approved` — Phase 0 done (or Adopt with a fit library). Required before G02 when `design_system` is `planned`, `create`, or `refine` |
| `qa_stage` | Independent QA (Q00–Q04) owns system/E2E tests and release Go |
| `deploy_stage` | Deployment team (O00–O05) owns environments, pipelines, release, incidents |
| `security_stage` | Security engagements (S00–S05) run; production promote needs a Security Go |

**Design foundation gate.** When `design_system` is `planned`, `create`, or `refine`, story-level G02 (and lint of in-design / G02 work) requires `design_system_foundation: approved`. When `adopt` or `none`, the gate does not block G02. `pdlc.py lint` and `next` enforce this.

**Thin path (greenfield).** A new product may keep `design_stage` off and run P00 → P02 → P04 (UX n/a where there are no screens) → Dev until the first UI scope. When `design_stage` turns on, the design foundation gate applies. Brownfield products set `product_mode: brownfield` and always record what must not change.

**Upstream-ready (stories).** A story in `ready_for_dev`, `in_progress`, `in_review`, or `in_qa` may depend only on stories that are already handed off (`ready_for_dev` or later) or on map items that are `done` / `released`. Same-scope design (`in_design`) is not blocked by this rule. `pdlc.py lint` enforces it.

When a stage is off, Development keeps the overlapping work (D05 for product-level QA and release Go; D06 for deploy/incident). Skills on both sides must state this handoff; do not run both full paths for the same release.

## Team boundary (detail)

- **Product files** state problems, scope, requirements, business rules, flows, screens, stories, edge cases, and acceptance criteria. They never choose technology, architecture, schema, APIs, or implementation, unless a Provided constraint requires it.
- **Design files and frames** show the screens, states, and visual structure of what Product defined. They never add, drop, or change a feature, role, rule, flow, Product-provided copy, or acceptance criterion, and they never choose technology.
- **Development files** decide architecture, schema, tasks, code, developer-level tests, and (when Deployment stage is off) infrastructure and releases. They never change product behavior, scope, requirements, flows, edge-case behavior, or acceptance criteria.
- **QA files** decide independent system/E2E tests, regression, and release Go / No-go when the QA stage is on. They never invent expected results; unclear criteria become queries to Product.
- **Deployment files** decide environments, pipelines, release execution, observability, and incidents when the Deployment stage is on.
- **Security files** record independent engagements and findings. Security does not fix the system and does not derive findings from other teams' docs.
- **Where each team writes:** in its own folder (`product/`, `design/`, `dev/`, `qa/`, `deploy/`, `security/`). Any team may write to `tracker.yaml` and `decisions/`. The one bounded exception is the design reference fields in product files (see Design references). Product owns the structure of `tracker.yaml`: versions, queries, change requests, and statuses.

## Handoff

A scope is handed off when its stories carry the ready-for-dev status. How a scope gets there depends on whether the product has a design stage:

| Product | Scope | P04 approval moves stories to | Ready for dev when |
|---|---|---|---|
| No design stage | any | ready for dev | at P04 approval |
| Design stage¹ | no screens (P03 is n/a) | ready for dev | at P04 approval |
| Design stage¹ | has screens | in design | the scope's G02 mockups are reviewed and approved (the design handoff) |

¹ `design/00-design-setup.md` is approved, or `config.design_stage: true` is set in `tracker.yaml`.

**The handoff package:**
- the stories file
- the initiative's `02-prd.md`
- the scope's `03-ux` file
- with a design stage, the scope's `02-mockups` file (section 12 maps stories to frames) and the frames or prototype it lists

Development uses the versions pinned in the stories file's header and builds only from handed-off scopes.

## Queries

When design or development finds a gap, conflict, or ambiguity in what it was handed, it never fills it with a guess. It adds a query to `tracker.yaml`:

```yaml
queries:
  - id: Q-004              # pdlc.py new-id query
    question: Can a bulk send mix currencies?
    about: [M01.S02.F01-US02]
    raised_by: D01         # step that raised it
    to: product            # product | design | dev | qa | deploy | security
    blocking: true
    status: open           # open | answered | became_cr
    answer:                # file@version that answers it, or the CR ID
```

- **Blocking queries:** a blocking query moves the stories it is about to the blocked status. Answering it returns them to their previous status.
- **Who answers:** product answers by updating its own file in update mode (PATCH for wording, MINOR for added detail) and recording the answer. When the answer changes a requirement, it goes through a change request.
- **Where questions go:** content and behavior questions go to Product; questions about a frame go to Design; technical questions stay in Development.

## Change requests

Only product-05-change-request changes an approved requirement, flow, story, edge case, or acceptance criterion. Design and development raise a query when they think such a change is needed. Development changes its own technical decisions by re-running its own step in update mode, with the reason in the change log and a DEC entry. If that would change product behavior, it raises a query first.

## Design references

Whatever the design team creates for a product feature is written back to the product files that define it. That way a reader of a story finds its screens and prototype, and a reader of a frame finds its story. Design steps may add and update only these fields in product files, and nothing else:

1. **In each story of the stories file:** a block between `<!-- design-refs:start -->` and `<!-- design-refs:end -->`, with one line per screen the story cites, in this form:
   - Line: `Screen ID · states (AC IDs shown) -> frame or prototype link; prototype FLnn -> link · mockups file@version · draft | approved | stale`
   - A story with no visible change gets `no visible change (reason)`.
   - A story whose screen isn't designed yet gets `not yet designed`.
2. **In the UX file:** the Figma column of the screen inventory, and the link line under each flow chart.
3. **In `product/_sitemap.md`:** the Design column of the Screens table, and the link line under its chart.

**How writes are versioned:** each write is a PATCH bump of the product file with a change-log row "design references (G0x)". Status, approval, and content are unchanged. Product steps in update mode keep these fields exactly as they are.

**Stale references:** a reference is `stale` when its frame was deleted or renamed, or when the story or UX file it sits in changed by a MAJOR or MINOR version. The next G02 run refreshes it. `pdlc.py lint` reports stories that are handed off with missing, stale, or not-yet-designed references.

## Requirement syntax (EARS)

Functional requirements, business rules, non-functional requirements, task build lines, and the rules given to coding agents are written in the Easy Approach to Requirements Syntax (EARS). Each one is a single sentence in one of these patterns:

| Pattern | Form | Use for |
|---|---|---|
| Ubiquitous | The [system] shall [response]. | always true |
| Event-driven | When [trigger], the [system] shall [response]. | a response to an event |
| State-driven | While [state], the [system] shall [response]. | behavior during a state |
| Unwanted behavior | If [unwanted condition], then the [system] shall [response]. | errors, faults, abuse |
| Optional feature | Where [feature or plan is present], the [system] shall [response]. | plans, tiers, configuration |
| Complex | While [state], when [trigger], the [system] shall [response]. | combinations of the above |

- **The [system]** is the product, a named feature, or a named role's view of it. It is never a technology.
- **"shall"** is mandatory; **"shall not"** is a prohibition. Nothing else in the sentence is optional: no "should", "may", "etc.", or "as appropriate".
- **One response per requirement.** If a sentence needs "and" between two responses, split it into two IDs.
- **Measurable words only.** Replace "fast", "easy", and "secure" with what users or the business can check (a number Provided by the team, or Open).
- **Acceptance criteria are not EARS.** They stay in Given/When/Then form, because each one is a test scenario. Each criterion cites the requirement or rule it verifies, for example `AC02 (verifies M01.S02.F01-FR02)`.
- **Lint:** `pdlc.py lint` checks that every FR, BR, and NFR row in a PRD matches an EARS pattern.

## Specification review and tests first

Reviewing every line an agent writes doesn't scale. Development reviews the **specification and the tests** before any code, then lets the coding agent build in an isolated sandbox until the approved tests pass. Line-by-line review is kept for the code where it matters most.

1. **Tests first (D04, plan phase).** For a ready-for-dev story, D04 writes the test cases before any build: one or more per acceptance criterion, edge case, applicable threat mitigation (TH), and eval case (EV). Each one has its level and its expected result, citing the IDs it covers. With the person's approval, the automated tests are written as failing tests. A person reviews the tests, not just their names.
2. **Specification review charter (D04).** Before any story is built, the reviewers named in `dev/00-dev-setup.md` approve, together:
   - the architecture and tech-design decisions the stories use
   - the acceptance criteria and edge cases, as handed off
   - the constraints (NFRs, threat mitigations, compliance)
   - the test design, with every criterion covered
   - the tasks and their change budgets

   The build record is approved only when this review is signed. It is the gate for the build phase.
3. **Sandbox build (D04).** The coding agent works in an isolated working copy, branch, or container, with no production credentials and no access to production data. It iterates until every required check passes: the approved tests, lint and type checks, the **dependency audit** (below), the change budget, and the reuse map. Approved tests are read-only to the agent. Changing, skipping, or weakening one needs the reviewers' approval again, recorded in the plan.

## Dependency audit (Layer 1)

Default on for every product with a package manager. This is **not** a Security engagement (S00–S05); it is a development and CI check so known vulnerable dependencies are not ignored while building.

- **Record in D00** which command runs per repository (Observed from the package manager): e.g. `npm audit`, `pnpm audit`, `yarn npm audit`, `pip-audit`, `cargo audit`, `go vuln`, or the monorepo equivalent. Record the **fail bar** (default: high and critical) and how exceptions are logged (a `UPG-` item or DEC with expiry).
- **While developing (D04):** before the story or upgrade is marked ready to merge, run that audit on every repository the change touches (or the workspace root in a monorepo). New **high/critical** findings introduced or left unaddressed block finish unless an exception is recorded. Prefer fixing or bumping in the same PR when the install list allows; otherwise open `dev-07` upgrade items.
- **CI:** include the same audit as a required check when CI exists (D00 / O02 / D06). Docs-only PRs may skip it.
- **Security stage** remains optional for deeper audits; Layer 1 does not replace it.

## Design parity smoke (QA)

When `design_stage` is on and a story has visible UI, independent QA includes a **thin design check** — not a second design review.

- **Plan (Q01, or D05 when QA stage is off):** for each UI story, at least one TC that cites Screen · state (and frame link from design-refs / G02 mockups). Expected = matches the handoff frame for layout, key components, and that state — not a redesign review.
- **Execute (Q02 / D05 results):** compare the running UI (or screenshot) to the Frame checklist / design-refs; Fail → bug (or query to Design if the frame is wrong). Record evidence.
- **Release (Q03):** smoke the design-parity TCs for UI stories in the version when design stage is on.
- **Out of scope for this check:** design-system audits, full a11y deep-dives, token inventories (those stay in G02's review and G04, and dedicated a11y cases).
- **`design_stage` off or `no visible change`:** skip; mark `n/a`.
4. **Risk-tiered human review.** Reviewers don't re-read all generated code. They check:
   - that tests were not weakened
   - every change-budget exception and every new module, helper, or package
   - the reuse map
   - **line by line**, any change touching authentication and permissions, money, personal data, data deletion, migrations, cryptography and secrets, or another tier the team adds in `dev/00-dev-setup.md`
5. **When the tests pass but the behavior is wrong,** the specification or the tests were wrong. The fix goes back to the owning step (a query to product, or a D05 update), not just to the code.

## Lean code

Agents write more code than a task needs because writing is cheaper for them than reading. These rules make lean code checkable:
- **Reuse before writing.** Before creating a module, function, component, or helper, search the code repositories for an existing one. The build plan's **reuse map** lists, per task, what was found (Observed paths) and the decision: reuse, extend, or new, with a reason. "New" is allowed only when the search found nothing suitable.
- **Follow the example files.** `dev/architecture.md` section 4 names one example file per pattern (async style, error handling, data access, validation, logging, components, tests). New code copies the pattern of the example, never a second style. Formatter, linter, and type-check rules in CI enforce what they can.
- **Change budget.** The build plan estimates, per task, the files touched and the size of the change (lines added and removed). An overrun beyond the team's threshold (recorded in `dev/00-dev-setup.md`) needs a written reason in the implementation log, and a reviewer checks it. Skills never invent the threshold.
- **Files touched.** Every story, bug, and maintenance item (a spike may touch none) has one record of the files it changes: a `pdlc-files` block in its build plan. D04 writes it as the planned list; the finish step reconciles it with the diff. Later readers find what a feature touched with `pdlc.py trace`. [Files touched]
- **No speculative code.** Every new function, class, branch, parameter, and configuration value traces to a task ID. None of the following unless an acceptance criterion, edge case, threat, or NFR requires it:
  - abstractions "for the future"
  - unused parameters or options
  - defensive branches
  - generic wrappers around one call
  - comments that restate the code
  - copied helpers
- **Delete what you replace.** Code made dead by the change is removed in the same change.
- **No test slop.** Each test implements a test case (TC) and is named with its ID. No tests of the framework, trivial getters, or private details. No large snapshots unless a test case asks for one, and no duplicated tests at several levels without a reason. Mutation testing, where the team uses it, shows whether the tests would catch a real fault.
- **Report the footprint.** The implementation log records lines added and removed, new files, new dependencies, and reuse decisions, so reviewers see the size before reading.

## Goal-directed reading

Agents read code to answer questions, not to digest files. This follows the idea of intent-based context pruning (for example SWE-Pruner, arXiv 2601.16746), applied as a working method rather than a tool:
1. **State the goal first.** Before opening code, write the question, for example "Where is error handling triggered for invoice sends?".
2. **Locate, then read.** Use the repo map in `dev/00-dev-setup.md`, then search (text, symbols, the language server, references). Read only the functions or line ranges the goal needs, plus their direct callers and callees when behavior depends on them.
3. **Keep a read map.** The build plan lists each goal, the files and line ranges read, and what was learned. That way reviewers, and the next run, don't repeat the reading.
4. **Widen deliberately.** Read a whole file only when the goal needs its full structure (for example a module being refactored), and say why.

## Planning principles

- **Built on the actual product.** `product/00-product-context.md` holds the product as it is: users and roles, the product map, business rules, and constraints. Every initiative states what it adds, what it changes, and which existing behavior must not change.
- **Requirements are the single source of truth.**
  - The PRD and the product files built from it decide what exists.
  - For development, the handoff package is the source of truth.
  - Nothing is planned that doesn't trace to a requirement, or, for maintenance items, to a recorded reason.
  - No skill drops, defers, or trims a requirement.
- **Full scope of every initiative.** No MVP, phase, or release slice is applied by default. Leaving something out is the person's decision, recorded as Out of scope with their reason. The team may still put any subset of done items into a version; P06 checks that its dependencies are met.
- **Order comes only from dependencies.** Every plan is a dependency order, expressed as dependency levels:
  - Level 0 depends on nothing that is still to be built.
  - Level n depends only on items at lower levels.
  - Dependencies on existing features and on other initiatives count.
  - Items on the same level have no order between them.
  - `pdlc.py` computes the levels; nobody assigns them by hand.
- **Tree, depth, and versions (structure ≠ cadence).** The product map is the tree (module → sub-module → feature → story). **Dependencies** decide build order. **Depth** (team-set on stories) draws the divider line for what belongs in an early vs later harvest without deleting requirements from the PRD:
  | Depth | Meaning | Typical place |
  |---|---|---|
  | `foundation` | M00 / design foundations / shared shell | first internal versions |
  | `trunk` | Happy path — core user outcome end-to-end | next shippable version |
  | `branch` | Good-to-have on the same feature | following versions |
  | `leaf` | Advanced / deeper / power paths | later |
  Depth never overrides `depends_on`. A version should prefer a complete **trunk** (plus its deps) before packing **branch**/**leaf** stories of the same feature. Record depth in `tracker.yaml` (`depth:`); optional shorthand in priority notes is fine if the team already uses priorities that way.
- **Timelines belong to the team.** No skill proposes dates, durations, deadlines, sprint contents, time-based phases, capacity, estimates, or priorities. When the team provides them (including depth and `fix_version`), they are recorded as Provided and never change the dependency order.

## Contracts

One API (or event) is defined once and used by every client. Contracts live in `dev/contracts/<domain>.md`, written by D02 and cited by D03 and D04.

- **ID:** `API-nnn` for request and response calls, `EVT-nnn` for events and webhooks (`pdlc.py new-id api|evt`). IDs are stable and never reused.
- **Registry entry** (a `yaml pdlc-contracts` block): `id`, `title`, `kind` (rest, graphql, rpc, event), `endpoint`, `version` (a whole number), `status` (`draft`, `approved`, `deprecated`), `owner` (the story or feature that builds it), `consumers` (clients that call it), `serves` (requirement IDs); a deprecated one adds `replaced_by`.
- **Use entry** (a `yaml pdlc-uses` block in a `03-frontend` file): `contract`, `client`, `version` (the version this client was built against), `stories`. A scope that calls no API writes `none: "<reason>"`.
- **Rules `pdlc.py lint` enforces:**
  - an ID is defined once; owner, status, version, and consumers are present and valid
  - every use cites a contract that exists, names a client, and is not built against a newer version than the registry
  - a client built against an older version than the registry warns, naming its stories, so every consumer is re-checked when a contract changes
  - a story that uses a `draft` contract cannot be started; clients may start against mocks once the contract is `approved`
  - an approved `03-frontend` file cites at least one contract or declares `none`
  - a consumer story should depend on the story that builds the contract, so the build order follows it
  - a deprecated contract in use warns
- **Changing a contract:** a compatible change bumps `version` in the registry (through D02 in update mode, or in the pull request that changes it); a breaking change adds a new ID and marks the old one `deprecated` with `replaced_by`. Clients move one at a time.
- **Views:** `pdlc.py contracts [ID]` and the board's Contracts section show each contract and the version each client is built against; `pdlc.py story <id>` shows the contracts a story builds and uses.

## Initiatives

An initiative is one new feature or one expansion of existing features, started in P02 (from a raw idea or from a write-up).
- **IDs:** `I-001`, `I-002`, and so on, allocated with `pdlc.py new-id initiative`.
- **Files:** they live in `product/I-<nnn>-<slug>/`, `design/I-<nnn>-<slug>/`, and `dev/I-<nnn>-<slug>/`.
- **Scopes:** an initiative's scopes are listed in `tracker.yaml` under the initiative. The first scope-level run for a scope adds it.

## IDs

IDs are never renumbered or reused; a removed item keeps its ID with the status removed. Allocate every new ID with `pdlc.py new-id`, which reads every file and the tracker. Without the script, find the highest number already used under the same parent and take the next.

| Kind | Form | Owner file | `new-id` kind |
|---|---|---|---|
| Module > sub-module > feature | `M01`, `M01.S01`, `M01.S01.F01` | product map (`00-product-context.md`), PRD placement | module, sub-module, feature |
| Functional requirement | `M01.S01.F01-FR01` | PRD | fr |
| Business rule | `M01.S01.F01-BR01` | PRD | br |
| Non-functional requirement | `I-001-NFR01` | PRD | nfr |
| Story | `M01.S01.F01-US01` | stories file | story |
| Edge case | `M01.S01.F01-EC01` | stories file (feature register) | ec |
| Acceptance criterion | `M01.S01.F01-US01-AC01` (inside its story, `AC01` is enough) | stories file | ac |
| Flow, screen | `<scope>-FL01`, `<scope>-SC01` (scope of the run that created it) | UX file | fl, sc |
| Task, sub-task | `M01.S01.F01-US01-T01`, `...-T01-ST01` | build record (`pdlc-tasks` block) | task, subtask |
| Test case | `M01.S01.F01-US01-TC01` | QA file | tc |
| Initiative | `I-001` | `tracker.yaml` | initiative |
| Query, change request, bug | `Q-001`, `CR-001`, `BUG-001` | `tracker.yaml` | query, cr, bug |
| Decision | `DEC-001` | `decisions/DEC-001-<slug>.md` | dec |
| Hotfix, tech debt, upgrade, spike, chore | `HF-001`, `TD-001`, `UPG-001`, `SPK-001`, `CHR-001` | `tracker.yaml` + `dev/maintenance/` | hf, td, upg, spk, chr |
| Architecture layer | `L1` to `L13` | `dev/architecture.md` | – |

- **M00:** reserved for platform foundations (for example base auth, shared layout, a job runner). Development owns them: D01 defines their sub-modules, features, and enabler stories, and later steps treat them like any scope.
- **Versions:** written in the scheme recorded in `product/00-product-context.md`.

**Reference by ID, don't copy.**
- A later file cites an ID with a short title (`M01.S02.F01-BR01 drafts only`). It never restates the requirement, rule, criterion, or decision.
- Prefer thin chain files: required tables and ID lists. Brownfield story files include a **Delta** (what changes vs unchanged AC IDs) instead of rewriting Live behavior.
- Coding agents and testers read the owner file for the wording.
- `pdlc.py lint` checks that every cited FR, BR, NFR, US, EC, AC, SC, FL, TC, Q, CR, BUG, DEC, and maintenance ID exists in its owner file or the tracker.
- The pinned `depends_on` versions show whether that owner file has moved on since.

## Statuses

`tracker.yaml` stores the status of every item as a fixed role key, and `config.statuses` maps each role to the team's own name. `tracker.md` shows the team's names.

| Role key | Meaning |
|---|---|
| `backlog` | known, not yet in definition |
| `in_definition` | product is defining it |
| `in_design` | approved by product, waiting for the mockups and design handoff (design stage only) |
| `ready_for_dev` | handed off |
| `in_progress` | |
| `in_review` | pull request open |
| `in_qa` | merged, under test |
| `done` | |
| `released` | |
| `blocked` | |
| `removed` | |

Tracking fields (status, `dep_level`, fix version, priority, estimate) can change without a `doc_version` bump of any file.

## Environments

Environment names come from `dev/00-dev-setup.md`, where each environment is marked local development, pre-production, or production. Skills refer to these roles, never to fixed names.

## Scope units and touchpoints

| Step | Covers |
|---|---|
| P00, G00, G04, D00 | the whole product (G04 component and pattern specs: `foundations`, `component-<name>`, `pattern-<name>`) |
| P02, G01, D01 | one initiative |
| P03, P04, G02, D02, D03 | one scope (a module, sub-module, or feature from the initiative's PRD) |
| D04 | one story, bug, or maintenance item |
| D05 | one scope or one version |
| D06 | one version or event |
| D07 | one maintenance item |
| P07 | one released version |

- **Scope level:** within an initiative, a scope's level is fixed at its first scope-level run and recorded in `tracker.yaml`.
- **No overlaps:** two runs of the same step never cover overlapping scopes of one initiative; extend the existing file instead.
- **Narrower scopes:** a scope inside a scope already handled at a higher level reads the nearest ancestor's file for that step.
- **Steps that don't apply:** a step that doesn't apply to a scope is recorded under the scope in `tracker.yaml` as `na: {P03: "no screens"}`, and later steps don't expect its file.
- **What a scope run reads:** the product-wide files, its initiative's files, its own upstream files, and the files of every scope or existing feature it touches.

Every scope file has a **Touchpoints** section:

| Touches (scope, existing feature, or other initiative) | Direction (needs / provides) | What is shared (information, screen, rule, event, entity, API) | Its status | Blocking? |
|---|---|---|---|---|

A touchpoint into something not yet at this step is Open, marked blocking or not. A blocking "needs" touchpoint is also added to the `depends_on` of the affected items in `tracker.yaml`.

## File header

Every chain file starts with the front matter shown in the core and ends with a Change log table (version | date | change | CR, query, or DEC).

**Version bumps:**

| Bump | When | Effect on later files |
|---|---|---|
| MAJOR | meaning or scope changed | they become stale |
| MINOR | items added | they become stale |
| PATCH | wording, version pinning, design references, query answers that only clarify, recording test results and run evidence | never makes a file stale |

- **`depends_on`:** lists upstream files as `path@version`, with paths relative to the docs path.
- **`open_items` and `blocking`:** count the file's Open items and give the numbers of the blocking ones, so `pdlc.py open` can show them all in one view.
- **`status`:** `approved` only on the explicit OK of the person or the recorded approver. An approved file with blocking Open items is reported by lint.

## Tracker data

`tracker.yaml` (in the docs path) is the source of all tracking data. `pdlc.py board` generates `tracker.md` from it and from the file headers: the summary, initiative board, what next, open items and queries, blocked items, stale files and lint findings, items by dependency level, versions, and change requests. The initiative board is derived, never written by hand. History lives in git and in the change logs, so there is no hand-kept activity log.

```yaml
# tracker.yaml
product: Ledgerly
config:
  product_mode: brownfield      # greenfield | brownfield (P00)
  design_stage: true            # Design team G00–G04
  design_system: planned        # planned | adopt | refine | create | none
  design_system_foundation: pending  # pending | approved (G04 Phase 0 / Adopt unlock)
  qa_stage: false               # Independent QA Q00–Q04 (release Go); false = D05 owns product QA
  deploy_stage: false           # Deployment O00–O05; false = D06 owns release/incident
  security_stage: false         # Security S00–S05; false = no independent engagement gate
  version_scheme: semver
  statuses: {backlog: Backlog, in_definition: In definition, in_design: In design, ready_for_dev: Ready for dev,
             in_progress: In progress, in_review: In review, in_qa: In QA, done: Done, released: Released,
             blocked: Blocked, removed: Removed}
  external_tool:                # e.g. Jira, with the field mapping in product-00 (exports only on request)
initiatives:
  - id: I-001
    title: Bulk invoicing
    slug: bulk-invoicing
    status: in_progress
    scopes:
      - id: M01.S02
        na: {D03: "api only, no client work"}
items:                          # modules, sub-modules, features, stories, bugs, maintenance items
  - {id: M01.S02.F01, type: feature, parent: M01.S02, title: Bulk send, status: in_progress, initiative: [I-001],
     source: product/I-001-bulk-invoicing/02-prd.md}
  - id: M01.S02.F01-US02
    type: story                 # module | sub-module | feature | story | bug | hotfix | tech_debt | upgrade | spike | chore
    parent: M01.S02.F01
    initiative: [I-001]
    scope: M01.S02
    title: Send selected invoices
    status: ready_for_dev       # a role key
    depends_on: [M01.S02.F01-US01]
    dep_level: 1                # written by pdlc.py lint --fix
    depth: trunk                # team-set: foundation | trunk | branch | leaf (harvest ring; optional)
    fix_version:                # team-set only — which version ships this item
    priority:                   # team-set only
    estimate:                   # team-set only
    source: product/I-001-bulk-invoicing/04-stories/M01.S02-bulk-actions.md
queries: []                     # see Queries
versions:
  - {id: v1.4.0, goal: Bulk send (trunk), status: planned, file: }   # planned | in_progress | staged | released | rolled_back
sprints: []                     # only if the team uses sprints; every field team-set
change_requests:
  - {id: CR-001, title: , initiative: I-001, status: draft, file: }   # draft | approved | applied | rejected
```

**Tasks and sub-tasks** are not in `tracker.yaml`. D04 writes them in the story's build record (`04-build/<story-id>-plan.md`) as a fenced block whose info string is `yaml pdlc-tasks`, and updates their status there. `pdlc.py` reads them for dependencies, levels, counts, and the board.

````markdown
```yaml pdlc-tasks
- id: M01.S02.F01-US02-T01
  title: Bulk send endpoint and job
  layer: api                    # database | api | backend | frontend | ui | auth | security | caching | rate-limiting | logging | config | qa
  repo: api                     # code repository, when the product has more than one
  status: in_progress
  depends_on: [M01.S02.F01-US01-T01]
  implements: [M01.S02.F01-US02-AC01, M01.S02.F01-US02-AC02]
  subtasks:
    - {id: M01.S02.F01-US02-T01-ST01, title: Skip invoices without email, status: backlog}
```
````

**Files touched** are not in `tracker.yaml` either. The build plan of each story, bug, or maintenance item (`dev/I-<nnn>-<slug>/04-build/<id>-plan.md`) holds them in a fenced block whose info string is `yaml pdlc-files`. D04 writes it in Phase D and reconciles it in Phase F. `pdlc.py` reads it for lint, `trace`, and the board.

````markdown
```yaml pdlc-files
- path: "web/src/invoices/InvoiceList.tsx"   # relative to the code repository; quote it if it contains [ or ]
  layer: fe                     # db | be | fe | shared | test | config
  action: modify                # add | modify | delete
  task: M01.S02.F01-US01-T01    # the task that needs this file
  repo: web                     # code repository, when the product has more than one
  state: done                   # planned -> done | unplanned (not in the plan) | dropped (planned, not touched)
  what: selection column        # optional, a few words
  ref: "PR #41"                 # pull request or commit, set at finish
```
````

Lint rules: a story, bug, or maintenance item (not a spike) at `in_review` or later needs at least one `done` or `unplanned` file and none left `planned`; `layer`, `action`, and `state` must be valid; `task` must exist and belong to the story; a path claimed by several open items is a warning, as is any `unplanned` file.

**Definitions the tracker enforces:**
- **Ready for dev (story):**
  - every edge case it lists has a defined behavior covered by an acceptance criterion
  - its acceptance criteria are complete, and no blocking question is Open
  - its dependencies are known, its product handshake is complete, and every upstream story it Depends on is already handed off (`ready_for_dev` or later) — or every upstream map item is `done` / `released`
  - the screens it cites are in an approved UX file (or UX is n/a)
  - its stories file is approved
  - with a design stage and screens: the scope's G02 mockups are approved and its design references are present and not stale
  - stories are drafted Level 0 → N so handoff order matches `depends_on`
- **Definition of done (story):**
  - every task and sub-task is done
  - every test case for its acceptance criteria and edge cases passes (results in its build record)
  - the code is merged and the affected docs are updated
- **A bug's parent** is the story it breaks. A maintenance item's source is its `dev/maintenance/` file.

**CI.** P00 and D00 offer to copy `scripts/pdlc.py` into the docs path (`<docs>/.pdlc/pdlc.py`) and to add the CI workflow from `references/ci-pdlc-lint.yml`. That workflow runs `lint` on every change to the docs path and fails on errors.

## Decision log

A decision of record is one whose reasoning a later reader needs:
- a scope cut or an Out-of-scope choice
- a priority the team sets
- the outcome of a change request
- an architecture or technology choice (an ADR)
- a spike's result
- a design-system rule
- a compliance interpretation
- a trade-off accepted with risk

Any step that makes one writes `decisions/DEC-<nnn>-<slug>.md` (header `pdlc_step: "DEC"`, scope the DEC ID):

```markdown
# DEC-[nnn]: [decision in one line]
Owner: product / design / development. Status: proposed / accepted / superseded by DEC-[nnn].
Context: [what forced the decision, with IDs]
Options considered: [each with its trade-offs]
Decision: [what was chosen] (Label)
Consequences: [what follows, including what becomes harder]
Links: [FR, US, L, CR, Q IDs]
```

- **Citing decisions:** change logs and files cite the DEC ID instead of repeating the reasoning.
- **Changing a decision:** a new DEC supersedes the old one; the old file stays.

## Maintenance items

Work without a product requirement still has a route, through dev-07-maintenance:

| Type | Use for |
|---|---|
| hotfix (`HF-`) | a production defect that cannot wait |
| tech_debt (`TD-`) | known shortfalls in code or architecture |
| upgrade (`UPG-`) | dependency, runtime, or platform upgrades |
| spike (`SPK-`) | a time-boxed investigation that ends in a DEC |
| chore (`CHR-`) | operational tasks with no behavior change |

- **Behavior changes go back to Product.** A maintenance item may not change product behavior. If it would, it raises a query to Product, or Product opens a CR.
- **Hotfixes:** a hotfix may ship before its documents are complete, but it is not closed until its D07 file, its tests, and any product answer are recorded.
- **Execution:** D04 and D05 run maintenance work like a story, with the D07 file as its source. Shipping and incidents use D06 when `deploy_stage` is off, or Deployment (O03 / O05) when it is on.

## Reference packs

Some skills include extra reference files in `references/`. Read one only when it applies:

| Pack | Read when |
|---|---|
| `compliance.md` | the product handles personal data, payments, tax invoices, health or financial records, or operates in a regulated market. These are checklists of questions to verify against current official sources, never legal facts. |
| `threat-model.md` | dev-01 designs an initiative or the baseline, or a change touches authentication, permissions, personal data, payments, or external input. |
| `ai-features.md` | a feature uses AI models, from requirements (behavior, eval set, thresholds) to design, build, test, and operations. |
| `secure-by-design.md` | every Product, Design, Development, QA, and Deployment step (bundled where listed in `source/build.py`). Security skills use `core-security.md` and the security packs instead. |
| `responsive-platforms.md` | Design steps and QA plans that cover platforms, breakpoints, or size classes. |
| `design-system-references.md` | design-04 (G04) research and audit. |
| `qa-techniques.md` | any QA step (strategy, cases, defects, exit criteria, NFR testing). |
| `deploy-platforms.md` | Deployment setup and environment/pipeline choices across web, containers, serverless, mobile, desktop, on-prem. |
| `deploy-methods.md` | release, rollout, migration expand/contract, hotfix, and rollback choices. |
| `observability-sre.md` | SLOs, signals, alerting, on-call, runbooks, and reliability work. |
| `security-methodology.md` | every Security engagement step (authorization limits, methods, severity). |
| `security-jurisdictions.md` | Security privacy/compliance audit and report steps when regimes or regions apply. |
| `ci-pdlc-lint.yml` | setting up the CI check in a product's repository. |
