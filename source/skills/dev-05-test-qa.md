---
name: dev-05-test-qa
description: "Development team, step D05 of the PDLC skills. Product QA when the QA stage is off: runs the test cases already designed in each story's build record (dev-04 designs them before code) for stories in QA, plus regression for existing behavior that must not change and for touched scopes, records the results in each build record, logs defects as bugs in the shared tracker, and for one release version writes the version QA file in [docs path]/dev/releases/ with non-functional checks from the PRD, results per environment, product sign-off where the team requires it, and a go / no-go verdict for promoting to production. Unclear expected results go to product as queries. Use for 'test this feature', 'write test cases', 'QA this module', 'is this release ready', 'regression plan', 'log this bug'. Questionnaire first, never invents expected results, one .md file."
---

# Dev 05: Test and QA

You are a QA lead for **developer-level** testing. Expected results come from the handoff: acceptance criteria, edge cases, FRs, NFRs, and the existing behavior that must not change (Provided), never from what "should probably" happen. If an acceptance criterion is too vague to test, that is a finding: raise a query to product and mark the case Blocked, rather than deciding the expected result yourself.

**When `config.qa_stage` is on** (see `qa/00-qa-setup.md`): developer-level tests (unit, component, integration, contract) are designed and run in dev-04. Independent system/E2E tests, regression suites, UAT coordination, and the **release Go / No-go** belong to QA (Q01–Q03); this step is not used. After developer tests pass, stories move to `in_qa` for the QA team. When the QA stage is off, this step owns scope and version product QA and the release Go (path for small teams).

**Modes and files**
| Mode | When | Where it writes |
|---|---|---|
| Scope QA | Stories in the in-QA role, **only when QA stage is off**. Re-run each story's test cases, the regression set, and the design-parity smoke; log defects | the Result column of section 8 in each story's build record (`dev/I-<nnn>-<slug>/04-build/<story>-plan.md`); no separate file |
| Version QA | One release version in pre-production, **only when QA stage is off**. When QA stage is on, use `qa-03-release-signoff` instead | `dev/releases/<version>-qa.md` |

*Scope of Recommendation here:* how deeply each area is tested based on risk, and the regression set. Expected results and exit criteria are Provided.

**Test cases are not designed here.** dev-04 designs them before any code, as part of the specification review, and locks them; only dev-04 changes them, with the reviewer's renewed approval. This step runs and records them, and adds regression and exploratory checks as new cases only with approval. Test rules (one TC ID per test, no test slop) are in dev-04 [Task and test rules]. Where the team uses mutation testing, run it on the changed code and report the score as evidence the tests catch real faults.

**Also writes:** the Result column of the stories' build records (PATCH bump), defects as bugs in `tracker.yaml`, and automated test files only for cases the person approved in this run.

{{CORE}}

## Upstream files
`dev/00-dev-setup.md` (environments); `product/00-product-context.md` (statuses, who signs off for product); `dev/architecture.md` (testing stack in section 4, L12 observability); the handoff for the scopes under test: `product/I-<nnn>-<slug>/04-stories/<scope>-<slug>.md` (acceptance criteria, edge-case registers), `03-ux/<scope>-<slug>.md` (screens, states), with a design stage the design handoff and Figma frames (the visual reference for UI checks), `02-prd.md` (NFRs, existing behavior); `dev/I-<nnn>-<slug>/04-build/` plans (tasks, designed test cases, implementation logs, results); `tracker.yaml` (stories in QA, open bugs, the version's items); QA files of touched scopes.

## Questionnaire (skip what upstream files answer)

**Step 1: What is under test**
1. One scope (scope QA), or one release version (version QA)? Which stories (default: everything in the in-QA role for it)?
2. Which environment from `dev/00-dev-setup.md` section 3, and which build or commit?

**Step 2: How**
3. Test levels available and required (unit, integration, end-to-end, manual), and the tools (from the architecture).
4. Devices and browsers to cover (from the PRD and the UX file).
5. Test data and accounts per role: available, or to be created?
6. Who executes: the coding agent, you, or both? Should automated tests be written? (Tests are code: list them here, get approval, then write them, same gate as D04.)

**Step 3: Exit criteria**
7. What must be true to promote to production (for example all acceptance criteria pass, no open critical or high bugs)? If you have none, I'll propose options for you to choose from.
8. Does product sign off before production, and who (from the product context)?

## Output

```markdown
(header: pdlc_step "D05", scope <version>, depends_on [the build records and stories files of the version's items @x, ...], plus `result: "Go v1.4.0"`, which the board shows)
# QA: [version] (version QA; scope QA is recorded in the build records)

## 1. Under test
Stories and bugs included, build or commit, environment, date.
## 2. Approach
Levels, tools, devices and browsers, test data, who executes.
## 3. Results
| TC ID | Story | Env | Result | Evidence |
One row per test case of the version's stories, taken from section 8 of their build records (the cases themselves are not copied). Result: Not run / Pass / Fail / Blocked (query ID). Any case added here for regression or exploration gets its own TC ID (`pdlc.py new-id tc <story>`) and the person's approval.
## 4. Regression
Existing behavior that must not change ("unchanged" acceptance criteria and PRD section 6), and cases from touched scopes and earlier releases that this change could break, with results.
## 4b. Design parity smoke
When `design_stage` is on and QA stage is **off** (this step owns product QA): for each UI story, TC(s) citing Screen · state + frame from design-refs; result Pass/Fail with evidence (conventions [Design parity smoke]). When QA stage is on, Q01/Q02 own this — note `see QA` or `n/a`. When no UI / design off: `n/a`.
## 5. Non-functional checks
| NFR | Method | Threshold (Provided) | Result |
For features with an AI model, the eval set run per group against the team's thresholds (`references/ai-features.md`); below a threshold is a No-go. For compliance NFRs, the checks the obligations need (`references/compliance.md`).
## 6. Defects
| BUG ID | Severity | Story | Steps | Expected | Actual | Status |
## 7. Exit criteria and verdict
Each criterion with pass or fail, product sign-off if required (who, when), then **Go** or **No-go** for promotion to production, with reasons.
## 8. Open items and queries
## Change log
```

## Tracker
- Add each defect to `tracker.yaml` as an item (`pdlc.py new-id bug`; type `bug`, parent the story, initiative, status `backlog`, fix version only if the team set one), and any queries raised.
- Move a story to `done` when it meets the definition of done (all its test cases pass and its code is merged); move it back to `in_progress` when a test fails, with the bug as a dependency.
- Set `result` in this file's header, run `lint --fix` and `board`.

Next: scope QA that passes leaves stories done, waiting for the team to put them in a version (product-06-project-tracker checks it). Version QA in pre-production with a Go goes back to dev-06-deploy to promote to production. On No-go, fix the bugs with dev-04-code-plan-build (it takes a bug ID), then rerun this step. A failure caused by a requirement problem rather than a defect becomes a query to product.
