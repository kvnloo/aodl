#!/usr/bin/env python3
"""The aodl command, run the way an agent runs it: through skills/aodl/aodl, from a clean directory, no network."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aodl_contract import plans as P  # noqa: E402
from aodl_contract import validate, validate_run_record  # noqa: E402

BAD: list[str] = []


def ok(cond: object, what: str) -> None:
    if not cond:
        BAD.append(what)
        print(f"FAIL {what}")


class Box:
    """A throwaway home, store and working directory, with the skill folder linked in like an install."""

    def __init__(self, tmp: str):
        self.dir = Path(tmp)
        self.store = self.dir / "store"
        self.bin = self.dir / "skill"
        self.bin.symlink_to(ROOT / "skills" / "aodl")
        self.env = {"PATH": os.environ["PATH"], "HOME": tmp, "AODL_FLOW_HOME": str(self.store)}

    def run(self, *args: str) -> tuple[int, str]:
        r = subprocess.run([sys.executable, str(self.bin / "aodl"), *args], cwd=self.dir, env=self.env,
                           capture_output=True, text=True, timeout=30)
        ok("Traceback" not in r.stderr, f"no traceback from {args}: {r.stderr[-300:]}")
        return r.returncode, r.stdout + r.stderr

    def plan(self, *extra: str, goal: str = "make it fast", method: str = "solo") -> str:
        code, out = self.run("plan", goal, "--method", method, "--why", "one try first", "--check", "bench", *extra)
        ok(code == 0, f"plan is accepted: {out}")
        return out.split(":")[0]

    def edit(self, ident: str, **change) -> None:
        p = self.store / "contracts" / f"{ident}.json"
        p.write_text(json.dumps({**json.loads(p.read_text()), **change}))


def documents() -> None:
    for m in P.METHODS["methods"]:
        n = m["agents"]
        for by in ("script", "person"):
            doc = P.document("g", m["id"], n, 2, by, "0" * 64)
            ok(validate(doc) == [], f"{m['id']} checked by {by} is a valid graph")
            workers = [x for x in doc["intentGraph"]["nodes"] if x["kind"] == "executor" and x["id"] != "merge"]
            ok(m["shape"] == "person" or len(workers) == n, f"{m['id']} has {n} workers")
    ok(len(P.ALIAS) == sum(1 + len(m["aliases"]) for m in P.METHODS["methods"]), "no alias names two methods")


def loop(box: Box) -> None:
    i = box.plan("--better", "lower")
    for score, want in (("1100", 0), ("1084", 0), ("1084", 0), ("1084", 3)):
        code, out = box.run("record", i, "--score", score)
        ok(code == want, f"score {score} exits {want}: {out}")
    ok("PLATEAU" in out and "do not retry" in out, "a plateau says what to do")
    code, _ = box.run("change", i, "--bottleneck", "capability", "--what", "try again")
    ok(code == 2, "a retry dressed up as a change is refused")
    ok(box.run("change", i, "--bottleneck", "knowledge", "--to", "scout", "--what", "read papers")[0] == 0, "a change is accepted")
    ok(box.run("status")[0] == 0, "after a change the plateau is cleared")
    box.run("record", i, "--score", "1084")
    ok("widen" in box.run("record", i, "--score", "1090")[1], "a change that did not help widens the loop")
    box.run("change", i, "--bottleneck", "capability", "--to", "shared-board", "--what", "six agents")
    box.run("record", i, "--broken")
    ok("aodl brief" in box.run("record", i, "--score", "1084")[1], "two changes that did not help ask for a person")
    code, out = box.run("brief", i, "--question", "what beats 1084?", "--help-wanted", "one idea")
    ok(code == 0 and "1100" in out and "read papers" in out, "the brief carries the evidence")
    ok("WAITING ON A PERSON" in box.run("status")[1], "a brief stays visible")
    ok(box.run("close", i, "--as", "failed")[0] == 0, "a failed plan closes")
    rows = [json.loads(x) for x in (box.store / "records" / "plans.jsonl").read_text().splitlines()]
    ok([r["pattern"]["id"] for r in rows] == ["solo", "scout", "shared-board"], "every method tried leaves a record")
    ok(all(validate_run_record(r) == [] for r in rows), "the records validate")
    ok("scout" in box.run("patterns", "scout")[1] and "1084" in box.run("patterns", "scout")[1], "past runs show up next time")


def improving(box: Box) -> None:
    i = box.plan("--better", "higher", "--min-gain", "1")
    for score in ("10", "12", "10", "14", "10"):
        code, _ = box.run("record", i, "--score", score)
    ok(code == 0, "one bad try after a gain is not a plateau")
    ok(box.run("record", i, "--score", "14.5")[0] == 3, "a gain under --min-gain is a tie")
    j = box.plan()
    box.run("record", j, "--failed")
    ok(box.run("record", j, "--passed")[0] == 0 and box.run("close", j, "--as", "done")[0] == 0, "a pass closes as done")
    ok(box.run("record", j, "--passed")[0] == 2, "a closed plan takes no more results")


def refusals(box: Box) -> None:
    for why, args in {
        "no method": ("plan", "x", "--why", "w", "--check", "c"),
        "unknown method": ("plan", "x", "--method", "swarm", "--why", "w", "--check", "c"),
        "empty check": ("plan", "x", "--method", "solo", "--why", "w", "--check", " "),
        "worker checks itself": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--worker", "a", "--checked-by", "A"),
        "solo with many": ("plan", "x", "--method", "solo", "--agents", "4", "--why", "w", "--check", "c"),
        "too many": ("plan", "x", "--method", "split", "--agents", "9999", "--why", "w", "--check", "c"),
        "missing plan": ("status", "nope"),
        "path escape": ("status", "../../etc/passwd"),
    }.items():
        ok(box.run(*args)[0] == 2, f"refused: {why}")
    ok(not (box.store / "contracts").exists(), "a refused plan saves nothing")
    i = box.plan()
    ok(box.run("close", i, "--as", "done")[0] == 2, "not done without a result")
    ok(box.run("record", i, "--score", "3")[0] == 2, "a score needs a direction")


def faults(box: Box) -> None:
    now = time.time()
    late = box.plan(goal="never started")
    box.edit(late, created=now - 3600)
    dead = box.plan(goal="dead worker")
    gone = subprocess.Popen([sys.executable, "-c", ""])
    gone.wait()
    box.run("start", dead, "--pid", str(gone.pid))
    quiet = box.plan(goal="silent worker")
    box.run("start", quiet)
    box.edit(quiet, started={"t": now - 7200, "by": "x", "pid": None, "host": "h"})
    broken = box.plan(goal="broken graph")
    box.edit(broken, aodl={"specVersion": "0.2"})
    shape = box.plan(goal="lost fields")
    box.edit(shape, attempts="oops")
    (box.store / "contracts" / "cut.json").write_text('{"id": "cut", ')
    code, out = box.run("status", "--json")
    got = {r["id"]: r["state"] for r in json.loads(out)["plans"]}
    want = {late: "NOT STARTED", dead: "DEAD", quiet: "SILENT", broken: "INVALID", shape: "CORRUPT", "cut": "CORRUPT"}
    ok(got == want, f"every fault is named: {got}")
    ok(code == 3, "status exits 3 when something needs attention")
    ok(box.run("check", broken)[0] == 1, "check exits 1 on an invalid plan")
    ok(box.run("status", "cut")[0] == 2, "a corrupt plan is an error, not an empty answer")
    (box.store / "records").mkdir()
    (box.store / "records" / "x.jsonl").write_text('{"schema": "nope"}\nnot json\n')
    code, out = box.run("patterns")
    ok(code == 3 and out.count("BAD RECORD") == 2, "bad records are counted out loud")


def plugin_contracts(box: Box) -> None:
    """Contracts a harness plugin wrote into the same store are read from the board, not from their own flag."""
    import sqlite3
    db = box.dir / "kanban.db"
    con = sqlite3.connect(db)
    con.executescript("""create table tasks (id text, status text); create table task_links (parent_id text, child_id text);
        insert into tasks values ('t1','done'),('t2','todo'),('t9','blocked'); insert into task_links values ('t9','t2'),('t1','t2');""")
    con.close()
    box.env["HERMES_KANBAN_DB"] = str(db)
    d = box.store / "contracts"
    d.mkdir(parents=True)
    base = {"valid": True, "created": time.time() - 9e4, "goal": "g", "status": "dispatched"}
    cards = {"target": "kanban", "t": base["created"], "cards": [{"card": "t1"}, {"card": "t2"}]}
    (d / "c1.json").write_text(json.dumps({**base, "id": "c1", "dispatch": cards}))
    (d / "c2.json").write_text(json.dumps({**base, "id": "c2", "status": "drafted"}))
    code, out = box.run("status")
    ok("1 of 2 cards done; t2 is todo, waiting on t9 (blocked)" in out, f"a stuck card names its blocker: {out}")
    ok("NOT STARTED  c2" in out and code == 3, "an old draft is visible")
    ok(box.run("record", "c1", "--passed")[0] == 2, "a plugin's contract is not edited here")
    ok(box.run("close", "--stale", "--before", time.strftime("%Y-%m-%d", time.localtime(time.time() + 86400)),
               "--as", "abandoned")[0] == 0, "stale plans close together")
    ok("c2" not in box.run("status")[1] and "c1" in box.run("status")[1], "a stuck plan is not swept away as stale")


def launcher(tmp: Path) -> None:
    copy = tmp / "copied"
    copy.mkdir()
    (copy / "aodl").write_bytes((ROOT / "skills" / "aodl" / "aodl").read_bytes())
    r = subprocess.run([sys.executable, str(copy / "aodl"), "status"], capture_output=True, text=True)
    ok(r.returncode != 0 and "not an aodl checkout" in r.stderr, "a copied skill fails with a reason")



def hardening(box: Box) -> None:
    """Boundary and fault hardening for plan creation, recording, process checks, record reading, and CLI validation."""
    from aodl_contract import cli as aodl_cli

    # 1. --agents 0 and empty/non-finite plan arguments must be refused
    for why, args in {
        "agents 0 solo": ("plan", "x", "--method", "solo", "--agents", "0", "--why", "w", "--check", "c"),
        "agents 0 split": ("plan", "x", "--method", "split", "--agents", "0", "--why", "w", "--check", "c"),
        "empty checked-by": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--checked-by", " "),
        "empty worker": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--worker", " "),
        "empty suite": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--suite", " "),
        "empty model": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--model", " "),
        "nan min-gain": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--min-gain", "nan"),
        "neg min-gain": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--min-gain", "-1"),
        "zero start-within": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--start-within", "0"),
        "inf silent-after": ("plan", "x", "--method", "solo", "--why", "w", "--check", "c", "--silent-after", "inf"),
    }.items():
        ok(box.run(*args)[0] == 2, f"hardening refused: {why}")

    old_home = os.environ.get("AODL_FLOW_HOME")
    os.environ["AODL_FLOW_HOME"] = str(box.store)
    try:
        for label, fn in (
            ("bad better", lambda: P.new_plan("g", "solo", "w", "c", "script", "agent", 1, 2, "up", 0.0, 30, 60, None, "s", [])),
            ("bool patience", lambda: P.new_plan("g", "solo", "w", "c", "script", "agent", 1, True, None, 0.0, 30, 60, None, "s", [])),
            ("bool agents", lambda: P.new_plan("g", "solo", "w", "c", "script", "agent", True, 2, None, 0.0, 30, 60, None, "s", [])),
        ):
            raised = False
            try:
                fn()
            except P.PlanError:
                raised = True
            ok(raised, f"hardening API refused: {label}")

        # 2. start() must refuse pid <= 0 and empty --by; _alive() must never os.kill(0/-1, 0)
        i = box.plan("--better", "lower")
        ok(box.run("start", i, "--pid", "0")[0] == 2, "start refuses pid 0")
        ok(box.run("start", i, "--pid", "-1")[0] == 2, "start refuses negative pid")
        ok(box.run("start", i, "--by", "  ")[0] == 2, "start refuses empty --by")
        host = __import__("socket").gethostname()
        ok(P._alive({"pid": 0, "host": host}) is None, "_alive ignores pid 0")
        ok(P._alive({"pid": -1, "host": host}) is None, "_alive ignores negative pid")
        ok(P._alive({"pid": True, "host": host}) is None, "_alive ignores bool pid")

        # 3. record() must refuse NaN/inf score, tokens <= 0, and broken+score/passed; progress() ignores invalid passed
        ok(box.run("record", i, "--score", "nan")[0] == 2, "record refuses NaN score")
        ok(box.run("record", i, "--score", "inf")[0] == 2, "record refuses inf score")
        ok(box.run("record", i, "--score", "10", "--tokens", "0")[0] == 2, "record refuses 0 tokens")
        ok(box.run("record", i, "--score", "10", "--tokens", "-5")[0] == 2, "record refuses negative tokens")
        ok(box.run("record", i, "--broken", "--score", "10")[0] == 2, "record refuses --broken with --score")
        raised = False
        try:
            P.record(i, True, None, "", None, True)
        except P.PlanError:
            raised = True
        ok(raised, "API record refuses broken=True with passed=True")
        synth_plan = {"revision": 0, "patience": 2, "better": None, "min_gain": 0.0,
                      "attempts": [{"rev": 0, "valid": False, "passed": True, "score": None}]}
        ok(P.progress(synth_plan)["passed"] is False, "progress ignores passed=True on invalid attempt")

        # 4. change() must refuse --agents 0 and empty --to
        ok(box.run("change", i, "--bottleneck", "capability", "--to", "split", "--agents", "0", "--what", "try zero")[0] == 2,
           "change refuses --agents 0")
        ok(box.run("change", i, "--bottleneck", "knowledge", "--to", "", "--what", "empty target")[0] == 2,
           "change refuses empty --to")

        # 5. results_by_suite keeps invalid runs of a scored task in that task's group (not phantom task="")
        j = box.plan("--better", "lower", goal="scored mixed validity")
        ok(box.run("record", j, "--score", "100")[0] == 0, "valid score recorded")
        ok(box.run("change", j, "--bottleneck", "knowledge", "--to", "scout", "--what", "read docs")[0] == 0, "changed to scout")
        ok(box.run("record", j, "--broken")[0] == 0, "broken attempt recorded on rev 1")
        ok(box.run("close", j, "--as", "failed")[0] == 0, "plan closed with mixed valid+invalid scored revs")
        recs, bad_recs = P.read_records()
        ok(not bad_recs and len(recs) == 2, f"closed plan wrote 2 valid records: {bad_recs}")
        grouped = P.results_by_suite(recs)
        ok(len(grouped) == 1 and grouped[0]["task"] == j and len(grouped[0]["arms"]) == 2,
           f"invalid run of scored task stays in task group: {grouped}")

        # 6. read_records catches non-UTF8 file without crashing
        (box.store / "records").mkdir(parents=True, exist_ok=True)
        (box.store / "records" / "badbytes.jsonl").write_bytes(b"\xff\xfe\x00\n")
        try:
            _, bad2 = P.read_records()
            ok(any(b.startswith("badbytes.jsonl:0:") for b in bad2), f"read_records reports non-UTF8 file: {bad2}")
        except Exception as e:
            ok(False, f"read_records crashed on non-UTF8 file: {type(e).__name__}: {e}")

        # 7. aodl-validate CLI handles missing / corrupt / non-UTF8 JSON with exit 2 (no traceback)
        missing = str(box.dir / "does-not-exist.json")
        bad_json = box.dir / "bad.json"
        bad_json.write_text("{not json", encoding="utf-8")
        bad_utf8 = box.dir / "bad_utf8.json"
        bad_utf8.write_bytes(b"\xff\xfe")
        for label, target in (("missing file", missing), ("invalid JSON", str(bad_json)), ("non-UTF8 file", str(bad_utf8))):
            try:
                ok(aodl_cli.main([target]) == 2, f"aodl-validate exits 2 on {label}")
            except Exception as e:
                ok(False, f"aodl-validate crashed on {label}: {type(e).__name__}: {e}")
    finally:
        if old_home is None:
            os.environ.pop("AODL_FLOW_HOME", None)
        else:
            os.environ["AODL_FLOW_HOME"] = old_home


def main() -> int:
    documents()
    for case in (loop, improving, refusals, faults, plugin_contracts, hardening):
        with tempfile.TemporaryDirectory(prefix="aodl-plans-") as tmp:
            case(Box(tmp))
    with tempfile.TemporaryDirectory(prefix="aodl-plans-") as tmp:
        launcher(Path(tmp))
    print(f"plans: {'FAIL' if BAD else 'ok'}")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
