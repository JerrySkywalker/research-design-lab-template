"""Compatibility and failure-path tests for optional research knowledge."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

from scripts.validate_hrk import ValidationError, validate

TEMPLATE = Path(__file__).resolve().parents[1]
EXAMPLE = TEMPLATE / "examples" / "hierarchical-research-knowledge"
SOURCE = "evidence/INSTRUMENT-LOG.md"
ROOT_VIEWS = [f"memory/{view}.md" for view in ("MEMORY", "BASELINES", "LINEAGE")]
FOCUS_VIEWS = [f"memory/systems/signal-bench/{view}.md" for view in ("MEMORY", "BASELINES", "LINEAGE")]
OPTIONAL_VIEW = "memory/systems/comparison-bench/MEMORY.md"


def write_json(root: Path, name: str, data: dict) -> None:
    (root / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=.git/no-hooks", *args],
        cwd=root,
        stderr=subprocess.STDOUT,
    )


class LegacyMemoryTests(unittest.TestCase):
    def test_shipped_single_layer_is_inactive(self):
        self.assertFalse((TEMPLATE / "memory/hierarchy.json").exists())
        manifest = (TEMPLATE / "memory/manifest.json").read_bytes()
        self.assertEqual(json.loads(manifest), {"schema": "rf.memory/1", "records": {}})
        self.assertIsNone(validate(TEMPLATE))

    def test_legacy_instance_needs_no_hierarchy_or_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            instance = Path(folder)
            self.assertIsNone(validate(instance))
            (instance / "memory").mkdir()
            (instance / "memory/MEMORY.md").write_text("An existing approved summary.", encoding="utf-8")
            (instance / "memory/manifest.json").write_text('{"schema":"rf.memory/1","records":{"old":{}}}',
                                                               encoding="utf-8")
            self.assertIsNone(validate(instance, mode="routine"))
            self.assertEqual((instance / "memory/MEMORY.md").read_text(encoding="utf-8"),
                             "An existing approved summary.")


class HierarchicalKnowledgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        workspace = tempfile.TemporaryDirectory()
        cls.addClassCleanup(workspace.cleanup)
        cls.workspace = Path(workspace.name)
        cls.fixture = cls.workspace / "fixture"
        cls.fixture.mkdir()
        evidence = cls.fixture / SOURCE
        evidence.parent.mkdir()
        shutil.copyfile(EXAMPLE / SOURCE, evidence)
        git(cls.fixture, "init", "--quiet", "-b", "synthetic")
        git(cls.fixture, "config", "core.autocrlf", "false")
        git(cls.fixture, "config", "user.name", "Synthetic Fixture")
        git(cls.fixture, "config", "user.email", "fixture@example.invalid")
        git(cls.fixture, "add", SOURCE)
        git(cls.fixture, "commit", "--quiet", "-m", "Record the synthetic instrument log")
        cls.commit = git(cls.fixture, "rev-parse", "HEAD").decode().strip()
        source = {
            "source_id": "SYNTH-LOG-01",
            "path": SOURCE,
            "commit": cls.commit,
            "sha256": hashlib.sha256(git(cls.fixture, "cat-file", "blob", f"{cls.commit}:{SOURCE}")).hexdigest(),
            "visibility": "PUBLIC",
        }

        hierarchy = json.loads((EXAMPLE / "hierarchy.example.json").read_bytes())
        for node in hierarchy["nodes"]:
            approved = {}
            for view, entry in node["knowledge_files"].items():
                candidate = EXAMPLE / entry["candidate_path"]
                for name in (entry["path"], entry["candidate_path"]):
                    path = cls.fixture / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(candidate, path)
                approved[view] = {
                    "view": view,
                    "approval_status": "APPROVED",
                    "approval_ref": f"synthetic-fixture/{node['id']}/{view}",
                    "sha256": entry["sha256"],
                    "sources": [source],
                }
            write_json(cls.fixture, node["manifest_path"], {"schema": "rf.memory/1", "records": approved})
        write_json(cls.fixture, "memory/hierarchy.json", hierarchy)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=self.workspace)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "instance"
        shutil.copytree(self.fixture, self.root)
        self.hierarchy = json.loads((self.root / "memory/hierarchy.json").read_bytes())
        self.lab, self.focus, self.optional = self.hierarchy["nodes"]

    def save_hierarchy(self):
        write_json(self.root, "memory/hierarchy.json", self.hierarchy)

    def change_index(self, change):
        file = self.lab["manifest_path"]
        index = json.loads((self.root / file).read_bytes())
        change(index["records"]["MEMORY"])
        write_json(self.root, file, index)

    def test_cold_start(self):
        self.assertEqual(validate(self.root), ROOT_VIEWS + FOCUS_VIEWS)

    def test_routine(self):
        self.assertEqual(validate(self.root, mode="routine"), [ROOT_VIEWS[0], FOCUS_VIEWS[0]])

    def test_topic_review_adds_optional_scope_and_defaults_to_focus(self):
        self.assertEqual(validate(self.root, mode="topic_review", topic="BENCH-02"),
                         [ROOT_VIEWS[0], FOCUS_VIEWS[0], OPTIONAL_VIEW])
        self.assertEqual(validate(self.root, mode="topic_review"), [ROOT_VIEWS[0]] + FOCUS_VIEWS)

    def test_lineage_and_baseline_can_be_read_before_history(self):
        route = validate(self.root, structure_only=True)
        self.assertEqual(route, [])
        baseline = (self.root / ROOT_VIEWS[1]).read_text(encoding="utf-8")
        lineage = (self.root / ROOT_VIEWS[2]).read_text(encoding="utf-8")
        self.assertIn("BL-LAB-01", baseline)
        self.assertIn("inconclusive", baseline)
        self.assertIn("Reference Rig to Signal Bench", lineage)
        self.assertIn("Retain BENCH-01", lineage)
        self.assertIn("BENCH-02 alongside BENCH-01", lineage)

    def test_source_recovers_from_bundle_without_original_branch(self):
        bundle = self.root.parent / "archive.bundle"
        git(self.root, "bundle", "create", str(bundle), "synthetic")
        restored = self.root.parent / "restored"
        restored.mkdir()
        git(restored, "init", "--quiet")
        git(restored, "bundle", "verify", str(bundle))
        git(restored, "fetch", "--quiet", str(bundle), "refs/heads/synthetic:refs/heads/recovered")
        git(restored, "switch", "--quiet", "recovered")
        shutil.copytree(self.root / "memory", restored / "memory")
        shutil.copytree(self.root / "candidates", restored / "candidates")
        self.assertEqual(validate(restored), ROOT_VIEWS + FOCUS_VIEWS)

    def test_cycle(self):
        self.focus["parent_id"] = "BENCH-02"
        self.optional["parent_id"] = "BENCH-01"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "cycle"):
            validate(self.root)

    def test_orphan(self):
        self.optional["parent_id"] = "MISSING"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "orphan"):
            validate(self.root)

    def test_duplicate_id(self):
        self.optional["id"] = "BENCH-01"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "duplicate node ID"):
            validate(self.root)

    def test_path_escape(self):
        self.lab["knowledge_files"]["MEMORY"]["candidate_path"] = "../outside.md"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "escaping relative path"):
            validate(self.root)

    def test_missing_required_view(self):
        (self.root / FOCUS_VIEWS[1]).unlink()
        with self.assertRaisesRegex(ValidationError, "missing required view"):
            validate(self.root)

    def test_public_route_cannot_require_restricted_scope(self):
        self.focus["visibility"] = "RESTRICTED"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "public route requires restricted scope"):
            validate(self.root, allow_restricted=True)

    def test_restricted_topic_requires_explicit_access(self):
        self.optional["visibility"] = "RESTRICTED"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "requires restricted access"):
            validate(self.root, mode="topic_review", topic="BENCH-02")
        self.assertEqual(validate(self.root), ROOT_VIEWS + FOCUS_VIEWS)
        self.assertEqual(validate(self.root, mode="topic_review", topic="BENCH-02", allow_restricted=True)[-1],
                         OPTIONAL_VIEW)

    def test_public_view_cannot_use_restricted_source(self):
        self.change_index(lambda record: record["sources"][0].update(visibility="RESTRICTED"))
        with self.assertRaisesRegex(ValidationError, "restricted source"):
            validate(self.root)

    def test_unapproved_activation_and_inactive_required_scope(self):
        self.focus["approval_status"] = "PENDING"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "unapproved activation"):
            validate(self.root)
        self.focus["active"] = False
        self.save_hierarchy()
        self.assertEqual(validate(self.root, structure_only=True), [])
        with self.assertRaisesRegex(ValidationError, "inactive or unapproved"):
            validate(self.root)

    def test_expired_approval(self):
        self.change_index(lambda record: record.update(expires_on="2030-05-10"))
        self.assertEqual(validate(self.root, today=date(2030, 5, 9)), ROOT_VIEWS + FOCUS_VIEWS)
        with self.assertRaisesRegex(ValidationError, "expired"):
            validate(self.root, today=date(2030, 5, 10))

    def test_candidate_and_formal_digest_drift(self):
        paths = [ROOT_VIEWS[0], self.lab["knowledge_files"]["MEMORY"]["candidate_path"]]
        for name in paths:
            with self.subTest(path=name):
                file = self.root / name
                original = file.read_bytes()
                file.write_bytes(original + b"\nDrift.\n")
                with self.assertRaisesRegex(ValidationError, "content digest drift"):
                    validate(self.root)
                file.write_bytes(original)

    def test_source_digest_drift_and_missing_fixed_source(self):
        self.change_index(lambda record: record["sources"][0].update(sha256="a" * 64))
        with self.assertRaisesRegex(ValidationError, "source digest drift"):
            validate(self.root)
        self.change_index(lambda record: record["sources"][0].update(commit="1" * 40))
        with self.assertRaisesRegex(ValidationError, "unavailable"):
            validate(self.root)

    def test_tracked_ref_detects_relevant_change_only(self):
        self.change_index(lambda record: record["sources"][0].update(tracked_ref="refs/heads/synthetic"))
        git(self.root, "commit", "--quiet", "--allow-empty", "-m", "An unrelated change")
        self.assertEqual(validate(self.root), ROOT_VIEWS + FOCUS_VIEWS)
        (self.root / SOURCE).write_text("Changed lab observations.", encoding="utf-8")
        git(self.root, "add", SOURCE)
        git(self.root, "commit", "--quiet", "-m", "Change the source")
        with self.assertRaisesRegex(ValidationError, "tracked source drift"):
            validate(self.root)

    def test_invalid_mode_and_route_mismatch(self):
        with self.assertRaisesRegex(ValidationError, "invalid loading mode"):
            validate(self.root, mode="unknown")
        self.hierarchy["load_modes"]["routine"]["full"].append("LINEAGE")
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "invalid loading modes"):
            validate(self.root)

    def test_focus_must_be_required(self):
        self.hierarchy["active_focus"] = "BENCH-02"
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "focus is outside"):
            validate(self.root)

    def test_declared_children_match_parent_route(self):
        self.lab["required_children"] = []
        self.save_hierarchy()
        with self.assertRaisesRegex(ValidationError, "required child mapping mismatch"):
            validate(self.root)


if __name__ == "__main__":
    unittest.main()
