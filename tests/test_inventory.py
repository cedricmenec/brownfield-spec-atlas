import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bsa.architecture import architecture
from bsa.cli import initialize, main
from bsa.domain import build_domain_map
from bsa.evidence import EvidenceResolver
from bsa.inventory import inventory, read_text_blob
from bsa.recon import recognize

FIXTURES = Path(__file__).parent / "fixtures"


class InventoryTests(unittest.TestCase):
    def test_exact_snapshot_counts_exclusions_and_content_reads(self):
        for fixture, names, expected in (
            ("a", ["invitations.ts", "synthetic-secret.env"], (1, 1)),
            ("b", ["orders.py", "contradictory_contract.py"], (2, 0)),
        ):
            with self.subTest(fixture=fixture), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                source = root / "source"
                source.mkdir()
                for name in names:
                    (source / name).write_bytes((FIXTURES / fixture / name).read_bytes())
                subprocess.run(["git", "init", "-q", source], check=True)
                subprocess.run(["git", "-C", source, "add", "."], check=True)
                subprocess.run([
                    "git", "-C", source, "-c", "user.name=BSA", "-c",
                    "user.email=bsa@example.invalid", "commit", "-qm", "Synthetic source",
                ], check=True)
                out = root / "run"
                manifest = initialize(source, "HEAD", out, [])
                (source / "untracked.py").write_text("ignored = True\n")
                with patch("bsa.inventory.read_text_blob", wraps=read_text_blob) as read:
                    result, ledger = inventory(source, manifest["source_commit"], [])
                self.assertEqual((result["eligible"], result["excluded"]), expected)
                self.assertEqual(read.call_count, expected[0])
                self.assertEqual({unit["path"] for unit in ledger["units"]}, set(names))
                if fixture == "a":
                    self.assertIn("potential-secret", {unit["reason"] for unit in ledger["units"]})
                recon = recognize(source, manifest)
                self.assertEqual(recon["status"], "partial")
                self.assertEqual(recon["adapter"], "git-text")
                language, symbol = (
                    ("typescript", "postInvitation") if fixture == "a"
                    else ("python", "place_order")
                )
                components = recon["components"]
                self.assertEqual(len(components), expected[0])
                self.assertTrue(all(item["language"] == language for item in components))
                self.assertIn(symbol, {decl["name"] for item in components
                                       for decl in item["declarations"]})
                views = architecture(source, manifest)
                self.assertEqual(views["views"]["deployment"]["status"], "unknown")
                self.assertIn("flowchart TB", views["diagram_mermaid"])
                self.assertTrue(views["evidence"])
                resolver = EvidenceResolver(source, manifest["source_commit"])
                references = {item["id"]: item for item in views["evidence"]}
                for item in views["views"]["interfaces"]["declarations"]:
                    resolver.verify(references[item["evidence_id"]])
                capability, actor, term, anchor = (
                    ("Tenant invitations", "Administrator", "Invitation", 12) if fixture == "a"
                    else ("Order lifecycle", "Order owner", "Order", 11)
                )
                domain = build_domain_map(source, manifest, [{
                    "name": capability, "actors": [actor], "responsibility": capability,
                    "glossary": {term: f"A record managed by {capability}"},
                    "dependencies": [],
                    "anchor": {"path": names[0], "start_line": anchor, "end_line": anchor},
                }])
                proposed = domain["capabilities"][0]
                self.assertEqual(proposed["name"], capability)
                self.assertEqual(proposed["actors"], [actor])
                self.assertEqual(proposed["boundary_status"], "hypothesis")
                resolver.verify(domain["evidence"][0])
                with patch("builtins.print"):
                    self.assertEqual(main(["inventory", "--run", str(out)]), 0)
                self.assertEqual(json.loads((out / "inventory.json").read_text()), result)
                self.assertEqual(json.loads((out / "scope-ledger.json").read_text()), ledger)

    def test_javascript_monorepo_recon_uses_closest_screened_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / "source"
            for name, content in {
                "package.json": "{}",
                "apps/web/package.json": "{}",
                "apps/web/src/api.mjs": "export async function listOrders() {}\n",
                "services/stock/pyproject.toml": "[project]\nname = 'stock'\n",
                "services/stock/stock.py": "def reserve(): pass\n",
                "tools/package.json": "{}",
                "tools/unknown.rb": "def tool; end\n",
            }.items():
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            subprocess.run(["git", "init", "-q", source], check=True)
            subprocess.run(["git", "-C", source, "add", "."], check=True)
            subprocess.run([
                "git", "-C", source, "-c", "user.name=BSA", "-c",
                "user.email=bsa@example.invalid", "commit", "-qm", "Monorepo fixture",
            ], check=True)
            manifest = initialize(source, "HEAD", root / "run", ["tools/package.json"])
            result = architecture(source, manifest)
            components = {component["path"]: component for component in result["components"]}
            js = components["apps/web/src/api.mjs"]
            self.assertEqual(js["language"], "javascript")
            self.assertEqual(js["package_manifests"], ["apps/web/package.json"])
            self.assertEqual(js["declarations"][0]["name"], "listOrders")
            self.assertEqual(js["limitation"], "text-only-declarations")
            resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
            for reference in result["evidence"]:
                resolver.verify(reference)
            self.assertEqual(
                components["services/stock/stock.py"]["package_manifests"], ["services/stock/pyproject.toml"],
            )
            self.assertEqual(components["tools/unknown.rb"]["language"], "unknown")
            self.assertEqual(components["tools/unknown.rb"]["package_manifests"], ["package.json"])
