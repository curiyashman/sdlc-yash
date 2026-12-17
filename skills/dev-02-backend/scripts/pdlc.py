#!/usr/bin/env python3
"""pdlc.py: checks and views for a product's PDLC docs (Product, Design, Development,
QA, Deployment, Security chain).

Commands (run from anywhere; --root is the product's docs path, default docs/pdlc):
  lint     [--fix] [--strict]  validate headers, upstream versions, IDs, citations, dependencies,
                               queries, handoff, upstream-ready story deps, and design references.
                               --fix writes dep levels.
  board                        regenerate tracker.md from tracker.yaml and the file headers.
  next     [--team product|design|dev|qa|deploy|security]   the next steps and scopes, by dependency.
  new-id   KIND [PARENT]       the next free ID (initiative, module, sub-module, feature, story,
                               task, subtask, fr, br, nfr, ec, ac, ev, sc, fl, tc, api, evt, bug, query,
                               cr, dec, hf, td, upg, spk, chr).
  open                         every Open item and query in one view.
  story    ID                  one story in one view: card, acceptance criteria, design references,
                               tasks, tests, files touched, queries, and bugs.
  index    [--scope ID]        stories of a scope (or all) by dependency level, with status, depth,
                               fix version, tasks, tests, and files.
  contracts [ID]               the API and event contracts (dev/contracts/): version, status, owner,
                               consumers, and which client is built against which version.
  trace    TARGET [--git REF]  files touched by a story (or bug, maintenance item), or the stories
                               that touched a file path. --git compares a story's files with
                               `git diff --name-only REF` (for example main...HEAD).

Python 3.8+. Uses PyYAML when installed, otherwise a built-in reader for the subset the chain uses.
Exit code: 0 clean, 1 errors, 2 usage problem.
"""
import argparse
import fnmatch
import os
import re
import subprocess
import sys
from datetime import date

VERSION = "2.0.0"

ROLES = ["backlog", "in_definition", "in_design", "ready_for_dev", "in_progress",
         "in_review", "in_qa", "done", "released", "blocked", "removed"]
DONE_ROLES = {"done", "released", "removed"}
BUILT_ROLES = {"in_review", "in_qa", "done", "released"}
HANDED_OFF_ROLES = {"ready_for_dev", "in_progress", "in_review", "in_qa", "done", "released"}
# Stories in these statuses may only depend on handed-off stories or shipped map items.
UPSTREAM_GATE_STATUSES = {"ready_for_dev", "in_progress", "in_review", "in_qa"}
SHIPPED_ROLES = {"done", "released"}

H2 = r"\d{2,}"
H3 = r"\d{3,}"
ID_RE = {
    "initiative": rf"I-{H3}",
    "module": rf"M{H2}",
    "sub-module": rf"M{H2}\.S{H2}",
    "feature": rf"M{H2}\.S{H2}\.F{H2}",
    "story": rf"M{H2}\.S{H2}\.F{H2}-US{H2}",
    "task": rf"M{H2}\.S{H2}\.F{H2}-US{H2}-T{H2}",
    "subtask": rf"M{H2}\.S{H2}\.F{H2}-US{H2}-T{H2}-ST{H2}",
    "bug": rf"BUG-{H3}",
    "hotfix": rf"HF-{H3}",
    "tech_debt": rf"TD-{H3}",
    "upgrade": rf"UPG-{H3}",
    "spike": rf"SPK-{H3}",
    "chore": rf"CHR-{H3}",
    "query": rf"Q-{H3}",
    "cr": rf"CR-{H3}",
    "dec": rf"DEC-{H3}",
}
PARENT_TYPE = {"sub-module": "module", "feature": "sub-module", "story": "feature",
               "task": "story", "subtask": "task"}
MAINT_TYPES = {"hotfix", "tech_debt", "upgrade", "spike", "chore"}
ITEM_TYPES = set(ID_RE) - {"query", "cr", "dec", "task", "subtask"}

CONTRACT_ID = rf"(?:API|EVT)-{H3}"
SCOPE = rf"M{H2}(?:\.S{H2}(?:\.F{H2})?)?"
FEAT = rf"M{H2}\.S{H2}\.F{H2}"
STORY = rf"{FEAT}-US{H2}"
# citation kind -> (regex, owner path test)
CITE = {
    "FR": (rf"\b{FEAT}-FR{H2}\b", lambda p: p.endswith("/02-prd.md")),
    "BR": (rf"\b{FEAT}-BR{H2}\b", lambda p: p.endswith("/02-prd.md")),
    "EC": (rf"\b{FEAT}-EC{H2}\b", lambda p: "/04-stories/" in p),
    "AC": (rf"\b{STORY}-AC{H2}\b", lambda p: "/04-stories/" in p),
    "US": (rf"\b{STORY}\b(?!-(?:AC|T){H2})", lambda p: "/04-stories/" in p),
    "SC": (rf"\b{SCOPE}-SC{H2}\b", lambda p: "/03-ux/" in p),
    "FL": (rf"\b{SCOPE}-FL{H2}\b", lambda p: "/03-ux/" in p),
    "TC": (rf"\b{STORY}-TC{H2}\b",
           lambda p: "/04-build/" in p or "/01-test-plan/" in p or p.startswith("qa/")
           or p.startswith("dev/releases/")),
    "NFR": (rf"\bI-{H3}-NFR{H2}\b", lambda p: p.endswith("/02-prd.md")),
    "EV": (rf"\b{FEAT}-EV{H2}\b", lambda p: "/04-stories/" in p),
    "API": (rf"\b{CONTRACT_ID}\b", lambda p: p.startswith("dev/contracts/")),
}
STEP_ORDER = [
    "P00", "P02", "P03", "P04", "P05", "P06", "P07",
    "G00", "G01", "G02", "G04",
    "D00", "D01", "D02", "D03", "D04", "D05", "D06", "D07",
    "Q00", "Q01", "Q02", "Q03", "Q04",
    "O00", "O01", "O02", "O03", "O04", "O05",
    "S00", "S01", "S02", "S03", "S04", "S05",
    "DEC",
]
REQUIRED_KEYS = ["pdlc_step", "scope", "doc_version", "status", "depends_on", "updated"]
SKILL = {
    "P00": "product-00-product-context",
    "P02": "product-02-prd", "P03": "product-03-ux-flows", "P04": "product-04-user-stories",
    "P05": "product-05-change-request", "P06": "product-06-project-tracker",
    "P07": "product-07-launch", "G00": "design-00-design-setup",
    "G01": "design-01-sitemap-flows", "G02": "design-02-screen-mockups",
    "G04": "design-04-design-system", "D00": "dev-00-dev-setup", "D01": "dev-01-tech-design",
    "D02": "dev-02-backend", "D03": "dev-03-frontend", "D04": "dev-04-code-plan-build",
    "D05": "dev-05-test-qa", "D06": "dev-06-deploy", "D07": "dev-07-maintenance",
    "Q00": "qa-00-qa-setup", "Q01": "qa-01-test-plan", "Q02": "qa-02-test-execution",
    "Q03": "qa-03-release-signoff", "Q04": "qa-04-nonfunctional-testing",
    "O00": "deploy-00-deploy-setup", "O01": "deploy-01-environments", "O02": "deploy-02-pipeline",
    "O03": "deploy-03-release", "O04": "deploy-04-observability-sre",
    "O05": "deploy-05-incident-response",
    "S00": "sec-00-engagement-scope", "S01": "sec-01-attack-surface",
    "S02": "sec-02-vulnerability-assessment", "S03": "sec-03-privacy-compliance-audit",
    "S04": "sec-04-audit-report-remediation", "S05": "sec-05-retest-signoff",
}
TEAM_OF = {
    "P": "product", "G": "design", "D": "dev",
    "Q": "qa", "O": "deploy", "S": "security",
}
FILE_LAYERS = {"db", "be", "fe", "shared", "test", "config"}
FILE_ACTIONS = {"add", "modify", "delete"}
FILE_STATES = {"planned", "done", "unplanned", "dropped"}
# Item types whose build record must list the files they touched once built (a spike may touch none).
FILES_REQUIRED_TYPES = {"story", "bug"} | (MAINT_TYPES - {"spike"})
CONTRACT_STATES = {"draft", "approved", "deprecated"}
STARTED_ROLES = {"in_progress", "in_review", "in_qa", "done", "released"}
NEXT_TEAMS = ("product", "design", "dev", "qa", "deploy", "security")


def team_of_step(step):
    if not step:
        return "dev"
    return TEAM_OF.get(str(step)[0], "dev")

# ---------------------------------------------------------------- YAML

try:
    import yaml as _yaml  # type: ignore
except Exception:  # pragma: no cover
    _yaml = None
if os.environ.get("PDLC_NO_YAML"):
    _yaml = None


def _scalar(s):
    s = s.strip()
    if s == "" or s in ("~", "null"):
        return None
    if s[0] in "\"'" and s[-1] == s[0] and len(s) >= 2:
        return s[1:-1]
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        return [] if not inner else [_scalar(x) for x in _split_flow(inner)]
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        out = {}
        for part in _split_flow(inner):
            if ":" in part:
                k, v = part.split(":", 1)
                out[k.strip().strip("\"'")] = _scalar(v)
        return out
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def _split_flow(s):
    parts, depth, cur, q = [], 0, "", None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
            continue
        cur += ch
    if cur.strip():
        parts.append(cur)
    return parts


def _strip_comment(line):
    out, q = "", None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            break
        out += ch
    return out.rstrip()


def _mini_load(text):
    lines = []
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if line.strip():
            lines.append((len(line) - len(line.lstrip(" ")), line.strip()))
    pos = [0]

    def block(indent):
        if pos[0] >= len(lines):
            return None
        if lines[pos[0]][1].startswith("- ") or lines[pos[0]][1] == "-":
            return seq(lines[pos[0]][0])
        return mapping(lines[pos[0]][0])

    def mapping(indent):
        out = {}
        while pos[0] < len(lines):
            ind, txt = lines[pos[0]]
            if ind < indent or txt.startswith("- "):
                break
            if ind > indent:
                raise ValueError("bad indent: " + txt)
            key, _, rest = txt.partition(":")
            pos[0] += 1
            key = key.strip().strip("\"'")
            if rest.strip():
                out[key] = _scalar(rest)
            elif pos[0] < len(lines) and lines[pos[0]][0] > ind:
                out[key] = block(lines[pos[0]][0])
            elif pos[0] < len(lines) and lines[pos[0]][0] == ind and lines[pos[0]][1].startswith("- "):
                out[key] = seq(ind)
            else:
                out[key] = None
        return out

    def seq(indent):
        out = []
        while pos[0] < len(lines):
            ind, txt = lines[pos[0]]
            if ind != indent or not (txt.startswith("- ") or txt == "-"):
                break
            body = txt[2:].strip() if txt != "-" else ""
            if not body:
                pos[0] += 1
                out.append(block(lines[pos[0]][0]) if pos[0] < len(lines) and lines[pos[0]][0] > ind else None)
            elif re.match(r"^[\w\-\"']+\s*:(\s|$)", body) and not body.startswith(("[", "{")):
                # mapping item: rewrite the line as a mapping at indent+2
                lines[pos[0]] = (ind + 2, body)
                out.append(mapping(ind + 2))
            else:
                pos[0] += 1
                out.append(_scalar(body))
        return out

    return block(0) if lines else None


def yload(text):
    if _yaml:
        return _yaml.safe_load(text)
    return _mini_load(text)


def _ydump_value(v, indent):
    pad = " " * indent
    if isinstance(v, dict):
        if not v:
            return " {}\n"
        out = "\n"
        for k, x in v.items():
            out += f"{pad}{k}:" + _ydump_value(x, indent + 2)
        return out
    if isinstance(v, list):
        if not v:
            return " []\n"
        if all(not isinstance(x, (dict, list)) for x in v):
            return " [" + ", ".join(_yq(x) for x in v) + "]\n"
        out = "\n"
        for x in v:
            if isinstance(x, dict) and x:
                first = True
                for k, y in x.items():
                    lead = f"{pad}- " if first else f"{pad}  "
                    out += f"{lead}{k}:" + _ydump_value(y, indent + 4)
                    first = False
            else:
                out += f"{pad}-" + _ydump_value(x, indent + 2)
        return out
    return " " + _yq(v) + "\n"


def _yq(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    s = str(v)
    if s == "" or re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) or s.strip() != s or s in ("true", "false", "null"):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def ydump(obj):
    out = ""
    for k, v in obj.items():
        out += f"{k}:" + _ydump_value(v, 2)
    return out

# ---------------------------------------------------------------- model


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append((where, msg))

    def warn(self, where, msg):
        self.warnings.append((where, msg))


def semver(v):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(v or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


class Docs:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.files = {}      # rel path -> {"fm": dict|None, "body": str, "text": str}
        self.tracker = {}
        self.tracker_path = os.path.join(self.root, "tracker.yaml")
        self.tasks = []      # task dicts with "_file"
        self.filerecs = []   # pdlc-files entries with "_file" and "_scope"
        self.contracts = []  # pdlc-contracts entries in dev/contracts/, with "_file"
        self.uses = []       # pdlc-uses entries in 03-frontend files, with "_file" and "_scope"
        self.load()

    def load(self):
        for dp, dns, fns in os.walk(self.root):
            dns[:] = [d for d in dns if not d.startswith(".") and d not in ("node_modules",)]
            for fn in fns:
                if not fn.endswith(".md") or fn == "tracker.md":
                    continue
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, self.root).replace(os.sep, "/")
                with open(full, encoding="utf-8") as f:
                    text = f.read()
                fm, body = None, text
                m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
                if m:
                    try:
                        fm = yload(m.group(1)) or {}
                    except Exception as e:  # noqa
                        fm = {"_error": str(e)}
                    body = text[m.end():]
                self.files[rel] = {"fm": fm, "body": body, "text": text}
                if rel.startswith("dev/contracts/"):
                    self._blocks("pdlc-contracts", body, rel, "", self.contracts)
                if "/03-frontend/" in "/" + rel:
                    self._blocks("pdlc-uses", body, rel, str((fm or {}).get("scope") or ""), self.uses)
                if "/04-build/" in "/" + rel:
                    for blk in re.findall(r"```ya?ml pdlc-tasks\s*\n(.*?)```", body, re.S):
                        try:
                            data = yload(blk) or []
                        except Exception as e:  # noqa
                            self.tasks.append({"_file": rel, "_error": str(e)})
                            continue
                        for t in data if isinstance(data, list) else []:
                            if isinstance(t, dict):
                                t["_file"] = rel
                                self.tasks.append(t)
                    scope = str((fm or {}).get("scope") or "")
                    if not scope:
                        m2 = re.match(rf"({STORY}|BUG-{H3}|HF-{H3}|TD-{H3}|UPG-{H3}|SPK-{H3}|CHR-{H3})", fn)
                        scope = m2.group(1) if m2 else ""
                    for blk in re.findall(r"```ya?ml pdlc-files\s*\n(.*?)```", body, re.S):
                        try:
                            data = yload(blk) or []
                        except Exception as e:  # noqa
                            self.filerecs.append({"_file": rel, "_scope": scope, "_error": str(e)})
                            continue
                        for t in data if isinstance(data, list) else []:
                            if isinstance(t, dict):
                                t["_file"] = rel
                                t["_scope"] = scope
                                self.filerecs.append(t)
        if os.path.exists(self.tracker_path):
            with open(self.tracker_path, encoding="utf-8") as f:
                self.tracker = yload(f.read()) or {}
        for k in ("initiatives", "items", "queries", "versions", "change_requests", "sprints"):
            if not isinstance(self.tracker.get(k), list):
                self.tracker[k] = self.tracker.get(k) or []
        self.tracker.setdefault("config", {})

    @staticmethod
    def _blocks(tag, body, rel, scope, out):
        for blk in re.findall(rf"```ya?ml {tag}\s*\n(.*?)```", body, re.S):
            try:
                data = yload(blk) or []
            except Exception as e:  # noqa
                out.append({"_file": rel, "_scope": scope, "_error": str(e)})
                continue
            for t in data if isinstance(data, list) else []:
                if isinstance(t, dict):
                    t["_file"] = rel
                    t["_scope"] = scope
                    out.append(t)

    # convenience
    @property
    def items(self):
        return [i for i in self.tracker["items"] if isinstance(i, dict)]

    def item_index(self):
        idx = {}
        for i in self.items:
            idx[str(i.get("id"))] = i
        for t in self.tasks:
            if "id" in t:
                idx[str(t["id"])] = dict(t, type="task")
                for st in t.get("subtasks") or []:
                    if isinstance(st, dict) and "id" in st:
                        idx[str(st["id"])] = dict(st, type="subtask", parent=t["id"])
        return idx

    def chain_docs(self):
        return {p: d for p, d in self.files.items() if d["fm"] and "pdlc_step" in d["fm"]}

    def design_stage(self):
        cfg = self.tracker.get("config") or {}
        if "design_stage" in cfg:
            return bool(cfg["design_stage"])
        d = self.files.get("design/00-design-setup.md")
        return bool(d and d["fm"] and d["fm"].get("status") == "approved")

    def design_system_mode(self):
        """Return config.design_system as a lowercase string, or '' if unset."""
        cfg = self.tracker.get("config") or {}
        return str(cfg.get("design_system") or "").strip().lower()

    def design_foundation_gate_required(self):
        """True when story-level G02 must wait on design_system_foundation."""
        return self.design_system_mode() in ("planned", "create", "refine")

    def design_foundation_ready(self):
        """True when G02 may run under the foundation gate rules."""
        mode = self.design_system_mode()
        if mode in ("", "none", "adopt"):
            return True
        if not self.design_foundation_gate_required():
            return True
        cfg = self.tracker.get("config") or {}
        if str(cfg.get("design_system_foundation") or "").strip().lower() == "approved":
            return True
        # Adopt-shaped proposals sometimes only set design_system: adopt without the flag.
        return mode == "adopt"

    def qa_stage(self):
        cfg = self.tracker.get("config") or {}
        if "qa_stage" in cfg:
            return bool(cfg["qa_stage"])
        d = self.files.get("qa/00-qa-setup.md")
        return bool(d and d["fm"] and d["fm"].get("status") == "approved")

    def deploy_stage(self):
        cfg = self.tracker.get("config") or {}
        if "deploy_stage" in cfg:
            return bool(cfg["deploy_stage"])
        d = self.files.get("deploy/00-deploy-setup.md")
        return bool(d and d["fm"] and d["fm"].get("status") == "approved")

    def security_stage(self):
        cfg = self.tracker.get("config") or {}
        if "security_stage" in cfg:
            return bool(cfg["security_stage"])
        # Any approved engagement scope turns the stage on when the flag is unset.
        for p, d in self.files.items():
            if p.startswith("security/") and p.endswith("00-engagement.md"):
                fm = d.get("fm") or {}
                if fm.get("status") == "approved" and str(fm.get("pdlc_step")) == "S00":
                    return True
        return False

    def status_name(self, role):
        names = (self.tracker.get("config") or {}).get("statuses") or {}
        return names.get(role, role)

    def find(self, step, initiative=None, scope=None):
        for p, d in sorted(self.chain_docs().items()):
            fm = d["fm"]
            if str(fm.get("pdlc_step")) != step:
                continue
            if initiative is not None and str(fm.get("initiative", "")) != initiative:
                continue
            if scope is not None and str(fm.get("scope", "")) != scope:
                continue
            return p, fm
        return None, None

    def scopes(self):
        out = []
        for ini in self.tracker["initiatives"]:
            if not isinstance(ini, dict):
                continue
            for s in ini.get("scopes") or []:
                if isinstance(s, dict) and s.get("id"):
                    out.append((str(ini.get("id")), s))
        return out


# ---------------------------------------------------------------- checks

def stale_map(docs, rep=None):
    """path -> list of (dep, pinned, current) for MAJOR/MINOR moves."""
    stale = {}
    for p, d in docs.chain_docs().items():
        deps = d["fm"].get("depends_on") or []
        if isinstance(deps, str):
            deps = [deps]
        for dep in deps:
            dep = str(dep)
            if "@" not in dep:
                if rep:
                    rep.err(p, f"depends_on entry without @version: {dep}")
                continue
            path, ver = dep.rsplit("@", 1)
            path = path.strip()
            tgt = docs.files.get(path)
            if tgt is None:
                if rep:
                    rep.err(p, f"depends_on points to a missing file: {path}")
                continue
            cur = semver((tgt["fm"] or {}).get("doc_version"))
            pin = semver(ver)
            if not pin or not cur:
                if rep:
                    rep.err(p, f"bad version in depends_on or upstream header: {dep}")
                continue
            if pin > cur:
                if rep:
                    rep.err(p, f"pins {path}@{ver} but that file is at {'.'.join(map(str, cur))}")
            elif pin[:2] < cur[:2]:
                stale.setdefault(p, []).append((path, ver, ".".join(map(str, cur))))
    return stale


def check_headers(docs, rep):
    for p, d in docs.files.items():
        top = p.split("/")[0]
        if top not in ("product", "design", "dev", "decisions"):
            continue
        fm = d["fm"]
        if fm is None:
            rep.err(p, "no front matter header")
            continue
        if "_error" in fm:
            rep.err(p, f"header is not valid YAML: {fm['_error']}")
            continue
        for k in REQUIRED_KEYS:
            if k not in fm:
                rep.err(p, f"header is missing '{k}'")
        step = str(fm.get("pdlc_step", ""))
        if step and step not in STEP_ORDER:
            rep.err(p, f"unknown pdlc_step '{step}'")
        if fm.get("status") not in ("draft", "approved", "superseded"):
            rep.err(p, f"status must be draft, approved, or superseded (is '{fm.get('status')}')")
        if not semver(fm.get("doc_version")):
            rep.err(p, f"doc_version must be MAJOR.MINOR.PATCH (is '{fm.get('doc_version')}')")
        if step in ("P02", "P03", "P04", "G01", "G02", "D01", "D02", "D03") and \
                not (step == "D01" and p == "dev/architecture.md") and \
                not p.startswith("dev/contracts/") and not fm.get("initiative"):
            rep.err(p, "header is missing 'initiative'")
        if "Change log" not in d["body"]:
            rep.warn(p, "no Change log section")
        bl = fm.get("blocking") or []
        if bl and not fm.get("open_items"):
            rep.err(p, "lists blocking items but open_items is 0")


def check_ids(docs, rep):
    seen = {}
    idx = {}
    for i in docs.items:
        iid, typ = str(i.get("id", "")), i.get("type")
        if not iid:
            rep.err("tracker.yaml", f"item without id: {i}")
            continue
        if typ not in ITEM_TYPES:
            rep.err("tracker.yaml", f"{iid}: unknown type '{typ}'")
        elif not re.fullmatch(ID_RE[typ], iid):
            rep.err("tracker.yaml", f"{iid}: ID does not match type '{typ}'")
        if iid in seen:
            rep.err("tracker.yaml", f"{iid}: duplicate ID")
        seen[iid] = True
        idx[iid] = i
        st = i.get("status")
        if st not in ROLES:
            rep.err("tracker.yaml", f"{iid}: status '{st}' is not a role ({', '.join(ROLES)})")
        if typ in PARENT_TYPE:
            par = str(i.get("parent", ""))
            if not par:
                rep.err("tracker.yaml", f"{iid}: no parent")
            elif not iid.startswith(par):
                rep.err("tracker.yaml", f"{iid}: ID does not sit under parent {par}")
            elif par not in idx and par not in {str(x.get('id')) for x in docs.items}:
                rep.err("tracker.yaml", f"{iid}: parent {par} is not in the tracker")
        if typ == "story" and not i.get("scope"):
            rep.err("tracker.yaml", f"{iid}: story without scope")
        src = i.get("source")
        if src:
            sp = str(src).split("@")[0]
            if sp not in docs.files:
                rep.err("tracker.yaml", f"{iid}: source file not found: {sp}")
            elif typ in ("story", "feature") and iid not in docs.files[sp]["text"]:
                rep.err("tracker.yaml", f"{iid}: not found in its source file {sp}")
        elif typ not in ("module", "sub-module", "feature") or st not in ("released", "removed"):
            if typ != "initiative":
                rep.warn("tracker.yaml", f"{iid}: no source")
    for t in docs.tasks:
        if "_error" in t:
            rep.err(t["_file"], f"pdlc-tasks block is not valid YAML: {t['_error']}")
            continue
        tid = str(t.get("id", ""))
        if not re.fullmatch(ID_RE["task"], tid):
            rep.err(t["_file"], f"task ID '{tid}' is not a task ID")
            continue
        if tid in seen:
            rep.err(t["_file"], f"{tid}: duplicate ID")
        seen[tid] = True
        story = tid.rsplit("-T", 1)[0]
        if story not in idx:
            rep.err(t["_file"], f"{tid}: its story {story} is not in the tracker")
        if t.get("status") not in ROLES:
            rep.err(t["_file"], f"{tid}: status '{t.get('status')}' is not a role")
        for st in t.get("subtasks") or []:
            sid = str((st or {}).get("id", ""))
            if not re.fullmatch(ID_RE["subtask"], sid) or not sid.startswith(tid + "-ST"):
                rep.err(t["_file"], f"{sid}: not a sub-task ID under {tid}")
            if sid in seen:
                rep.err(t["_file"], f"{sid}: duplicate ID")
            seen[sid] = True
    for key, prefix in (("queries", "query"), ("change_requests", "cr")):
        for q in docs.tracker.get(key) or []:
            qid = str((q or {}).get("id", ""))
            if not re.fullmatch(ID_RE[prefix], qid):
                rep.err("tracker.yaml", f"{key}: bad ID '{qid}'")
            if qid in seen:
                rep.err("tracker.yaml", f"{qid}: duplicate ID")
            seen[qid] = True
    # gaps
    groups = {}
    for iid in seen:
        m = re.fullmatch(r"(.*?)(\d+)", iid)
        if m:
            groups.setdefault(m.group(1), []).append(int(m.group(2)))
    for pre, nums in groups.items():
        nums = sorted(nums)
        missing = sorted(set(range(1, nums[-1] + 1)) - set(nums))
        if missing:
            rep.warn("ids", f"{pre}: numbers {missing} are missing; removed items stay with status removed, IDs are never reused")


def dep_graph(docs, rep=None):
    idx = docs.item_index()
    graph = {}
    for iid, i in idx.items():
        deps = i.get("depends_on") or []
        if isinstance(deps, str):
            deps = [deps]
        graph[iid] = [str(d) for d in deps]
        if rep:
            for d in graph[iid]:
                if d not in idx:
                    rep.err("dependencies", f"{iid} depends on {d}, which is not in the tracker or a task block")
    return idx, graph


def compute_levels(docs, rep=None):
    idx, graph = dep_graph(docs, rep)
    WHITE, GREY, BLACK = 0, 1, 2
    color, level, cycles = {}, {}, []

    def visit(n, stack):
        color[n] = GREY
        stack.append(n)
        lv = 0
        for d in graph.get(n, []):
            if d not in idx:
                continue
            if color.get(d, WHITE) == GREY:
                cycles.append(stack[stack.index(d):] + [d])
                continue
            if color.get(d, WHITE) == WHITE:
                visit(d, stack)
            if idx[d].get("status") not in DONE_ROLES:
                lv = max(lv, level.get(d, 0) + 1)
        level[n] = lv
        color[n] = BLACK
        stack.pop()

    for n in sorted(idx):
        if color.get(n, WHITE) == WHITE:
            visit(n, [])
    if rep:
        for c in cycles:
            rep.err("dependencies", "cycle: " + " -> ".join(c))
    return level, cycles


def check_levels(docs, rep, fix):
    level, cycles = compute_levels(docs, rep)
    changed = {}
    for i in docs.items:
        iid = str(i.get("id"))
        if iid in level and i.get("status") not in DONE_ROLES:
            if i.get("dep_level") != level[iid]:
                if fix and not cycles:
                    i["dep_level"] = level[iid]
                    changed[iid] = level[iid]
                else:
                    rep.warn("tracker.yaml", f"{iid}: dep_level is {i.get('dep_level')}, computed {level[iid]} (run lint --fix)")
    return changed, level


def check_citations(docs, rep):
    defined = {k: set() for k in CITE}
    for p, d in docs.files.items():
        for k, (rx, owner) in CITE.items():
            if owner(p):
                defined[k].update(re.findall(rx, d["text"]))
    items = docs.item_index()
    for k in ("US",):
        defined[k].update(i for i in items if re.fullmatch(STORY, i))
    for p, d in docs.files.items():
        if not d["fm"]:
            continue
        for k, (rx, owner) in CITE.items():
            if owner(p):
                continue
            for ref in set(re.findall(rx, d["text"])):
                if ref not in defined[k]:
                    rep.err(p, f"cites {ref}, which is not defined in any {k} owner file")
        for ref in set(re.findall(rf"\b(?:{SCOPE})\b(?![\-.\w])", d["body"])):
            if ref not in items and not re.fullmatch(r"M00(\..*)?", ref):
                rep.warn(p, f"cites {ref}, which is not in the tracker (product map node?)")
        for ref in set(re.findall(rf"\b(?:Q|CR|BUG|HF|TD|UPG|SPK|CHR)-{H3}\b", d["text"])):
            known = items.keys() | {str(q.get('id')) for q in docs.tracker.get('queries') or []} | \
                {str(c.get('id')) for c in docs.tracker.get('change_requests') or []}
            if ref not in known:
                rep.err(p, f"cites {ref}, which is not in tracker.yaml")
        for ref in set(re.findall(rf"\bDEC-{H3}\b", d["text"])):
            if not any(f.startswith(f"decisions/{ref}") for f in docs.files):
                rep.err(p, f"cites {ref}, but decisions/{ref}-*.md does not exist")


def check_tracker_rules(docs, rep):
    idx = docs.item_index()
    design = docs.design_stage()
    chain = docs.chain_docs()
    for q in docs.tracker.get("queries") or []:
        qid = q.get("id")
        if q.get("status") not in ("open", "answered", "became_cr"):
            rep.err("tracker.yaml", f"{qid}: status must be open, answered, or became_cr")
        for a in q.get("about") or []:
            if str(a) not in idx:
                rep.err("tracker.yaml", f"{qid}: about {a}, which is not in the tracker")
        if q.get("status") == "open" and q.get("blocking"):
            for a in q.get("about") or []:
                it = idx.get(str(a))
                if it and it.get("type") == "story" and it.get("status") not in ("blocked", "removed"):
                    rep.warn("tracker.yaml", f"{qid} is open and blocking, but {a} is '{it.get('status')}', not blocked")
        if q.get("status") in ("answered", "became_cr") and not q.get("answer"):
            rep.err("tracker.yaml", f"{qid}: answered without an answer (file@version or CR)")
    scope_na = {}
    for ini, s in docs.scopes():
        scope_na[str(s["id"])] = (ini, s.get("na") or {})
    for i in docs.items:
        if i.get("type") != "story":
            continue
        iid, st, scope = str(i.get("id")), i.get("status"), str(i.get("scope", ""))
        src = str(i.get("source", "")).split("@")[0]
        if st in HANDED_OFF_ROLES | {"in_design"}:
            fm = (docs.files.get(src) or {}).get("fm") or {}
            if fm.get("status") != "approved":
                rep.err("tracker.yaml", f"{iid}: '{st}' but its stories file is not approved")
        if scope not in scope_na:
            rep.warn("tracker.yaml", f"{iid}: scope {scope} is not listed under its initiative's scopes")
        _, na = scope_na.get(scope, ("", {}))
        has_ui = "P03" not in na
        if design and has_ui and "G02" not in na and st in HANDED_OFF_ROLES:
            p, fm = docs.find("G02", scope=scope)
            if not fm or fm.get("status") != "approved":
                rep.err("tracker.yaml", f"{iid}: '{st}' but the scope's mockups and design handoff (G02) are not approved")
            body = (docs.files.get(src) or {}).get("text", "")
            m = re.search(re.escape(iid) + r".*?<!-- design-refs:start -->(.*?)<!-- design-refs:end -->", body, re.S)
            if not m or not m.group(1).strip():
                rep.err(src, f"{iid}: no design references, but the scope has screens and a design stage")
            elif re.search(r"\b(stale|not yet designed)\b", m.group(1)):
                rep.err(src, f"{iid}: design references are stale or not yet designed")
        # Upstream-ready: handed-off consumers need upstream stories handed off (or map items shipped).
        # in_design / in_definition / backlog are not gated — same-scope design may proceed together.
        if st in UPSTREAM_GATE_STATUSES:
            deps = i.get("depends_on") or []
            if isinstance(deps, str):
                deps = [deps]
            for dep in deps:
                dep = str(dep)
                up = idx.get(dep)
                if not up:
                    continue  # unknown dep already reported by dep_graph
                up_st = up.get("status")
                if up.get("type") == "story":
                    if up_st not in HANDED_OFF_ROLES:
                        rep.err(
                            "tracker.yaml",
                            f"{iid}: '{st}' but upstream story {dep} is '{up_st}' "
                            f"(needs ready_for_dev or later)"
                        )
                elif up_st not in SHIPPED_ROLES:
                    rep.err(
                        "tracker.yaml",
                        f"{iid}: '{st}' but upstream {dep} is '{up_st}' "
                        f"(map/maintenance item must be done or released)"
                    )
    # Design foundation gate: G02 / in_design must not proceed without Phase 0 when required.
    if design and docs.design_foundation_gate_required() and not docs.design_foundation_ready():
        mode = docs.design_system_mode() or "planned"
        in_design = [str(i.get("id")) for i in docs.items
                     if i.get("type") == "story" and i.get("status") == "in_design"]
        if in_design:
            sample = ", ".join(in_design[:5]) + ("…" if len(in_design) > 5 else "")
            rep.err(
                "tracker.yaml",
                f"design_system is '{mode}' but design_system_foundation is not approved; "
                f"stories in_design ({sample}) must wait for G04 Phase 0 "
                f"(foundations, core atoms, page shells) or set design_system: adopt|none"
            )
        for p, d in chain.items():
            if str((d.get("fm") or {}).get("pdlc_step")) != "G02":
                continue
            rep.err(
                p,
                f"G02 before design foundation gate: design_system is '{mode}' and "
                f"design_system_foundation is not approved — finish design-04 Phase 0 first"
            )
    # blocking items in files vs approval
    for p, d in chain.items():
        fm = d["fm"]
        if fm.get("status") == "approved" and fm.get("blocking"):
            rep.warn(p, f"approved with blocking Open items {fm.get('blocking')}")


EARS_RE = re.compile(
    r"^(?:(?:while|when|where|if)\b[^,]*,\s*)*(?:then\s+)?(?:the\s+)?[a-z][\w\s'-]*?\bshall\b(?:\s+not)?\s+\S",
    re.I)
EARS_ID = re.compile(rf"^(?:{FEAT}-(?:FR|BR){H2}|I-{H3}-NFR{H2})$")


def check_ears(docs, rep):
    """Every FR, BR, and NFR row in a PRD is one EARS sentence."""
    for p, d in docs.files.items():
        if not p.endswith("/02-prd.md"):
            continue
        for line in d["body"].splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
            if len(cells) < 2:
                continue
            rid = re.sub(r"[*`]", "", cells[0])
            if not EARS_ID.match(rid):
                continue
            text = re.sub(r"[*`_]", "", cells[1]).strip()
            if not EARS_RE.match(text):
                rep.err(p, f"{rid} is not an EARS sentence: '{text[:70]}'")
            elif re.search(r"\b(should|may|etc\.?|as appropriate|and/or)\b", text, re.I):
                rep.warn(p, f"{rid} uses a vague word (should, may, etc., as appropriate, and/or)")


def check_tests(docs, rep):
    """Every test case covers an AC, EC, TH, or EV; build plans keep a read map, reuse map, and budget."""
    for p, d in docs.files.items():
        if "/04-build/" in "/" + p or (p.startswith("dev/releases/") and p.endswith("-qa.md")):
            for line in d["body"].splitlines():
                m = re.match(rf"^\|\s*\**({STORY}-TC{H2})\**\s*\|(.*)", line.strip())
                if m and not re.search(rf"{STORY}-AC{H2}|\bAC{H2}\b|{FEAT}-EC{H2}|\bTH{H2}\b|{FEAT}-EV{H2}", m.group(2)):
                    rep.err(p, f"{m.group(1)} covers no AC, EC, TH, or EV")
        if re.search(r"(^|/)04-build/.*-plan\.md$|^dev/maintenance/.*-plan\.md$", p):
            for need in ("Read map", "Reuse map", "budget"):
                if need.lower() not in d["text"].lower():
                    rep.warn(p, f"build plan has no {need}")


def check_gates(docs, rep):
    """Stories past ready-for-dev need an approved build record: tasks, tests designed first, specification review."""
    for i in docs.items:
        if i.get("type") != "story" or i.get("status") not in ("in_progress", "in_review", "in_qa", "done", "released"):
            continue
        sid = str(i.get("id"))
        recs = [(p, d) for p, d in sorted(docs.files.items())
                if "/04-build/" in "/" + p and d["fm"] and str(d["fm"].get("scope")) == sid
                and str(d["fm"].get("pdlc_step")) == "D04"]
        if not recs or recs[0][1]["fm"].get("status") != "approved":
            rep.err("tracker.yaml", f"{sid}: '{i.get('status')}' but its build record (tasks, tests, specification "
                                    "review; dev-04) is not approved")
            continue
        p, d = recs[0]
        if not tasks_of(docs, sid):
            rep.err(p, f"{sid}: the build record has no tasks (a pdlc-tasks block)")
        if not tests_of(docs, sid):
            rep.err(p, f"{sid}: the build record has no test cases")
        if "specification review" not in d["body"].lower():
            rep.err(p, f"{sid}: the build record has no specification review")


def depends_on_path(idx, start, target):
    """True when item `start` depends on `target`, directly or through other items."""
    seen, stack = set(), [start]
    while stack:
        n = stack.pop()
        for d in (idx.get(n) or {}).get("depends_on") or []:
            d = str(d)
            if d == target:
                return True
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return False


def contract_index(docs):
    out = {}
    for c in docs.contracts:
        if "_error" not in c and re.fullmatch(CONTRACT_ID, str(c.get("id") or "")):
            out.setdefault(str(c["id"]), c)
    return out


def contract_users(docs, cid):
    """pdlc-uses entries that cite a contract."""
    return [u for u in docs.uses if "_error" not in u and str(u.get("contract") or "") == cid]


def _whole(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def check_contracts(docs, rep):
    """One registry of API and event contracts (dev/contracts/), cited by every client's frontend plan."""
    idx = docs.item_index()
    seen = {}
    for c in docs.contracts:
        where = c["_file"]
        if "_error" in c:
            rep.err(where, f"pdlc-contracts block is not valid YAML: {c['_error']}")
            continue
        cid = str(c.get("id") or "")
        if not re.fullmatch(CONTRACT_ID, cid):
            rep.err(where, f"contract id '{cid}' must look like API-012 or EVT-003")
            continue
        if cid in seen:
            rep.err(where, f"{cid} is defined twice (also in {seen[cid]['_file']})")
            continue
        seen[cid] = c
        if not c.get("title"):
            rep.err(where, f"{cid} has no title")
        if not _whole(c.get("version")):
            rep.err(where, f"{cid}: version must be a whole number from 1")
        status = str(c.get("status") or "")
        if status not in CONTRACT_STATES:
            rep.err(where, f"{cid}: status must be one of {', '.join(sorted(CONTRACT_STATES))}")
        owner = str(c.get("owner") or "")
        if owner not in idx:
            rep.err(where, f"{cid}: owner '{owner}' is not in the tracker (the story or scope that builds it)")
        cons = c.get("consumers")
        if status != "deprecated" and not (isinstance(cons, list) and cons):
            rep.err(where, f"{cid}: list the consumers (web, ios, android, admin, partner, ...)")
    for cid, c in seen.items():
        if str(c.get("status")) == "deprecated":
            rb = str(c.get("replaced_by") or "")
            if not rb:
                rep.warn(c["_file"], f"{cid} is deprecated with no replaced_by")
            elif rb not in seen:
                rep.err(c["_file"], f"{cid}: replaced_by {rb} is not a contract")
    for u in docs.uses:
        where = u["_file"]
        if "_error" in u:
            rep.err(where, f"pdlc-uses block is not valid YAML: {u['_error']}")
            continue
        if "none" in u:
            if not str(u.get("none") or "").strip():
                rep.err(where, "'none' needs the reason this scope calls no API")
            continue
        cid = str(u.get("contract") or "")
        c = seen.get(cid)
        if not c:
            rep.err(where, f"uses {cid or '(no id)'}, which is not in dev/contracts/")
            continue
        client = str(u.get("client") or "")
        if not client:
            rep.err(where, f"{cid}: name the client (web, ios, ...)")
        elif c.get("consumers") and client not in [str(x) for x in c.get("consumers")]:
            rep.warn(where, f"{cid}: client '{client}' is not in the contract's consumers; add it to the registry")
        stories = [str(x) for x in u.get("stories") or []]
        for sid in stories:
            if sid not in idx:
                rep.err(where, f"{cid}: story {sid} is not in the tracker")
        ver = u.get("version")
        if not _whole(ver):
            rep.err(where, f"{cid}: say which contract version the client is built against")
        elif _whole(c.get("version")) and ver > c["version"]:
            rep.err(where, f"{cid}: built against v{ver}, but the registry is at v{c['version']}")
        elif _whole(c.get("version")) and ver < c["version"]:
            rep.warn(where, f"{cid}: {client} is built against v{ver}, the contract is now v{c['version']}; "
                            f"re-check stories {', '.join(stories) or '(none listed)'}")
        status = str(c.get("status"))
        started = [sid for sid in stories if (idx.get(sid) or {}).get("status") in STARTED_ROLES]
        if status == "draft" and started:
            rep.err(where, f"{cid} is still a draft but {', '.join(started)} is already started; "
                           "approve the contract first (a client may build against mocks once it is approved)")
        if status == "deprecated":
            rep.warn(where, f"{cid} is deprecated" + (f"; move {client} to {c.get('replaced_by')}"
                                                     if c.get("replaced_by") else ""))
        owner = str(c.get("owner") or "")
        for sid in stories:
            if owner and owner in idx and owner != sid and idx[owner].get("type") == "story" and sid in idx \
                    and not depends_on_path(idx, sid, owner):
                rep.warn(where, f"{sid} uses {cid}, built by {owner}, but does not depend on it; "
                                "add depends_on so the build order follows the contract")
    for p, d in sorted(docs.files.items()):
        fm = d["fm"] or {}
        if "/03-frontend/" in "/" + p and str(fm.get("pdlc_step")) == "D03":
            mine = [u for u in docs.uses if u["_file"] == p]
            if not mine:
                msg = "cites no contract; add a pdlc-uses block, or 'none: <reason>' when the scope calls no API"
                (rep.err if fm.get("status") == "approved" else rep.warn)(p, msg)
    for cid, c in seen.items():
        if str(c.get("status")) != "approved":
            continue
        have = {str(u.get("client")) for u in contract_users(docs, cid)}
        for cl in c.get("consumers") or []:
            if str(cl) not in have:
                rep.warn(c["_file"], f"{cid}: consumer '{cl}' has no frontend plan citing it yet")


def check_files(docs, rep):
    """pdlc-files blocks in 04-build records: shape, task links, built items list their files."""
    idx = docs.item_index()
    by_scope = {}
    for r in docs.filerecs:
        where = r["_file"]
        if "_error" in r:
            rep.err(where, f"pdlc-files block is not valid YAML: {r['_error']}")
            continue
        path = str(r.get("path") or "")
        scope = r["_scope"]
        if not path:
            rep.err(where, "a pdlc-files entry has no path")
            continue
        if not scope:
            rep.warn(where, "cannot tell which story the pdlc-files block belongs to; set scope in the header")
        elif scope not in idx:
            rep.err(where, f"pdlc-files scope {scope} is not in the tracker")
        if str(r.get("layer")) not in FILE_LAYERS:
            rep.err(where, f"{path}: layer must be one of {', '.join(sorted(FILE_LAYERS))}")
        if str(r.get("action")) not in FILE_ACTIONS:
            rep.err(where, f"{path}: action must be one of {', '.join(sorted(FILE_ACTIONS))}")
        state = str(r.get("state") or "planned")
        if state not in FILE_STATES:
            rep.err(where, f"{path}: state must be one of {', '.join(sorted(FILE_STATES))}")
        task = str(r.get("task") or "")
        if not task:
            rep.warn(where, f"{path}: no task; every file traces to a task")
        elif task not in idx:
            rep.err(where, f"{path}: task {task} is not in any task file")
        elif idx.get(scope, {}).get("type") == "story" and not task.startswith(scope + "-T"):
            rep.err(where, f"{path}: task {task} belongs to another story than {scope}")
        by_scope.setdefault(scope, []).append(r)
    for i in docs.items:
        iid = str(i.get("id"))
        if i.get("type") not in FILES_REQUIRED_TYPES or i.get("status") not in BUILT_ROLES:
            continue
        recs = by_scope.get(iid, [])
        touched = [r for r in recs if str(r.get("state") or "planned") in ("done", "unplanned")]
        left = [r for r in recs if str(r.get("state") or "planned") == "planned"]
        if not touched:
            rep.err(iid, f"is {docs.status_name(i.get('status'))} but its build record lists no touched files "
                         "(pdlc-files in dev/.../04-build/)")
        if left:
            rep.err(iid, f"{len(left)} file(s) are still 'planned'; set each to done or dropped when the work ends")
        unplanned = [r for r in recs if str(r.get("state") or "") == "unplanned"]
        if unplanned:
            rep.warn(iid, f"{len(unplanned)} file(s) were not in the plan; explain them in the implementation log")
    owners = {}
    for scope, recs in by_scope.items():
        item = idx.get(scope) or {}
        if item.get("status") in DONE_ROLES:
            continue
        for r in recs:
            if str(r.get("state") or "planned") == "dropped":
                continue
            owners.setdefault((str(r.get("repo") or ""), str(r.get("path"))), set()).add(scope)
    for (repo, path), scopes in sorted(owners.items()):
        if len(scopes) > 1:
            rep.warn(path, "is claimed by several open items: " + ", ".join(sorted(scopes)))


def uncommitted(docs):
    try:
        out = subprocess.run(["git", "status", "--porcelain", "-uall", "--", "."], cwd=docs.root,
                             capture_output=True, text=True, timeout=20)
        if out.returncode != 0:
            return None
        top = subprocess.run(["git", "rev-parse", "--show-prefix"], cwd=docs.root,
                             capture_output=True, text=True, timeout=20).stdout.strip()
        res = []
        for line in out.stdout.splitlines():
            path = line[3:].strip().strip('"')
            if top and path.startswith(top):
                path = path[len(top):]
            if path.endswith(".md") and path != "tracker.md":
                res.append(path)
        return res
    except Exception:
        return None


def run_lint(docs, fix=False):
    rep = Report()
    if not docs.files and not os.path.exists(docs.tracker_path):
        rep.err(docs.root, "no docs found; is --root the product's docs path?")
        return rep, {}, 0
    if not os.path.exists(docs.tracker_path):
        rep.err("tracker.yaml", "missing (product-00-product-context creates it)")
    check_headers(docs, rep)
    stale = stale_map(docs, rep)
    for p, lst in stale.items():
        for path, pin, cur in lst:
            rep.warn(p, f"stale: built on {path}@{pin}, which is now {cur}")
    check_ids(docs, rep)
    changed, _ = check_levels(docs, rep, fix)
    check_citations(docs, rep)
    check_tracker_rules(docs, rep)
    check_ears(docs, rep)
    check_tests(docs, rep)
    check_gates(docs, rep)
    check_files(docs, rep)
    check_contracts(docs, rep)
    if fix and changed and not save_levels(docs, changed):
        rep.err("tracker.yaml", "could not write dependency levels in place; set them by hand: " +
                ", ".join(f"{k}={v}" for k, v in changed.items()))
    return rep, stale, len(changed)


def save_levels(docs, levels):
    """Write dep_level values into tracker.yaml in place, keeping its layout and comments."""
    with open(docs.tracker_path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    start = next((n for n, l in enumerate(lines) if re.match(r"^items:\s*(#.*)?$", l)), None)
    if start is None:
        return False
    end = next((n for n in range(start + 1, len(lines)) if re.match(r"^[A-Za-z_]", lines[n])), len(lines))
    for iid, lv in levels.items():
        done = False
        for n in range(start + 1, end):
            line = lines[n]
            flow = re.match(r"^(\s*-\s*)\{(.*)\}\s*$", line)
            if flow and re.search(r"(^|,)\s*id:\s*" + re.escape(iid) + r"\s*(,|$)", flow.group(2)):
                body = flow.group(2)
                if re.search(r"(^|,)\s*dep_level:", body):
                    body = re.sub(r"((?:^|,)\s*dep_level:\s*)[^,]*", lambda m: m.group(1) + str(lv), body)
                else:
                    body = body.rstrip() + f", dep_level: {lv}"
                lines[n] = f"{flow.group(1)}{{{body}}}"
                done = True
                break
            m = re.match(r"^(\s*)(-\s+)?id:\s*" + re.escape(iid) + r"\s*(#.*)?$", line)
            if m:
                key_ind = len(m.group(1)) + (len(m.group(2)) if m.group(2) else 0)
                k = n + 1
                while k < len(lines):
                    l2 = lines[k]
                    if l2.strip() and (len(l2) - len(l2.lstrip()) < key_ind or
                                       (len(l2) - len(l2.lstrip()) == key_ind - 2 and l2.lstrip().startswith("- "))):
                        break
                    if re.match(r"^\s{%d}dep_level:" % key_ind, l2):
                        lines[k] = " " * key_ind + f"dep_level: {lv}"
                        done = True
                        break
                    k += 1
                if not done:
                    lines.insert(n + 1, " " * key_ind + f"dep_level: {lv}")
                    end += 1
                    done = True
                break
        if not done:
            return False
    with open(docs.tracker_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return True


# ---------------------------------------------------------------- views


def cell(docs, stale, step, initiative=None, scope=None, na=None):
    if na and step in na:
        return f"n/a ({na[step]})"
    p, fm = docs.find(step, initiative, scope)
    if not fm:
        return "–"
    s = f"{fm.get('status')} {fm.get('doc_version')}"
    if p in stale:
        s = "stale " + str(fm.get("doc_version"))
    if fm.get("blocking"):
        s += f" ({len(fm['blocking'])} blocking)"
    return s


def scope_level(docs, scope, level):
    lv = [level.get(str(i.get("id")), 0) for i in docs.items
          if str(i.get("scope", "")) == scope and i.get("status") not in DONE_ROLES]
    if not lv:
        lv = [level.get(str(i.get("id")), 0) for i in docs.items
              if str(i.get("id", "")).startswith(scope) and i.get("type") == "feature"
              and i.get("status") not in DONE_ROLES]
    return min(lv) if lv else 0


def stories_of(docs, scope):
    return [i for i in docs.items if i.get("type") == "story" and str(i.get("scope", "")) == scope
            and i.get("status") != "removed"]


def compute_next(docs, team=None):
    level, _ = compute_levels(docs)
    stale = stale_map(docs)
    out = {t: [] for t in NEXT_TEAMS}
    P, G, D = out["product"], out["design"], out["dev"]
    Q, O, S = out["qa"], out["deploy"], out["security"]

    def ok(step, ini=None, scope=None):
        p, fm = docs.find(step, ini, scope)
        return bool(fm and fm.get("status") == "approved" and p not in stale)

    def exists(step, ini=None, scope=None):
        return docs.find(step, ini, scope)[1] is not None

    if not exists("P00"):
        P.append(("product-00-product-context", "product", "no product context yet"))
    for c in docs.tracker.get("change_requests") or []:
        if c.get("status") in ("draft", "approved"):
            P.append(("product-05-change-request", c.get("id"), f"CR is {c.get('status')}, not applied"))
    for q in docs.tracker.get("queries") or []:
        if q.get("status") == "open":
            who = q.get("to") if q.get("to") in NEXT_TEAMS else "product"
            out[who].append(("answer " + str(q.get("id")), ", ".join(map(str, q.get("about") or [])),
                             ("blocking " if q.get("blocking") else "") + "query: " + str(q.get("question", ""))[:80]))
    for p, lst in sorted(stale.items()):
        fm = docs.files[p]["fm"]
        step = str(fm.get("pdlc_step"))
        team_of = team_of_step(step)
        if step in SKILL and team_of in out:
            out[team_of].append((SKILL[step], f"{fm.get('initiative', '')} {fm.get('scope')}".strip(),
                                 f"update mode: {lst[0][0]} moved to {lst[0][2]}"))
    design = docs.design_stage()
    qa = docs.qa_stage()
    deploy = docs.deploy_stage()
    security = docs.security_stage()
    if design and not exists("G00"):
        G.append(("design-00-design-setup", "product", "design stage on, no setup file"))
    ds_mode = docs.design_system_mode()
    if design and exists("G00") and ds_mode in ("planned", "create", "refine", "adopt"):
        if not exists("G04"):
            why = ("design system planned, no audit or proposal yet" if ds_mode == "planned"
                   else f"design_system is '{ds_mode}', no design/04-design-system.md yet")
            G.append(("design-04-design-system", "product", why))
        elif not ok("G04"):
            G.append(("design-04-design-system", "product", "design system proposal not approved"))
        elif docs.design_foundation_gate_required() and not docs.design_foundation_ready():
            G.append(("design-04-design-system", "product",
                      "foundation phase: foundations, core atoms, and page shells "
                      "(set design_system_foundation: approved when done)"))
    if not exists("D00"):
        D.append(("dev-00-dev-setup", "product", "no dev setup yet"))
    if not docs.files.get("dev/architecture.md"):
        D.append(("dev-01-tech-design", "baseline", "no product-wide architecture yet"))
    if qa and not exists("Q00"):
        Q.append(("qa-00-qa-setup", "product", "QA stage on, no setup file"))
    if deploy and not exists("O00"):
        O.append(("deploy-00-deploy-setup", "product", "Deployment stage on, no setup file"))
    if security and not exists("S00"):
        S.append(("sec-00-engagement-scope", "product", "Security stage on, no engagement scoped yet"))

    for ini in docs.tracker["initiatives"]:
        if not isinstance(ini, dict) or ini.get("status") in DONE_ROLES:
            continue
        iid = str(ini.get("id"))
        if not exists("P02", iid):
            P.append(("product-02-prd", iid, "new initiative: intake and PRD"))
            continue
        if not ok("P02", iid):
            P.append(("product-02-prd", iid, "PRD not approved"))
            continue
        scopes = sorted((s for i2, s in docs.scopes() if i2 == iid),
                        key=lambda s: scope_level(docs, str(s["id"]), level))
        if not scopes:
            P.append(("product-03-ux-flows", iid, "no scopes recorded yet: pick the lowest-level scope"))
        handed = []
        for s in scopes:
            sid, na = str(s["id"]), s.get("na") or {}
            lv = scope_level(docs, sid, level)
            tag = f"{iid} / {sid} (level {lv})"
            if "P03" not in na and not ok("P03", iid, sid):
                P.append(("product-03-ux-flows", tag, "UX missing or not approved"))
                continue
            if not ok("P04", iid, sid):
                P.append(("product-04-user-stories", tag, "stories missing or not approved"))
                continue
            st = stories_of(docs, sid)
            ui = design and "P03" not in na
            if ui and any(x.get("status") == "in_design" for x in st):
                if not exists("G01", iid) and "G01" not in na:
                    G.append(("design-01-sitemap-flows", iid, "scopes waiting for design"))
                # Story-level G02 waits on the design foundation gate when required.
                if docs.design_foundation_gate_required() and not docs.design_foundation_ready():
                    pass  # G04 foundation already queued above
                elif not ok("G02", iid, sid):
                    G.append(("design-02-screen-mockups", tag, "stories in design: mockups, review, and handoff"))
            if any(x.get("status") in HANDED_OFF_ROLES for x in st):
                handed.append((s, lv))
        if handed and not exists("D01", iid, iid):
            D.append(("dev-01-tech-design", iid, "handed-off scopes, no tech design for the initiative"))
            continue
        for s, lv in handed:
            sid, na = str(s["id"]), s.get("na") or {}
            tag = f"{iid} / {sid} (level {lv})"
            if "D02" not in na and not ok("D02", iid, sid):
                D.append(("dev-02-backend", tag, "handed off, no approved backend plan (data model, services, contracts)"))
                continue
            if "P03" not in na and "D03" not in na and not ok("D03", iid, sid):
                D.append(("dev-03-frontend", tag, "handed off, no approved frontend plan (screens, state, contracts used)"))
                continue
            ready = [x for x in stories_of(docs, sid) if x.get("status") == "ready_for_dev" and
                     all((docs.item_index().get(str(d)) or {}).get("status") in DONE_ROLES
                         for d in x.get("depends_on") or [])]
            for x in sorted(ready, key=lambda x: level.get(str(x.get("id")), 0)):
                D.append(("dev-04-code-plan-build", str(x.get("id")),
                          f"ready for dev, dependencies done (level {level.get(str(x.get('id')), 0)})"))
            if any(x.get("status") == "in_qa" for x in stories_of(docs, sid)):
                if qa:
                    Q.append(("qa-02-test-execution", tag, "stories in QA (independent QA stage)"))
                else:
                    D.append(("dev-05-test-qa", tag, "stories in QA"))
            if qa and ok("P04", iid, sid) and not exists("Q01", iid, sid):
                Q.append(("qa-01-test-plan", tag, "stories approved; QA plan can start in parallel with build"))
    for i in docs.items:
        if i.get("type") in MAINT_TYPES and i.get("status") not in DONE_ROLES:
            D.append(("dev-07-maintenance" if i.get("status") in ("backlog",) else "dev-04-code-plan-build",
                      str(i.get("id")), f"{i.get('type')}: {i.get('title', '')}"))
        if i.get("type") == "bug" and i.get("status") not in DONE_ROLES | {"in_qa"}:
            D.append(("dev-04-code-plan-build", str(i.get("id")), f"bug: {i.get('title', '')}"))
    for v in docs.tracker.get("versions") or []:
        vid = str(v.get("id"))
        if v.get("status") in ("planned", "in_progress"):
            its = [i for i in docs.items if str(i.get("fix_version", "")) == vid]
            if its and all(i.get("status") in DONE_ROLES for i in its):
                if deploy:
                    O.append(("deploy-03-release", vid, "every item in the version is done; stage to pre-production"))
                else:
                    D.append(("dev-06-deploy", vid, "every item in the version is done"))
        if v.get("status") == "staged":
            if qa and not ok("Q03", None, vid) and not exists("Q03", None, vid):
                Q.append(("qa-03-release-signoff", vid, "version staged; release QA Go / No-go"))
            elif not qa:
                D.append(("dev-05-test-qa", vid, "version staged; developer version QA"))
            if security:
                S.append(("sec-05-retest-signoff", vid,
                          "Security stage on: confirm engagement sign-off before production promote"))
        if v.get("status") == "released":
            done = [i for i in docs.items if str(i.get("fix_version", "")) == vid
                    and i.get("type") == "story"]
            if done and not any(f.startswith("product/launch/") and vid in f for f in docs.files):
                P.append(("product-07-launch", vid, "released; no launch kit yet (if the team uses one)"))
    if team:
        return {team: out[team]}
    # Hide empty optional teams when their stage is off, keep product/dev always.
    if team is None:
        shown = {"product": out["product"], "design": out["design"], "dev": out["dev"]}
        if qa or out["qa"]:
            shown["qa"] = out["qa"]
        if deploy or out["deploy"]:
            shown["deploy"] = out["deploy"]
        if security or out["security"]:
            shown["security"] = out["security"]
        return shown
    return out


def render_next(nx):
    lines = []
    labels = {"product": "Product", "design": "Design", "dev": "Development",
              "qa": "QA", "deploy": "Deployment", "security": "Security"}
    for team, rows in nx.items():
        lines.append(f"### {labels.get(team, team.capitalize())}")
        if not rows:
            lines.append("Nothing waiting.")
        seen = set()
        for skill, scope, why in rows:
            if (skill, scope) in seen:
                continue
            seen.add((skill, scope))
            lines.append(f"- `{skill}` for {scope}: {why}")
        lines.append("")
    return "\n".join(lines)


def open_view(docs):
    rows = []
    for p, d in sorted(docs.chain_docs().items()):
        fm = d["fm"]
        n = fm.get("open_items") or 0
        if n:
            rows.append(f"| {p} | {fm.get('status')} {fm.get('doc_version')} | {n} | {', '.join(map(str, fm.get('blocking') or [])) or '–'} |")
    out = ["| File | Version | Open items | Blocking |", "|---|---|---|---|"] + (rows or ["| – | | | |"])
    out += ["", "| Query | Question | About | Raised by | Blocking | Status |", "|---|---|---|---|---|---|"]
    qs = [q for q in docs.tracker.get("queries") or [] if q.get("status") == "open"]
    for q in qs:
        out.append(f"| {q.get('id')} | {q.get('question', '')} | {', '.join(map(str, q.get('about') or []))} | "
                   f"{q.get('raised_by', '')} | {'yes' if q.get('blocking') else 'no'} | open |")
    if not qs:
        out.append("| – | | | | | |")
    return "\n".join(out)


def render_board(docs):
    rep, stale, _ = run_lint(docs)
    level, _ = compute_levels(docs)
    cfg = docs.tracker.get("config") or {}
    name = docs.tracker.get("product") or "product"
    o = []
    o.append("<!-- Generated by pdlc.py board from tracker.yaml and the file headers. Do not edit; edit tracker.yaml or the files. -->")
    o.append(f"# Tracker: {name}\n")
    stages = (f"design: {'on' if docs.design_stage() else 'off'} · "
              f"qa: {'on' if docs.qa_stage() else 'off'} · "
              f"deploy: {'on' if docs.deploy_stage() else 'off'} · "
              f"security: {'on' if docs.security_stage() else 'off'}")
    o.append(f"Generated {date.today().isoformat()} · lint: {len(rep.errors)} errors, {len(rep.warnings)} warnings · "
             f"{stages}\n")
    # 1 summary
    o.append("## 1. Summary")
    counts = {}
    for i in docs.items:
        if i.get("type") in ("module", "sub-module", "feature"):
            continue
        counts.setdefault(i.get("type"), {}).setdefault(i.get("status"), 0)
        counts[i.get("type")][i.get("status")] += 1
    tasks = [t for t in docs.tasks if "id" in t]
    for t in tasks:
        counts.setdefault("task", {}).setdefault(t.get("status"), 0)
        counts["task"][t.get("status")] += 1
    used = [r for r in ROLES if any(r in c for c in counts.values())]
    o.append("| Type | " + " | ".join(docs.status_name(r) for r in used) + " |")
    o.append("|---|" + "---|" * len(used))
    for typ, c in sorted(counts.items()):
        o.append(f"| {typ} | " + " | ".join(str(c.get(r, "")) for r in used) + " |")
    o.append("")
    # 2 initiative board
    o.append("## 2. Initiative board")
    o.append("| Initiative / scope | Level | P02 | G01 | D01 | P03 | P04 | G02 | Handoff | D02 | D03 | Built | Tests | Released in |")
    o.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for ini in docs.tracker["initiatives"]:
        if not isinstance(ini, dict):
            continue
        iid = str(ini.get("id"))
        o.append(f"| **{iid} {ini.get('title', '')}** | | {cell(docs, stale, 'P02', iid)} | "
                 f"{cell(docs, stale, 'G01', iid) if docs.design_stage() else 'n/a'} | "
                 f"{cell(docs, stale, 'D01', iid, iid)} | | | | | | | | | |")
        for s in ini.get("scopes") or []:
            sid, na = str(s.get("id")), s.get("na") or {}
            st = stories_of(docs, sid)
            built = sum(1 for x in st if x.get("status") in BUILT_ROLES)
            if any(x.get("status") in HANDED_OFF_ROLES for x in st):
                hand = f"handed off ({sum(1 for x in st if x.get('status') in HANDED_OFF_ROLES)}/{len(st)})"
            elif any(x.get("status") == "in_design" for x in st):
                hand = "in design"
            else:
                hand = "–"
            tcs = [t for x in st for t in tests_of(docs, str(x.get("id")))]
            tests = f"{sum(1 for t in tcs if t[1].lower() == 'pass')}/{len(tcs)} pass" if tcs else "–"
            rel = sorted({str(x.get("fix_version")) for x in st if x.get("status") == "released" and x.get("fix_version")})
            g = (lambda step: cell(docs, stale, step, iid, sid, na)) if docs.design_stage() else (lambda step: "n/a")
            o.append(f"| {sid} | {scope_level(docs, sid, level)} | | | | {cell(docs, stale, 'P03', iid, sid, na)} | "
                     f"{cell(docs, stale, 'P04', iid, sid, na)} | {g('G02')} | {hand} | "
                     f"{cell(docs, stale, 'D02', iid, sid, na)} | {cell(docs, stale, 'D03', iid, sid, na)} | {built}/{len(st)} built | {tests} | {', '.join(rel) or '–'} |")
    o.append("")
    o.append("## 3. What next\n")
    o.append(render_next(compute_next(docs)))
    o.append("## 4. Open items and queries\n")
    o.append(open_view(docs))
    o.append("")
    o.append("## 5. Blocked\n")
    blocked = [i for i in docs.items if i.get("status") == "blocked"]
    o.append("\n".join(f"- {i.get('id')} {i.get('title', '')}" for i in blocked) or "Nothing blocked.")
    o.append("")
    o.append("## 6. Stale files and lint findings\n")
    for p, lst in sorted(stale.items()):
        for path, pin, cur in lst:
            o.append(f"- stale: `{p}` built on `{path}@{pin}`, now {cur}")
    nc = uncommitted(docs)
    for p in nc or []:
        o.append(f"- not committed: `{p}`")
    for w, m in rep.errors:
        o.append(f"- error: `{w}`: {m}")
    if not stale and not rep.errors and not nc:
        o.append("None.")
    o.append("")
    o.append("## 7. Items by dependency level\n")
    o.append("| Level | ID | Type | Title | Status | Depends on | Fix version | Tasks done | Files |")
    o.append("|---|---|---|---|---|---|---|---|---|")
    open_items = [i for i in docs.items if i.get("type") not in ("module", "sub-module", "feature", "initiative")
                  and i.get("status") not in DONE_ROLES]
    for i in sorted(open_items, key=lambda i: (level.get(str(i.get("id")), 0), str(i.get("id")))):
        tk = [t for t in tasks if str(t.get("id", "")).startswith(str(i.get("id")) + "-T")]
        td = f"{sum(1 for t in tk if t.get('status') in DONE_ROLES)}/{len(tk)}" if tk else "–"
        nf = sum(1 for r in docs.filerecs if r.get("_scope") == str(i.get("id")) and "_error" not in r
                 and str(r.get("state") or "planned") != "dropped")
        o.append(f"| {level.get(str(i.get('id')), 0)} | {i.get('id')} | {i.get('type')} | {i.get('title', '')} | "
                 f"{docs.status_name(i.get('status'))} | {', '.join(map(str, i.get('depends_on') or [])) or '–'} | "
                 f"{i.get('fix_version') or '–'} | {td} | {nf or '–'} |")
    o.append("")
    o.append("## 8. Versions\n")
    o.append("| Version | Goal | Status | Items | Done | File |")
    o.append("|---|---|---|---|---|---|")
    for v in docs.tracker.get("versions") or []:
        its = [i for i in docs.items if str(i.get("fix_version", "")) == str(v.get("id"))]
        o.append(f"| {v.get('id')} | {v.get('goal', '')} | {v.get('status')} | {len(its)} | "
                 f"{sum(1 for i in its if i.get('status') in DONE_ROLES)} | {v.get('file') or '–'} |")
    o.append("")
    o.append("## 9. Change requests\n")
    o.append("| CR | Title | Initiative | Status | File |")
    o.append("|---|---|---|---|---|")
    for c in docs.tracker.get("change_requests") or []:
        o.append(f"| {c.get('id')} | {c.get('title', '')} | {c.get('initiative', '')} | {c.get('status')} | {c.get('file') or '–'} |")
    o.append("")
    o.append("## 10. Stories by scope\n")
    for ini, sc in docs.scopes():
        o.append(f"### {sc.get('id')} {sc.get('title', '')}".rstrip() + "\n")
        o.append(render_index(docs, str(sc.get("id")), heading=False))
        o.append("")
    o.append("## 11. Contracts\n")
    o.append(render_contracts(docs))
    o.append("")
    return "\n".join(o)

# ---------------------------------------------------------------- story view and index

RESULT_WORDS = ("pass", "fail", "not run", "blocked", "skipped")


def story_section(docs, sid):
    """Return (path, text) of the story's section in a 04-stories file, or (None, '')."""
    pat = re.compile(rf"^###\s+{re.escape(sid)}(?![\w.-]).*$", re.M)
    for p, d in sorted(docs.files.items()):
        if "/04-stories/" not in "/" + p:
            continue
        m = pat.search(d["body"])
        if not m:
            continue
        end = re.search(r"^#{1,3}\s", d["body"][m.end():], re.M)
        text = d["body"][m.start(): m.end() + (end.start() if end else len(d["body"]) - m.end())]
        return p, text.strip()
    return None, ""


def tests_of(docs, sid):
    """TC rows for a story: [(tc id, result, covers text, file)], the last file in path order wins."""
    rows = {}
    for p, d in sorted(docs.files.items()):
        if not ("/04-build/" in "/" + p or "/01-test-plan/" in "/" + p or "/02-results/" in "/" + p or p.startswith("qa/")):
            continue
        for line in d["body"].splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not cells or not re.fullmatch(rf"{re.escape(sid)}-TC{H2}", cells[0]):
                continue
            res = next((c for c in cells[1:] if c.lower().split(" ")[0] in ("pass", "fail", "blocked", "skipped")
                        or c.lower().startswith("not run")), "")
            rows[cells[0]] = (cells[0], res or "–", cells[1] if len(cells) > 1 else "", p)
    return [rows[k] for k in sorted(rows)]


def files_of(docs, sid):
    return [r for r in docs.filerecs if r.get("_scope") == sid and "_error" not in r]


def tasks_of(docs, sid):
    return [t for t in docs.tasks if str(t.get("id", "")).startswith(sid + "-T") and "-ST" not in str(t.get("id"))]


def render_contracts(docs, cid=None):
    cons = contract_index(docs)
    if cid:
        cons = {k: v for k, v in cons.items() if k == cid}
        if not cons:
            return f"No contract {cid} in dev/contracts/."
    if not cons:
        return "No contracts yet (dev/contracts/)."
    o = ["| ID | Title | Version | Status | Owner | Consumers | Built against |", "|---|---|---|---|---|---|---|"]
    for k, c in sorted(cons.items()):
        built = []
        for u in contract_users(docs, k):
            v = u.get("version")
            mark = "" if v == c.get("version") else " (stale)"
            built.append(f"{u.get('client')} v{v}{mark}")
        o.append(f"| {k} | {c.get('title', '')} | {c.get('version', '')} | {c.get('status', '')} | "
                 f"{c.get('owner', '')} | {', '.join(map(str, c.get('consumers') or [])) or '–'} | "
                 f"{', '.join(built) or '–'} |")
    return "\n".join(o)


def story_contracts(docs, sid):
    """(owned, used) contract rows for one story: owned = [(id, version, status)], used = [(id, client, built, current)]."""
    cons = contract_index(docs)
    owned = [(k, c.get("version"), c.get("status")) for k, c in sorted(cons.items()) if str(c.get("owner")) == sid]
    used = []
    for u in docs.uses:
        if "_error" in u or "contract" not in u:
            continue
        if sid in [str(x) for x in u.get("stories") or []]:
            c = cons.get(str(u.get("contract"))) or {}
            used.append((str(u.get("contract")), str(u.get("client") or ""), u.get("version"), c.get("version")))
    return owned, used


def render_story(docs, sid):
    idx = docs.item_index()
    item = idx.get(sid)
    if not item:
        return f"No item {sid} in the tracker.", 1
    level, _ = compute_levels(docs)
    o = [f"# {sid} {item.get('title', '')}", ""]
    deps = [f"{d} ({docs.status_name((idx.get(str(d)) or {}).get('status', '?'))})" for d in item.get("depends_on") or []]
    o.append(f"- Status: {docs.status_name(item.get('status'))} · level {level.get(sid, 0)} · "
             f"depth {item.get('depth') or '–'} · fix version {item.get('fix_version') or '–'}")
    o.append(f"- Depends on: {', '.join(deps) or '–'}")
    blocked_by = [str(i.get("id")) for i in docs.items if sid in [str(x) for x in i.get("depends_on") or []]]
    o.append(f"- Needed by: {', '.join(blocked_by) or '–'}")
    src, text = story_section(docs, sid)
    o.append(f"- Story file: {src or item.get('source') or '–'}")
    plans = sorted(p for p in docs.files if "/04-build/" in "/" + p and p.rsplit("/", 1)[-1].startswith(sid))
    o.append(f"- Build record: {', '.join(plans) or '–'}")
    o.append("")
    if text:
        o.append("## Story")
        o.append(text)
        o.append("")
    tk = tasks_of(docs, sid)
    o.append("## Tasks")
    if tk:
        o.append("| Task | Title | Layer | Status | Implements | Tests |")
        o.append("|---|---|---|---|---|---|")
        for t in tk:
            o.append(f"| {t.get('id')} | {t.get('title', '')} | {t.get('layer', '')} | {t.get('status', '')} | "
                     f"{', '.join(map(str, t.get('implements') or [])) or '–'} | "
                     f"{', '.join(map(str, t.get('tests') or [])) or '–'} |")
            for st in t.get("subtasks") or []:
                if isinstance(st, dict):
                    o.append(f"| ↳ {st.get('id')} | {st.get('title', '')} | | {st.get('status', '')} | | |")
    else:
        o.append("No tasks yet.")
    o.append("")
    o.append("## Tests")
    tc = tests_of(docs, sid)
    if tc:
        o.append("| Test case | Covers | Result | File |")
        o.append("|---|---|---|---|")
        for t, res, cov, p in tc:
            o.append(f"| {t} | {cov} | {res} | {p} |")
    else:
        o.append("No test cases yet.")
    o.append("")
    owned, used = story_contracts(docs, sid)
    if owned or used:
        o.append("## Contracts")
        for k, v, st in owned:
            o.append(f"- builds {k} (v{v}, {st})")
        for k, cl, built, cur in used:
            note = "" if built == cur else f" — contract is now v{cur}"
            o.append(f"- uses {k} on {cl}, built against v{built}{note}")
        o.append("")
    o.append("## Files touched")
    fr = files_of(docs, sid)
    if fr:
        o.append("| State | Path | Layer | Action | Task | Ref |")
        o.append("|---|---|---|---|---|---|")
        for r in fr:
            o.append(f"| {r.get('state') or 'planned'} | {r.get('path')} | {r.get('layer', '')} | {r.get('action', '')} | "
                     f"{r.get('task', '') or '–'} | {r.get('ref', '') or '–'} |")
    else:
        o.append("No files recorded yet.")
    o.append("")
    qs = [q for q in docs.tracker.get("queries") or [] if sid in [str(a) for a in q.get("about") or []]]
    bugs = [i for i in docs.items if i.get("type") == "bug" and str(i.get("parent")) == sid]
    if qs or bugs:
        o.append("## Queries and bugs")
        for q in qs:
            o.append(f"- {q.get('id')} ({q.get('status')}{', blocking' if q.get('blocking') else ''}): {q.get('question', '')}")
        for b in bugs:
            o.append(f"- {b.get('id')} ({docs.status_name(b.get('status'))}): {b.get('title', '')}")
        o.append("")
    return "\n".join(o).rstrip() + "\n", 0


def render_index(docs, scope=None, heading=True):
    level, _ = compute_levels(docs)
    sts = [i for i in docs.items if i.get("type") == "story" and i.get("status") != "removed"
           and (not scope or str(i.get("id")).startswith(scope) or str(i.get("scope", "")) == scope)]
    if not sts:
        return f"No stories{' in ' + scope if scope else ''}."
    sts.sort(key=lambda i: (level.get(str(i.get("id")), 0), str(i.get("id"))))
    done = sum(1 for i in sts if i.get("status") in DONE_ROLES)
    o = []
    if heading:
        o.append(f"{scope or 'All stories'}: {len(sts)} stories, {done} done")
        o.append("")
    o.append("| Level | Story | Title | Status | Depth | Fix version | Depends on | Tasks | Tests | Files |")
    o.append("|---|---|---|---|---|---|---|---|---|---|")
    for i in sts:
        sid = str(i.get("id"))
        tk = tasks_of(docs, sid)
        td = f"{sum(1 for t in tk if t.get('status') in DONE_ROLES)}/{len(tk)}" if tk else "–"
        tc = tests_of(docs, sid)
        tp = f"{sum(1 for t in tc if t[1].lower() == 'pass')}/{len(tc)}" if tc else "–"
        nf = sum(1 for r in files_of(docs, sid) if str(r.get("state") or "planned") != "dropped")
        o.append(f"| {level.get(sid, 0)} | {sid} | {i.get('title', '')} | {docs.status_name(i.get('status'))} | "
                 f"{i.get('depth') or '–'} | {i.get('fix_version') or '–'} | "
                 f"{', '.join(map(str, i.get('depends_on') or [])) or '–'} | {td} | {tp} | {nf or '–'} |")
    return "\n".join(o)


# ---------------------------------------------------------------- trace

def _git_names(ref):
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
        out = subprocess.run(["git", "diff", "--name-only", ref], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        return None, None, str(getattr(e, "stderr", "") or e).strip()
    return top, [x for x in out.splitlines() if x], ""


def trace(docs, target, git_ref=None, repo=None):
    """Return (text, exit code): files of one item, or the items that touched a path."""
    idx = docs.item_index()
    live = [r for r in docs.filerecs if "_error" not in r and (not repo or str(r.get("repo") or "") == repo)]
    out = []
    if target in idx:
        recs = [r for r in live if r["_scope"] == target]
        title = idx[target].get("title", "")
        out.append(f"{target} {title}: {len(recs)} file(s)")
        if recs:
            out.append("| State | Path | Layer | Action | Task | Ref |")
            out.append("|---|---|---|---|---|---|")
        for r in recs:
            out.append(f"| {r.get('state') or 'planned'} | {r.get('path')} | {r.get('layer', '')} | "
                       f"{r.get('action', '')} | {r.get('task', '') or '–'} | {r.get('ref', '') or '–'} |")
        if not recs:
            out.append("No build record lists files for this item.")
        if git_ref:
            top, names, err = _git_names(git_ref)
            if names is None:
                return "\n".join(out + [f"git diff failed: {err}"]), 2
            docs_rel = os.path.relpath(docs.root, top).replace(os.sep, "/")
            names = [n for n in names if not (n == docs_rel or n.startswith(docs_rel + "/"))]
            touched = {str(r.get("path")) for r in recs if str(r.get("state") or "planned") in ("done", "unplanned")}
            extra = sorted(set(names) - touched)
            missing = sorted(touched - set(names))
            out.append("")
            out.append(f"git diff {git_ref}: {len(names)} file(s) outside the docs path")
            for n in extra:
                out.append(f"  in diff, not in record: {n}")
            for n in missing:
                out.append(f"  in record, not in diff: {n}")
            if not extra and not missing:
                out.append("  record and diff match.")
            return "\n".join(out), (1 if extra or missing else 0)
        return "\n".join(out), 0
    want = target.strip().lstrip("./")
    hits = [r for r in live if fnmatch.fnmatch(str(r.get("path")), want) or str(r.get("path")) == want
            or str(r.get("path")).endswith("/" + want)]
    if not hits:
        return f"No story or file matches '{target}'.", 1
    out.append(f"{want}: touched by {len({r['_scope'] for r in hits})} item(s)")
    out.append("| Item | Title | State | Path | Action | Ref |")
    out.append("|---|---|---|---|---|---|")
    for r in sorted(hits, key=lambda r: (r["_scope"], str(r.get("path")))):
        out.append(f"| {r['_scope']} | {idx.get(r['_scope'], {}).get('title', '')} | {r.get('state') or 'planned'} | "
                   f"{r.get('path')} | {r.get('action', '')} | {r.get('ref', '') or '–'} |")
    return "\n".join(out), 0


# ---------------------------------------------------------------- new-id

NEWID = {
    "initiative": (None, "I-", 3), "module": (None, "M", 2), "bug": (None, "BUG-", 3),
    "query": (None, "Q-", 3), "cr": (None, "CR-", 3), "dec": (None, "DEC-", 3),
    "hf": (None, "HF-", 3), "td": (None, "TD-", 3), "upg": (None, "UPG-", 3),
    "spk": (None, "SPK-", 3), "chr": (None, "CHR-", 3),
    "api": (None, "API-", 3), "evt": (None, "EVT-", 3),
    "sub-module": ("module", ".S", 2), "feature": ("sub-module", ".F", 2),
    "story": ("feature", "-US", 2), "task": ("story", "-T", 2), "subtask": ("task", "-ST", 2),
    "fr": ("feature", "-FR", 2), "br": ("feature", "-BR", 2), "ec": ("feature", "-EC", 2),
    "ac": ("story", "-AC", 2), "ev": ("feature", "-EV", 2), "tc": ("story", "-TC", 2), "sc": ("scope", "-SC", 2),
    "fl": ("scope", "-FL", 2), "nfr": ("initiative", "-NFR", 2),
}


def new_id(docs, kind, parent=None):
    if kind not in NEWID:
        raise SystemExit(f"unknown kind '{kind}'. Kinds: {', '.join(NEWID)}")
    ptype, sep, width = NEWID[kind]
    if ptype and not parent:
        raise SystemExit(f"'{kind}' needs a parent ({ptype} ID)")
    base = (parent or "") + sep
    corpus = "\n".join(d["text"] for d in docs.files.values())
    if os.path.exists(docs.tracker_path):
        with open(docs.tracker_path, encoding="utf-8") as f:
            corpus += "\n" + f.read()
    nums = [int(n) for n in re.findall(re.escape(base) + r"(\d+)(?![\d.])", corpus)]
    if kind == "dec":
        nums += [int(m) for f in docs.files for m in re.findall(r"^decisions/DEC-(\d+)", f)]
    return f"{base}{(max(nums) + 1 if nums else 1):0{width}d}"

# ---------------------------------------------------------------- main


def find_root(arg):
    if arg:
        return arg
    for cand in ("docs/pdlc", "."):
        if os.path.exists(os.path.join(cand, "tracker.yaml")):
            return cand
    return "docs/pdlc"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pdlc.py", description=__doc__.split("\n")[0])
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd")
    for name in ("lint", "board", "next", "new-id", "open"):
        sp = sub.add_parser(name)
        sp.add_argument("--root", help="the product's docs path (default: docs/pdlc)")
        if name == "lint":
            sp.add_argument("--fix", action="store_true", help="write computed dependency levels")
            sp.add_argument("--strict", action="store_true", help="treat warnings as errors")
        if name == "next":
            sp.add_argument("--team", choices=list(NEXT_TEAMS))
        if name == "new-id":
            sp.add_argument("kind")
            sp.add_argument("parent", nargs="?")
    sp = sub.add_parser("story")
    sp.add_argument("id", help="a story ID, for example M01.S02.F01-US02")
    sp.add_argument("--root", help="the product's docs path (default: docs/pdlc)")
    ip = sub.add_parser("index")
    ip.add_argument("--scope", help="a module, sub-module, feature, or scope ID; default all stories")
    ip.add_argument("--root", help="the product's docs path (default: docs/pdlc)")
    cp = sub.add_parser("contracts")
    cp.add_argument("id", nargs="?", help="one contract ID, for example API-012; default all")
    cp.add_argument("--root", help="the product's docs path (default: docs/pdlc)")
    tp = sub.add_parser("trace")
    tp.add_argument("target", help="a story, bug, or maintenance item ID, or a file path (globs allowed)")
    tp.add_argument("--root", help="the product's docs path (default: docs/pdlc)")
    tp.add_argument("--git", metavar="REF", help="compare an item's files with `git diff --name-only REF`")
    tp.add_argument("--repo", help="only files recorded for this code repository")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    docs = Docs(find_root(a.root))
    if a.cmd == "lint":
        rep, stale, changed = run_lint(docs, fix=a.fix)
        for w, m in rep.errors:
            print(f"ERROR   {w}: {m}")
        for w, m in rep.warnings:
            print(f"warning {w}: {m}")
        nc = uncommitted(docs)
        for p in nc or []:
            print(f"warning {p}: not committed")
        if changed:
            print(f"fixed   tracker.yaml: {changed} dependency levels updated")
        print(f"pdlc lint {VERSION}: {len(rep.errors)} errors, {len(rep.warnings)} warnings, "
              f"{len(docs.chain_docs())} files, {len(docs.items)} items, {len(docs.tasks)} tasks")
        return 1 if rep.errors or (a.strict and rep.warnings) else 0
    if a.cmd == "board":
        text = render_board(docs)
        with open(os.path.join(docs.root, "tracker.md"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"wrote {os.path.join(docs.root, 'tracker.md')}")
        return 0
    if a.cmd == "next":
        print(render_next(compute_next(docs, a.team)))
        return 0
    if a.cmd == "story":
        text, code = render_story(docs, a.id)
        print(text)
        return code
    if a.cmd == "index":
        print(render_index(docs, a.scope))
        return 0
    if a.cmd == "contracts":
        print(render_contracts(docs, a.id))
        return 0
    if a.cmd == "trace":
        text, code = trace(docs, a.target, a.git, a.repo)
        print(text)
        return code
    if a.cmd == "open":
        print(open_view(docs))
        return 0
    if a.cmd == "new-id":
        print(new_id(docs, a.kind, a.parent))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
