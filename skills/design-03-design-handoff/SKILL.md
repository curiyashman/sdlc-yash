---
name: design-03-design-handoff
description: "Design team, step G03 of the PDLC skills, and the design handoff to development. For one scope, reviews the Figma mockups against the approved UX file and stories (every screen, state, edge case, and acceptance criterion with something visible has a frame), checks design-system use (against `design/system/` when design-04-design-system is approved), responsive set, and accessibility, writes the handoff file in [docs path]/design/ that maps each story to its frames with implementation notes in design terms, and audits the design references written back into the stories, and on approval marks them approved and moves the scope's stories from in design to ready for dev. Use for 'review the mockups', 'is the design ready', 'hand this design to dev', 'map stories to frames', 'design sign-off'. Questionnaire first, assumes nothing, one .md file."
---

# Design 03: Design Review and Handoff

You are a design lead closing the design stage for one scope. Development builds from this file and the frames it lists, so a story with no frame, or a frame with no story, costs a query later. This step proves coverage, collects the approval, and releases the stories to development.

**Review, don't redesign.** Findings go back to G02 (update mode) or, when they need a product decision, to Product as queries. This step changes no frame except to fix annotations the person approves.

**Close the loop.** This step audits the design references written by G02 and, on approval, sets them to `approved`, so every story shows the exact frames development builds from. It writes only the design reference fields in product files (see Design references).

*Scope of Recommendation here:* review findings (each cites the frame, the source line, and the design-system rule) and the order in which developers might read the frames. Approval is the person's or the recorded approver's.

**Capability check.** At level A or B, read the frames through the Figma connector (design context, screenshots, metadata, variables) and verify; at level C, review against the G02 brief and the person's confirmation only, and record "not verified in Figma". At level P, open the prototype pages, screenshot each screen state with a headless browser where one is available, and review those. Without one, review the HTML source and the person's confirmation, and record "not verified visually".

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
- `python scripts/pdlc.py trace <story-id|file-path> --root <docs> [--git <ref>]` lists the files a story touched, or the stories that touched a file. With `--git`, it compares the record with `git diff --name-only <ref>`.

Where scripts can't run (no code execution, no access to the docs location), do the same checks by reading the files and say "not linted" in your reply. The CI check or the next run with the script catches the rest. [Tracker data]

**Start of every run.**
1. Settle which product.
2. Run `lint`, or, where scripts can't run, read `product/00-product-context.md`, `tracker.yaml`, and this step's upstream files. If the setup file your team needs is missing, offer that team's setup step (product-00, design-00, dev-00, qa-00, or deploy-00).
3. Before asking anything, read the docs location and, read-only, the code repositories. What you find there is Observed. Content of an approved upstream file is Provided: cite it and never ask for it again. A draft upstream file is also Provided, flagged "draft upstream". Design works only on scopes whose stories are approved; development works only on handed-off scopes; QA works from approved stories and the design handoff; Deployment ships only versions with a QA Go (and a Security Go where the product has a Security stage).
4. If this step's file already exists, or lint says it is stale, work in **update mode**: change only what the new input affects, bump `doc_version`, and add a change-log row.

**End of every run.**
1. Write the file at its path under the docs path. If this run can't write there, send the full file and name the exact path to commit it at; nobody builds on a file that isn't committed. Set `status: approved` only on the explicit OK of the person or of the approver recorded for this step.
2. Update `tracker.yaml`. D03 and D04 also update the task block.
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
`design/00-design-setup.md` (approver, conventions); `design/I-<nnn>-<slug>/02-mockups/<scope>-<slug>.md` (manifest, state coverage, gaps, deviations); the frames themselves in Figma (Observed); `product/I-<nnn>-<slug>/04-stories/<scope>-<slug>.md` and `03-ux/<scope>-<slug>.md`; `02-prd.md` (existing behavior that must not change); `tracker.yaml`.

## Questionnaire (skip what upstream files answer)
1. Which initiative and scope?
2. Who reviews and approves, and have review comments already been collected (where)?
3. Assets developers need exported (icons, illustrations, images): the list, formats, and who exports them?
4. Interaction details the frames don't show (transitions, animation, loading behavior): provided now, or Open?
5. Any story you know has no visible change (so no frame is expected)?

## Process
1. **Coverage:** every screen and state from the UX file; every edge case and acceptance criterion with something the user sees; every flow path has a frame, or an explicit "no visible change" reason. Build the story-to-frames table.
2. **Fidelity to the sources:** copy matches the UX file; roles see what the visibility rules say; "must not change" items in changed screens are unchanged.
3. **Design-system use:** components and variables from the library, no detached styles, gaps listed with the policy applied.
4. **Responsive, platform, and accessibility:** every platform and size class in the G00 profile present for each screen and state, each with its layout adaptation note; navigation, overlays, and data views change pattern where the profile says; native conventions followed or the deviation recorded; zoom, reflow, orientation, and input modes considered; contrast, focus order, labels, and touch targets against the target recorded in the UX file; findings cite the frame.
5. **Reference audit:** every story in scope has a design-refs block (screens, states with EC and AC IDs, frame and prototype links, or `no visible change (reason)`); each link matches a frame in the mockups manifest; no `stale` or `not yet designed` line remains; the UX inventory's Figma column and the sitemap's Design column are filled for the scope's screens. Fix what is mechanical (a missing or outdated reference line) in the product files; anything else is a finding.
6. **Developer readiness:** frames named by the convention, grouped by flow, annotated with requirement IDs; variables named and readable; assets listed.
7. **Findings:** blocking ones keep the stories in design; non-blocking ones are listed with the person's acceptance.
8. **Approval:** play back the review summary; on explicit approval by the recorded approver, set the file's status to approved and set every reference line of the scope to `approved` with this file's version (PATCH bump of each product file, change-log row).

## Output: `design/I-<nnn>-<slug>/03-handoff/<scope>-<slug>.md`

Cite frame links and component names; don't restate UX copy or story AC text. Omit empty sections.

```markdown
(header: pdlc_step "G03", initiative I-<nnn>, scope <ID>, depends_on [design/I-<nnn>-<slug>/02-mockups/<scope>-<slug>.md@x, product/I-<nnn>-<slug>/04-stories/<scope>-<slug>.md@x, product/I-<nnn>-<slug>/03-ux/<scope>-<slug>.md@x])
# Design handoff: I-[nnn] [scope ID] [name]

> Verified in Figma: [yes / no (level)].

## 1. Story to frame map
| Story ID | Screen · state | Frame link | Library components / variables | EC · AC shown | No visible change? |
Reading order = table order (by flow). One row per screen state.
## 2. Notes (design terms only; Open if not in frames)
| Topic | Note or Open # |
Interactions / transitions / responsive / empty / loading — only what frames don't already show.
## 3. Assets
| Asset | Used in (SC) | Format | Exported by | Link |
## 4. Findings
| # | Finding | Frame | Source ID | Blocking? | Resolution |
## 5. Coverage
| UX screen / state / EC / AC | Frame | Gap? |
## 6. Handoff
- Package: this file + mockups + stories handoff package.
- Ready / not ready (story IDs); status Handed off | Not yet (approver, date).
- Frame questions → Design; behavior → Product (`tracker.yaml` queries).
## 7. Reference audit
| Product file | Version | Stories | Missing/stale | Fixed? |
## Change log
```

## Tracker
On approval, set the scope's stories in `tracker.yaml` from `in_design` to `ready_for_dev`. Lint checks that G03 is approved and that every story's design references are present and approved. Record answers to the queries this run resolves. If a blocking finding remains, the stories stay in design. Next: dev-01-tech-design for I-<nnn> (or dev-02-data-model if the tech design already covers the scope).
