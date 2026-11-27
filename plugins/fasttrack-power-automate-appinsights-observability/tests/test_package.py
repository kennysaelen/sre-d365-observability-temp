import importlib.util
import re
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "sync_references", ROOT / "scripts" / "sync_references.py"
)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class PackageTests(unittest.TestCase):
    def test_reference_copies_are_current(self):
        self.assertEqual(SYNC.synchronize(ROOT, check=True), [])

    def test_drift_is_detected_and_repaired(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "shared").mkdir()
            skill = root / "skills" / "sample"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("sample", encoding="utf-8")
            for name in SYNC.FILES:
                (root / "shared" / name).write_bytes(b"canonical\n")
            self.assertEqual(len(SYNC.synchronize(root, check=True)), len(SYNC.FILES))
            SYNC.synchronize(root, check=False)
            (skill / "references" / SYNC.FILES[0]).write_bytes(b"stale\n")
            self.assertEqual(
                SYNC.synchronize(root, check=True),
                [str(Path("skills") / "sample" / "references" / SYNC.FILES[0])],
            )
            SYNC.synchronize(root, check=False)
            self.assertEqual(SYNC.synchronize(root, check=True), [])

    def test_each_skill_is_self_contained(self):
        safety_sections = []
        for skill in (ROOT / "skills").iterdir():
            document = (skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"name: {skill.name}\n", document)
            safety_sections.append(document.split("## Safety\n", 1)[1].split("\n## ", 1)[0])
            for file in skill.rglob("*.md"):
                for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                    if "://" in link or link.startswith("#"):
                        continue
                    target = (file.parent / link.split("#", 1)[0]).resolve()
                    self.assertTrue(target.is_relative_to(skill.resolve()), (file, link))
                    self.assertTrue(target.is_file(), (file, link))
        self.assertEqual(len(set(safety_sections)), 1)


if __name__ == "__main__":
    unittest.main()
