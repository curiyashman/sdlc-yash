"""Tests for tools/pdlc.py against the sample product. Run: python -m unittest discover tests"""
import os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import pdlc  # noqa: E402

SAMPLE = os.path.join(HERE, "..", "examples", "sample-product", "docs", "pdlc")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "pdlc")
        shutil.copytree(SAMPLE, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, rel, old, new):
        p = os.path.join(self.root, rel)
        t = open(p).read()
        self.assertIn(old, t, f"{old!r} not in {rel}")
        open(p, "w").write(t.replace(old, new, 1))

    def lint(self):
        rep, stale, _ = pdlc.run_lint(pdlc.Docs(self.root))
        return [m for _, m in rep.errors], [m for _, m in rep.warnings], stale


TR = "tracker.yaml"
STORIES = "product/I-001-bulk-invoicing/04-stories/M01.S02-bulk-actions.md"
PRD = "product/I-001-bulk-invoicing/02-prd.md"
MOCKUPS = "design/I-001-bulk-invoicing/02-mockups/M01.S02-bulk-actions.md"
PLAN = "dev/I-001-bulk-invoicing/04-build/M01.S02.F01-US01-plan.md"
CONTRACTS = "dev/contracts/invoices.md"
FRONTEND = "dev/I-001-bulk-invoicing/03-frontend/M01.S02-bulk-actions.md"
BACKEND = "dev/I-001-bulk-invoicing/02-backend/M01.S02-bulk-actions.md"


class TestLint(Base):
    def test_sample_is_clean(self):
        e, w, s = self.lint()
        self.assertEqual(e, [])
        self.assertEqual(s, {})

    def test_cycle(self):
        self.edit(TR, "depends_on: []\n    dep_level: 0", "depends_on: [M01.S02.F01-US02]\n    dep_level: 0")
        e, _, _ = self.lint()
        self.assertTrue(any(m.startswith("cycle:") for m in e), e)

    def test_stale_on_minor_bump(self):
        self.edit(PRD, "doc_version: 1.2.0", "doc_version: 1.3.0")
        _, w, s = self.lint()
        self.assertIn("product/I-001-bulk-invoicing/03-ux/M01.S02-bulk-actions.md", s)
        self.assertTrue(any("stale" in m for m in w))

    def test_patch_bump_not_stale(self):
        self.edit(PRD, "doc_version: 1.2.0", "doc_version: 1.2.1")
        _, _, s = self.lint()
        self.assertEqual(s, {})

    def test_pin_ahead_is_error(self):
        self.edit(PRD, "doc_version: 1.2.0", "doc_version: 1.1.0")
        e, _, _ = self.lint()
        self.assertTrue(any("pins" in m for m in e), e)

    def test_unknown_citation(self):
        self.edit(STORIES, "Implements M01.S02.F01-FR02,", "Implements M01.S02.F01-FR09,")
        e, _, _ = self.lint()
        self.assertTrue(any("M01.S02.F01-FR09" in m for m in e), e)

    def test_unknown_dec(self):
        self.edit("dev/architecture.md", "DEC-001", "DEC-007")
        e, _, _ = self.lint()
        self.assertTrue(any("DEC-007" in m for m in e), e)

    def test_ready_needs_approved_stories(self):
        self.edit(STORIES, "status: approved", "status: draft")
        e, _, _ = self.lint()
        self.assertTrue(any("stories file is not approved" in m for m in e), e)

    def test_design_refs_required(self):
        self.edit(STORIES, "· approved\n<!-- design-refs:end -->\n## 8", "· stale\n<!-- design-refs:end -->\n## 8")
        e, _, _ = self.lint()
        self.assertTrue(any("stale or not yet designed" in m for m in e), e)

    def test_g02_approval_is_the_design_handoff(self):
        self.edit(MOCKUPS, "status: approved", "status: draft")
        e, _, _ = self.lint()
        self.assertTrue(any("G02" in m and "design handoff" in m for m in e), e)

    def test_removed_steps_are_unknown(self):
        for step in ("P01", "G03"):
            self.edit(PRD, 'pdlc_step: "P02"', f'pdlc_step: "{step}"')
            e, _, _ = self.lint()
            self.assertTrue(any(f"unknown pdlc_step '{step}'" in m for m in e), (step, e))
            self.edit(PRD, f'pdlc_step: "{step}"', 'pdlc_step: "P02"')

    def test_duplicate_id(self):
        self.edit(TR, "{id: TD-001,", "{id: M01.S02.F01, type: feature, parent: M01.S02, title: dup, status: backlog}\n  - {id: TD-001,")
        e, _, _ = self.lint()
        self.assertTrue(any("duplicate" in m for m in e), e)

    def test_bad_header(self):
        self.edit("dev/00-dev-setup.md", "doc_version: 1.0.0", "doc_version: one")
        e, _, _ = self.lint()
        self.assertTrue(any("doc_version" in m for m in e), e)

    def test_unknown_dependency(self):
        self.edit(TR, "depends_on: [M01.S02.F01-US01]", "depends_on: [M01.S02.F01-US09]")
        e, _, _ = self.lint()
        self.assertTrue(any("US09" in m for m in e), e)

    def test_upstream_not_ready_blocks_ready_for_dev(self):
        # US02 is ready_for_dev and depends on US01; demote US01 below handed-off.
        self.edit(TR, "title: Select draft invoices\n    status: in_review",
                  "title: Select draft invoices\n    status: in_design")
        e, _, _ = self.lint()
        self.assertTrue(
            any("upstream story M01.S02.F01-US01" in m and "ready_for_dev or later" in m for m in e),
            e,
        )

    def test_upstream_gate_skips_in_design_consumer(self):
        # Both still in design: consumer is not gated.
        self.edit(TR, "title: Select draft invoices\n    status: in_review",
                  "title: Select draft invoices\n    status: in_design")
        self.edit(TR, "title: Send selected invoices\n    status: ready_for_dev",
                  "title: Send selected invoices\n    status: in_design")
        e, _, _ = self.lint()
        self.assertFalse(any("upstream story" in m for m in e), e)

    def test_upstream_released_feature_ok(self):
        self.edit(TR, "depends_on: [M01.S02.F01-US01]", "depends_on: [M01.S01.F01]")
        self.edit(TR, "depends_on: [M01.S01.F01]\n    dep_level: 1",
                  "depends_on: [M01.S01.F01]\n    dep_level: 0")
        e, _, _ = self.lint()
        self.assertFalse(any("upstream" in m for m in e), e)

    def test_blocking_query_warns(self):
        self.edit(TR, "blocking: false\n    status: answered", "blocking: true\n    status: open")
        _, w, _ = self.lint()
        self.assertTrue(any("not blocked" in m for m in w), w)

    def test_task_under_unknown_story(self):
        self.edit(PLAN, "id: M01.S02.F01-US01-T01\n  title", "id: M01.S02.F01-US07-T01\n  title")
        e, _, _ = self.lint()
        self.assertTrue(any("US07" in m for m in e), e)

    def test_ears_required(self):
        self.edit(PRD, "When the account owner confirms a bulk send, the product shall send", "The account owner can send")
        e, _, _ = self.lint()
        self.assertTrue(any("FR02 is not an EARS sentence" in m for m in e), e)

    def test_ears_vague_word_warns(self):
        self.edit(PRD, "shall send every selected invoice", "shall send every selected invoice as appropriate")
        _, w, _ = self.lint()
        self.assertTrue(any("vague" in m for m in w), w)

    def test_test_case_must_cover_something(self):
        self.edit(PLAN, "| M01.S02.F01-US01-TC01 | M01.S02.F01-US01-AC01 |", "| M01.S02.F01-US01-TC01 | general check |")
        e, _, _ = self.lint()
        self.assertTrue(any("TC01 covers no AC" in m for m in e), e)

    def test_build_record_must_be_approved(self):
        self.edit(PLAN, "status: approved", "status: draft")
        e, _, _ = self.lint()
        self.assertTrue(any("build record" in m and "not approved" in m for m in e), e)

    def test_build_needs_test_cases(self):
        self.edit(PLAN, "| M01.S02.F01-US01-TC01 | M01.S02.F01-US01-AC01 | frontend unit", "| note | M01.S02.F01-US01-AC01 | frontend unit")
        e, _, _ = self.lint()
        self.assertTrue(any("no test cases" in m for m in e), e)

    def test_build_needs_tasks(self):
        self.edit(PLAN, "```yaml pdlc-tasks", "```yaml notes")
        e, _, _ = self.lint()
        self.assertTrue(any("no tasks" in m for m in e), e)

    def test_build_needs_spec_review(self):
        self.edit(PLAN, "## 0. Specification review", "## 0. Review")
        e, _, _ = self.lint()
        self.assertTrue(any("no specification review" in m for m in e), e)

    def test_plan_without_maps_warns(self):
        p = os.path.join(self.root, "dev/I-001-bulk-invoicing/04-build/M01.S02.F01-US02-plan.md")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write("---\npdlc_step: \"D04\"\ninitiative: I-001\nscope: M01.S02.F01-US02\ndoc_version: 1.0.0\n"
                           "status: draft\ndepends_on: []\nupdated: 2026-10-09\n---\n# Plan\n## Change log\n")
        _, w, _ = self.lint()
        self.assertTrue(any("no Reuse map" in m for m in w), w)


BUILD = "dev/I-001-bulk-invoicing/04-build/M01.S02.F01-US01-plan.md"


class TestFilesTouched(Base):
    def test_blocks_are_parsed(self):
        d = pdlc.Docs(self.root)
        self.assertEqual(len(d.filerecs), 3)
        self.assertEqual({r["_scope"] for r in d.filerecs}, {"M01.S02.F01-US01"})

    def test_built_story_needs_files(self):
        os.remove(os.path.join(self.root, BUILD))
        e, _, _ = self.lint()
        self.assertTrue(any("lists no touched files" in m for m in e), e)

    def test_planned_files_must_be_reconciled(self):
        self.edit(BUILD, "layer: fe, action: add, task: M01.S02.F01-US01-T01, repo: web, state: done",
                  "layer: fe, action: add, task: M01.S02.F01-US01-T01, repo: web, state: planned")
        e, _, _ = self.lint()
        self.assertTrue(any("still 'planned'" in m for m in e), e)

    def test_in_progress_story_may_still_plan(self):
        self.edit(TR, "status: in_review", "status: in_progress")
        self.edit(BUILD, "state: done", "state: planned")
        e, _, _ = self.lint()
        self.assertEqual(e, [])

    def test_bad_layer_and_action(self):
        self.edit(BUILD, "layer: test, action: modify", "layer: ui, action: change")
        e, _, _ = self.lint()
        self.assertTrue(any("layer must be one of" in m for m in e), e)
        self.assertTrue(any("action must be one of" in m for m in e), e)

    def test_unknown_task_and_other_story_task(self):
        self.edit(BUILD, "task: M01.S02.F01-US01-T01, repo: web, state: done, ref: \"PR #41\"}\n- {path: web/src/invoices/useSelection.ts",
                  "task: M01.S02.F01-US01-T09, repo: web, state: done, ref: \"PR #41\"}\n- {path: web/src/invoices/useSelection.ts")
        self.edit(BUILD, "path: web/src/invoices/useSelection.ts, layer: fe, action: add, task: M01.S02.F01-US01-T01",
                  "path: web/src/invoices/useSelection.ts, layer: fe, action: add, task: M01.S02.F01-US02-T01")
        self.edit(PLAN, "  budget: {files: 3, lines: \"+60 / -5\"}\n```", "  budget: {files: 3, lines: \"+60 / -5\"}\n- {id: M01.S02.F01-US02-T01, title: Other story, layer: api, status: backlog}\n```")
        e, _, _ = self.lint()
        self.assertTrue(any("US01-T09 is not in any task file" in m for m in e), e)
        self.assertTrue(any("belongs to another story" in m for m in e), e)

    def test_unplanned_file_warns(self):
        self.edit(BUILD, "repo: web, state: done, ref: \"PR #41\"}\n- {path: web/src/invoices/useSelection.ts",
                  "repo: web, state: unplanned, ref: \"PR #41\"}\n- {path: web/src/invoices/useSelection.ts")
        e, w, _ = self.lint()
        self.assertEqual(e, [])
        self.assertTrue(any("not in the plan" in m for m in w), w)

    def test_shared_path_between_open_stories_warns(self):
        d = os.path.join(self.root, "dev/I-001-bulk-invoicing/04-build")
        open(os.path.join(d, "M01.S02.F01-US02-plan.md"), "w").write(
            "---\npdlc_step: \"D04\"\ninitiative: I-001\nscope: M01.S02.F01-US02\ndoc_version: 1.0.0\n"
            "status: draft\ndepends_on: []\nupdated: 2026-10-10\n---\n# Plan\nRead map Reuse map budget\n"
            "```yaml pdlc-files\n- {path: web/src/invoices/InvoiceList.tsx, layer: fe, action: modify, "
            "task: M01.S02.F01-US02-T01, repo: web, state: planned}\n```\n## Change log\n")
        _, w, _ = self.lint()
        self.assertTrue(any("claimed by several open items" in m for m in w), w)

    def test_trace_story_and_path(self):
        d = pdlc.Docs(self.root)
        text, code = pdlc.trace(d, "M01.S02.F01-US01")
        self.assertEqual(code, 0)
        self.assertIn("web/src/invoices/InvoiceList.tsx", text)
        text, code = pdlc.trace(d, "useSelection.ts")
        self.assertEqual(code, 0)
        self.assertIn("M01.S02.F01-US01", text)
        text, code = pdlc.trace(d, "web/src/invoices/*.tsx")
        self.assertIn("InvoiceList.test.tsx", text)
        _, code = pdlc.trace(d, "nothing/here.ts")
        self.assertEqual(code, 1)

    def test_board_shows_files_column(self):
        board = pdlc.render_board(pdlc.Docs(self.root))
        row = [l for l in board.splitlines() if l.startswith("| 0 | M01.S02.F01-US01 |")][0]
        self.assertTrue(row.rstrip().endswith("| 3 |"), row)

    def test_trace_git_compares_diff(self):
        import subprocess
        repo = self.tmp
        run = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)
        run("init", "-q")
        run("config", "user.email", "t@example.com")
        run("config", "user.name", "t")
        os.makedirs(os.path.join(repo, "web/src/invoices"))
        for f in ("InvoiceList.tsx", "useSelection.ts", "InvoiceList.test.tsx"):
            open(os.path.join(repo, "web/src/invoices", f), "w").write("a\n")
        run("add", "-A")
        run("commit", "-q", "-m", "base")
        for f in ("InvoiceList.tsx", "useSelection.ts", "InvoiceList.test.tsx"):
            open(os.path.join(repo, "web/src/invoices", f), "a").write("b\n")
        old = os.getcwd()
        os.chdir(repo)
        try:
            text, code = pdlc.trace(pdlc.Docs(self.root), "M01.S02.F01-US01", "HEAD")
            self.assertEqual(code, 0, text)
            open(os.path.join(repo, "web/src/invoices", "Extra.ts"), "w").write("x\n")
            run("add", "-A")
            text, code = pdlc.trace(pdlc.Docs(self.root), "M01.S02.F01-US01", "HEAD")
            self.assertEqual(code, 1, text)
            self.assertIn("in diff, not in record: web/src/invoices/Extra.ts", text)
        finally:
            os.chdir(old)


class TestStoryViewIndex(Base):
    def test_story_view_has_every_part(self):
        text, code = pdlc.render_story(pdlc.Docs(self.root), "M01.S02.F01-US01")
        self.assertEqual(code, 0)
        for part in ("## Story", "M01.S02.F01-US01-AC01", "design-refs:start", "## Tasks", "M01.S02.F01-US01-T01",
                     "## Tests", "M01.S02.F01-US01-TC01 | M01.S02.F01-US01-AC01 | Pass", "## Files touched",
                     "web/src/invoices/useSelection.ts", "Needed by: M01.S02.F01-US02"):
            self.assertIn(part, text)
        self.assertNotIn("M01.S02.F01-US02-AC01 (verifies", text)

    def test_story_view_shows_dependencies_queries_and_empty_parts(self):
        text, _ = pdlc.render_story(pdlc.Docs(self.root), "M01.S02.F01-US02")
        self.assertIn("Depends on: M01.S02.F01-US01 (In review)", text)
        self.assertIn("Q-001", text)
        self.assertIn("No files recorded yet.", text)

    def test_unknown_story(self):
        text, code = pdlc.render_story(pdlc.Docs(self.root), "M09.S09.F09-US09")
        self.assertEqual(code, 1)

    def test_story_heading_match_is_exact(self):
        self.edit(STORIES, "### M01.S02.F01-US02 Send", "### M01.S02.F01-US020 Other\ntext\n### M01.S02.F01-US02 Send")
        text, _ = pdlc.render_story(pdlc.Docs(self.root), "M01.S02.F01-US02")
        self.assertIn("Given selected drafts", text)
        self.assertNotIn("US020", text)

    def test_index_orders_by_level_and_counts(self):
        text = pdlc.render_index(pdlc.Docs(self.root), "M01.S02")
        rows = [l for l in text.splitlines() if l.startswith("| 0 |") or l.startswith("| 1 |")]
        self.assertEqual(len(rows), 2)
        self.assertTrue(rows[0].startswith("| 0 | M01.S02.F01-US01 |"))
        self.assertIn("| 1/1 | 1/1 | 3 |", rows[0])
        self.assertIn("| – | – | – |", rows[1])
        self.assertIn("2 stories, 0 done", text)

    def test_index_scope_filter(self):
        text = pdlc.render_index(pdlc.Docs(self.root), "M01.S01")
        self.assertIn("No stories in M01.S01", text)
        text = pdlc.render_index(pdlc.Docs(self.root), "M01.S02.F01-US02")
        self.assertNotIn("| M01.S02.F01-US01 | Select", text)

    def test_board_has_scope_index(self):
        board = pdlc.render_board(pdlc.Docs(self.root))
        self.assertIn("## 10. Stories by scope", board)
        self.assertIn("| 1 | M01.S02.F01-US02 | Send selected invoices |", board)

    def test_cli_story_and_index(self):
        for args in (["story", "M01.S02.F01-US01"], ["index", "--scope", "M01.S02"]):
            self.assertEqual(pdlc.main(args + ["--root", self.root]), 0)
        self.assertEqual(pdlc.main(["story", "M99.S99.F99-US99", "--root", self.root]), 1)


class TestContracts(Base):
    def errs(self):
        return self.lint()[0]

    def warns(self):
        return self.lint()[1]

    def test_sample_has_one_contract_with_two_clients(self):
        docs = pdlc.Docs(self.root)
        c = pdlc.contract_index(docs)["API-002"]
        self.assertEqual([str(x) for x in c["consumers"]], ["web", "ios"])
        self.assertEqual({u["client"] for u in pdlc.contract_users(docs, "API-002")}, {"web", "ios"})
        self.assertEqual(self.errs(), [])

    def test_duplicate_contract_id(self):
        self.edit(CONTRACTS, "- id: API-002", "- id: API-001")
        self.assertTrue(any("API-001 is defined twice" in m for m in self.errs()))

    def test_contract_needs_known_owner_status_version_consumers(self):
        self.edit(CONTRACTS, "owner: M01.S02.F01-US02", "owner: M09.S09.F09-US09")
        self.edit(CONTRACTS, "status: approved\n  owner: M09", "status: live\n  owner: M09")
        self.edit(CONTRACTS, "version: 1\n  status", "version: 0\n  status")
        self.edit(CONTRACTS, "consumers: [web, ios]", "consumers: []")
        e = self.errs()
        for needle in ("is not in the tracker", "status must be one of", "version must be a whole number", "list the consumers"):
            self.assertTrue(any(needle in m for m in e), (needle, e))

    def test_cited_contract_must_exist(self):
        self.edit(FRONTEND, "contract: API-001", "contract: API-077")
        self.assertTrue(any("API-077, which is not in dev/contracts/" in m for m in self.errs()))
        self.assertTrue(any("cites API-077" in m for m in self.errs()))

    def test_frontend_plan_must_cite_a_contract_or_declare_none(self):
        t = open(os.path.join(self.root, FRONTEND)).read()
        t = re.sub(r"```yaml pdlc-uses.*?```", "", t, flags=re.S)
        open(os.path.join(self.root, FRONTEND), "w").write(t)
        self.assertTrue(any("cites no contract" in m for m in self.errs()))
        self.edit(FRONTEND, "## 4. State and data", "```yaml pdlc-uses\n- none: static help page\n```\n## 4. State and data")
        self.assertFalse(any("cites no contract" in m for m in self.errs()))

    def test_none_needs_a_reason(self):
        self.edit(FRONTEND, "- contract: API-001\n  client: web\n  version: 2\n  stories: [M01.S02.F01-US01]\n",
                  "- none: \"\"\n")
        self.assertTrue(any("needs the reason" in m for m in self.errs()))

    def test_contract_change_warns_every_consumer_story(self):
        self.edit(CONTRACTS, "version: 1\n  status: approved\n  owner: M01.S02.F01-US02", "version: 2\n  status: approved\n  owner: M01.S02.F01-US02")
        w = self.warns()
        self.assertTrue(any("web is built against v1, the contract is now v2" in m and "M01.S02.F01-US02" in m for m in w), w)
        self.assertTrue(any("ios is built against v1" in m for m in w), w)
        docs = pdlc.Docs(self.root)
        self.assertIn("(stale)", pdlc.render_contracts(docs))
        self.assertIn("contract is now v2", pdlc.render_story(docs, "M01.S02.F01-US02")[0])

    def test_client_cannot_be_ahead_of_the_registry(self):
        self.edit(FRONTEND, "client: ios\n  version: 1", "client: ios\n  version: 3")
        self.assertTrue(any("built against v3, but the registry is at v1" in m for m in self.errs()))

    def test_draft_contract_blocks_started_consumer(self):
        self.edit(CONTRACTS, "status: approved\n  owner: M01.S02.F01-US02", "status: draft\n  owner: M01.S02.F01-US02")
        self.assertEqual([m for m in self.errs() if "still a draft" in m], [])  # US02 is only ready for dev
        self.edit(TR, "status: ready_for_dev\n    depends_on: [M01.S02.F01-US01]", "status: in_progress\n    depends_on: [M01.S02.F01-US01]")
        self.assertTrue(any("API-002 is still a draft" in m for m in self.errs()))

    def test_unlisted_client_and_missing_consumer(self):
        self.edit(CONTRACTS, "consumers: [web, ios]", "consumers: [web, android]")
        w = self.warns()
        self.assertTrue(any("client 'ios' is not in the contract's consumers" in m for m in w), w)
        self.assertTrue(any("consumer 'android' has no frontend plan" in m for m in w), w)

    def test_deprecated_contract_is_flagged(self):
        self.edit(CONTRACTS, "status: approved\n  owner: M01.S01.F02", "status: deprecated\n  owner: M01.S01.F02")
        w = self.warns()
        self.assertTrue(any("API-001 is deprecated" in m for m in w), w)

    def test_consumer_should_depend_on_the_contract_owner(self):
        self.edit(TR, "owner", "owner") if False else None
        self.edit(CONTRACTS, "owner: M01.S01.F02", "owner: M01.S02.F01-US02")
        w = self.warns()
        self.assertTrue(any("M01.S02.F01-US01 uses API-001" in m and "does not depend on it" in m for m in w), w)

    def test_story_view_shows_contracts_and_cli(self):
        docs = pdlc.Docs(self.root)
        text, _ = pdlc.render_story(docs, "M01.S02.F01-US02")
        self.assertIn("builds API-002 (v1, approved)", text)
        self.assertIn("uses API-002 on ios, built against v1", text)
        self.assertEqual(pdlc.main(["contracts", "--root", self.root]), 0)
        self.assertEqual(pdlc.main(["contracts", "API-002", "--root", self.root]), 0)
        self.assertIn("## 11. Contracts", pdlc.render_board(docs))
        self.assertEqual(pdlc.new_id(docs, "api"), "API-003")

    def test_next_routes_backend_then_frontend_then_build(self):
        self.edit(TR, "status: in_review", "status: ready_for_dev")
        os.remove(os.path.join(self.root, PLAN))
        os.remove(os.path.join(self.root, BACKEND))
        step = lambda: pdlc.compute_next(pdlc.Docs(self.root), "dev")["dev"][0][0]
        self.assertEqual(step(), "dev-02-backend")
        open(os.path.join(self.root, BACKEND), "w").write(
            '---\npdlc_step: "D02"\ninitiative: I-001\nscope: M01.S02\ndoc_version: 1.0.0\nstatus: approved\n'
            'depends_on: []\nopen_items: 0\nblocking: []\nupdated: 2026-10-06\n---\n# Backend\n## Change log\n')
        os.rename(os.path.join(self.root, FRONTEND), os.path.join(self.root, FRONTEND + ".off"))
        self.assertEqual(step(), "dev-03-frontend")
        os.rename(os.path.join(self.root, FRONTEND + ".off"), os.path.join(self.root, FRONTEND))
        self.assertEqual(step(), "dev-04-code-plan-build")

    def test_na_skips_a_step(self):
        os.remove(os.path.join(self.root, FRONTEND))
        os.remove(os.path.join(self.root, PLAN))
        self.edit(TR, "status: in_review", "status: ready_for_dev")
        self.edit(TR, "      - id: M01.S02\n", '      - id: M01.S02\n        na: {D03: "api only"}\n')
        nx = pdlc.compute_next(pdlc.Docs(self.root), "dev")["dev"]
        self.assertEqual(nx[0][0], "dev-04-code-plan-build", nx)


class TestLevelsNextIds(Base):
    def test_levels(self):
        level, cycles = pdlc.compute_levels(pdlc.Docs(self.root))
        self.assertEqual(cycles, [])
        self.assertEqual(level["M01.S02.F01-US02"], 1)
        self.assertEqual(level["M01.S02.F01-US01"], 0)

    def test_done_dependency_lowers_level(self):
        self.edit(TR, "status: in_review", "status: done")
        level, _ = pdlc.compute_levels(pdlc.Docs(self.root))
        self.assertEqual(level["M01.S02.F01-US02"], 0)
        nx = pdlc.compute_next(pdlc.Docs(self.root), "dev")["dev"]
        self.assertIn(("dev-04-code-plan-build", "M01.S02.F01-US02"), [(a, b) for a, b, _ in nx])

    def test_next_goes_straight_to_build(self):
        self.edit(TR, "status: in_review", "status: ready_for_dev")
        os.remove(os.path.join(self.root, PLAN))
        nx = pdlc.compute_next(pdlc.Docs(self.root), "dev")["dev"]
        self.assertEqual(nx[0][:2], ("dev-04-code-plan-build", "M01.S02.F01-US01"), nx)
        steps = {a for a, _, _ in nx}
        self.assertFalse(steps & {"dev-03-build-tasks", "dev-05-test-qa"}, steps)

    def test_next_new_initiative_starts_at_the_prd(self):
        self.edit(TR, "initiatives:\n", "initiatives:\n  - {id: I-002, title: Other, slug: other, status: in_definition, scopes: []}\n")
        nx = pdlc.compute_next(pdlc.Docs(self.root), "product")["product"]
        self.assertIn(("product-02-prd", "I-002"), [(a, b) for a, b, _ in nx])
        self.assertNotIn("product-01-feature-brainstorm", {a for a, _, _ in nx})

    def test_g04_design_system_file_is_valid(self):
        d = os.path.join(self.root, "design")
        open(os.path.join(d, "04-design-system.md"), "w").write(
            '---\npdlc_step: "G04"\nscope: product\ndoc_version: 1.0.0\nstatus: draft\n'
            'depends_on: [design/00-design-setup.md@1.0.0]\nopen_items: 0\nblocking: []\n'
            'updated: 2026-10-18\n---\n# Design system: Ledgerly\n')
        e, w, s = self.lint()
        self.assertEqual(e, [])

    def test_next_suggests_g04_only_when_planned(self):
        nx = pdlc.compute_next(pdlc.Docs(self.root), "design")["design"]
        self.assertFalse(any(x == "design-04-design-system" for x, _, _ in nx), nx)
        self.edit(TR, "  design_stage: true\n", "  design_stage: true\n  design_system: planned\n")
        nx = pdlc.compute_next(pdlc.Docs(self.root), "design")["design"]
        self.assertTrue(any(x == "design-04-design-system" for x, _, _ in nx), nx)

    def test_foundation_gate_blocks_g02_in_next(self):
        # Create without foundation → G04 Phase 0, never story-level G02.
        self.edit(TR, "  design_stage: true\n",
                  "  design_stage: true\n  design_system: create\n  design_system_foundation: pending\n")
        self.edit(TR, "    status: ready_for_dev\n", "    status: in_design\n")
        d = os.path.join(self.root, "design")
        open(os.path.join(d, "04-design-system.md"), "w").write(
            '---\npdlc_step: "G04"\nscope: product\ndoc_version: 1.0.0\nstatus: approved\n'
            'depends_on: [design/00-design-setup.md@1.0.0]\nopen_items: 0\nblocking: []\n'
            'updated: 2026-10-18\n---\n# Design system\n')
        nx = pdlc.compute_next(pdlc.Docs(self.root), "design")["design"]
        self.assertTrue(
            any(x == "design-04-design-system" and "foundation" in why for x, _, why in nx), nx)
        self.assertFalse(any(x == "design-02-screen-mockups" for x, _, _ in nx), nx)
        # Opening the gate clears the foundation blocker from next.
        self.edit(TR, "  design_system_foundation: pending\n",
                  "  design_system_foundation: approved\n")
        nx = pdlc.compute_next(pdlc.Docs(self.root), "design")["design"]
        self.assertFalse(
            any(x == "design-04-design-system" and "foundation" in why for x, _, why in nx), nx)

    def test_foundation_gate_lint_errors_when_g02_early(self):
        self.edit(TR, "  design_stage: true\n",
                  "  design_stage: true\n  design_system: refine\n")
        # Sample already has a G02 mockups file — gate must flag it.
        e, w, _ = self.lint()
        self.assertTrue(
            any("foundation gate" in m or "design_system_foundation" in m for m in e), e)

    def test_next_product_when_stories_draft(self):
        self.edit(STORIES, "status: approved", "status: draft")
        nx = pdlc.compute_next(pdlc.Docs(self.root), "product")["product"]
        self.assertTrue(any(s == "product-04-user-stories" for s, _, _ in nx), nx)

    def test_new_ids(self):
        d = pdlc.Docs(self.root)
        self.assertEqual(pdlc.new_id(d, "story", "M01.S02.F01"), "M01.S02.F01-US03")
        self.assertEqual(pdlc.new_id(d, "ec", "M01.S02.F01"), "M01.S02.F01-EC02")
        self.assertEqual(pdlc.new_id(d, "dec"), "DEC-002")
        self.assertEqual(pdlc.new_id(d, "module"), "M02")
        self.assertEqual(pdlc.new_id(d, "sub-module", "M01"), "M01.S03")

    def test_board_renders(self):
        self.edit(TR, "      - id: M01.S02\n", '      - id: M01.S02\n        na: {D03: "api only"}\n')
        text = pdlc.render_board(pdlc.Docs(self.root))
        self.assertIn("## 2. Initiative board", text)
        self.assertIn("| D02 | D03 | Built |", text)
        self.assertIn("n/a (api only)", text)
        self.assertIn("1/2 built", text)

    def test_fix_writes_levels_in_place(self):
        before = open(os.path.join(self.root, TR)).read()
        self.edit(TR, "dep_level: 1", "dep_level: 5")
        d = pdlc.Docs(self.root)
        pdlc.run_lint(d, fix=True)
        after = open(os.path.join(self.root, TR)).read()
        self.assertIn("# tracker.yaml", after)
        self.assertIn("dep_level: 1", after)
        e, w, _ = self.lint()
        self.assertEqual(e, [])
        self.assertFalse(any("dep_level" in m for m in w), w)
        self.assertIn("{id: TD-001,", after)


class TestMiniYaml(unittest.TestCase):
    def test_matches_pyyaml(self):
        if not pdlc._yaml:
            self.skipTest("PyYAML not installed")
        texts = [open(os.path.join(SAMPLE, "tracker.yaml")).read()]
        for dp, _, fns in os.walk(SAMPLE):
            for fn in fns:
                if fn.endswith(".md") and fn != "tracker.md":
                    t = open(os.path.join(dp, fn)).read()
                    m = re.match(r"^---\s*\n(.*?)\n---", t, re.S)
                    if m:
                        texts.append(m.group(1))
                    for blk in re.findall(r"```ya?ml pdlc-tasks\s*\n(.*?)```", t, re.S):
                        texts.append(blk)
        norm = lambda o: {k: norm(v) for k, v in o.items()} if isinstance(o, dict) else \
            [norm(v) for v in o] if isinstance(o, list) else (o.isoformat() if hasattr(o, "isoformat") else o)
        for t in texts:
            self.assertEqual(pdlc._mini_load(t), norm(pdlc._yaml.safe_load(t)), t[:80])

    def test_dump_roundtrip(self):
        data = pdlc._mini_load(open(os.path.join(SAMPLE, "tracker.yaml")).read())
        self.assertEqual(pdlc._mini_load(pdlc.ydump(data)), data)


if __name__ == "__main__":
    unittest.main()
