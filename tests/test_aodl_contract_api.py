from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT))

from aodl_contract import WIRE_SPEC, spec_revision, validate, validate_or_raise


class AodlContractApiTests(unittest.TestCase):
    def test_wire_and_revision(self):
        self.assertEqual(WIRE_SPEC, "hotl-0.2")
        self.assertEqual(len(spec_revision()), 16)

    def test_valid_fixture(self):
        doc = json.loads((ROOT / "examples/valid/pipeline.json").read_text())
        self.assertEqual(validate(doc), [])

    def test_unknown_harness_fails(self):
        doc = json.loads((ROOT / "examples/invalid/unknown-harness.json").read_text())
        issues = validate(doc)
        self.assertTrue(issues)
        blob = " ".join(str(i) for i in issues)
        self.assertIn("harness", blob.lower())

    def test_validate_or_raise(self):
        doc = json.loads((ROOT / "examples/invalid/unknown-version.json").read_text())
        with self.assertRaises(ValueError):
            validate_or_raise(doc)

    def test_source_hash_stable_on_plan_only_fields_not_required_here(self):
        # implementation-only plan change is a z0int concern; validator accepts plan mutability
        doc = json.loads((ROOT / "examples/valid/intent-loop.json").read_text())
        self.assertEqual(validate(doc), [])



def _fixture(rel: str) -> dict:
    return json.loads((ROOT / rel).read_text())


def _blob(issues) -> str:
    return " ".join(str(i) for i in issues)


class ContractHardeningTests(unittest.TestCase):
    """council_r2 seat1: crash, termination and humanGate-dominance defects."""

    # -- non-str / unhashable values must be Issues, never TypeError --------
    def test_non_str_endpoint_02_is_issue_not_crash(self):
        for side in ("from", "to"):
            doc = _fixture("examples/valid/pipeline.json")
            doc["intentGraph"]["edges"][0][side] = {"id": "intent"}
            issues = validate(doc)  # pre-fix: TypeError unhashable type: 'dict'
            self.assertIn("endpoint must be a node id string", _blob(issues))

    def test_non_str_endpoint_01_is_issue_not_crash(self):
        doc = _fixture("examples/valid/hotl-0.1-fanin.json")
        doc["edges"][0]["from"] = {"id": "x"}
        doc["edges"][0]["to"] = ["y"]
        blob = _blob(validate(doc))
        self.assertIn("from endpoint must be a node id string", blob)
        self.assertIn("to endpoint must be a node id string", blob)

    def test_unhashable_enum_values_are_issues(self):
        doc = _fixture("examples/valid/pipeline.json")
        doc["intentGraph"]["nodes"][0]["kind"] = {"k": 1}
        doc["intentGraph"]["nodes"][1]["ports"][0]["direction"] = ["in"]
        doc["intentGraph"]["edges"][0]["relation"] = {"r": 1}
        doc["policies"]["fanIn"] = {"f": 1}
        doc["eventLog"] = [{"eventId": "e1", "type": {"t": 1}, "sourceHash": "0" * 64,
                            "revision": 0, "causalParents": [], "payload": {}}]
        blob = _blob(validate(doc))
        for needle in ("kind", "direction invalid", "relation", "unknown event type"):
            self.assertIn(needle, blob)

    # -- constraints.termination.on must resolve ----------------------------
    def test_termination_garbage_fails(self):
        for on in ("anything.at.all", "nodot", "", "verifier.", ".succeeded", 42, None):
            doc = _fixture("examples/valid/pipeline.json")
            doc["constraints"]["termination"]["on"] = on
            self.assertTrue(validate(doc), f"termination.on={on!r} must fail")

    def test_termination_kind_must_be_present(self):
        doc = _fixture("examples/valid/pipeline.json")  # has a verifier, no humanGate
        doc["constraints"]["termination"]["on"] = "humanGate.approved"
        self.assertIn("requires a humanGate node", _blob(validate(doc)))
        doc = _fixture("examples/valid/fanout-fanin.json")  # no verifier
        doc["constraints"]["termination"]["on"] = "verifier.succeeded"
        self.assertIn("requires a verifier node", _blob(validate(doc)))

    def test_termination_state_vocabulary(self):
        doc = _fixture("examples/valid/pipeline.json")
        doc["constraints"]["termination"]["on"] = "verifier.approved"  # approve is a gate state
        self.assertIn("not a valid", _blob(validate(doc)))
        doc["constraints"]["termination"]["on"] = "verifier.exploded"
        self.assertIn("not a valid", _blob(validate(doc)))
        doc["constraints"]["termination"] = "verifier.succeeded"
        self.assertIn("termination must be an object", _blob(validate(doc)))

    def test_termination_resolves_node_id_and_kind(self):
        doc = _fixture("examples/valid/pipeline.json")
        for on in ("verify.succeeded", "verifier.failed", "intent.succeeded", "task.cancelled"):
            doc["constraints"]["termination"]["on"] = on
            self.assertEqual(validate(doc), [], on)

    # -- humanGate seriality / dominance ------------------------------------
    def test_gated_ledger_valid(self):
        self.assertEqual(validate(_fixture("examples/valid/gated-ledger.json")), [])

    def test_humangate_deleted_fails(self):
        self.assertIn("requires a humanGate node",
                      _blob(validate(_fixture("examples/invalid/humangate-missing.json"))))

    def test_humangate_bypass_fails(self):
        blob = _blob(validate(_fixture("examples/invalid/humangate-bypass.json")))
        self.assertIn("does not dominate", blob)
        self.assertIn("ledger", blob)

    def test_humangate_not_in_series_fails(self):
        doc = _fixture("examples/valid/gated-ledger.json")
        # gate only observes; nothing upstream of it -> not on the commit path
        edges = doc["intentGraph"]["edges"]
        for e in edges:
            if e["id"] == "e-verify-owner":
                e["from"], e["to"] = "owner", "verify"
                e["relation"] = "observation"
        edges.append({**edges[0], "id": "e-verify-ledger", "relation": "data",
                      "from": "verify", "to": "ledger"})
        self.assertIn("not in series", _blob(validate(doc)))

    def test_observation_backedge_from_gate_is_not_a_bypass(self):
        doc = _fixture("examples/valid/gated-ledger.json")
        edges = doc["intentGraph"]["edges"]
        edges.append({**edges[0], "id": "e-ledger-intent", "relation": "observation",
                      "from": "ledger", "to": "intent"})
        doc["policies"]["kinds"] = ["sequence", "retry"]
        self.assertEqual(validate(doc), [])

    def test_every_valid_fixture_still_passes(self):
        for path in sorted((ROOT / "examples/valid").glob("*.json")):
            with self.subTest(path=path.name):
                self.assertEqual([str(i) for i in validate(json.loads(path.read_text()))], [])


if __name__ == "__main__":
    unittest.main()
