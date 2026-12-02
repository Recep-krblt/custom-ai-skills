import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import run_py


class TestValidateSkills(unittest.TestCase):
    def test_valid_skill_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "sample-skill"
            (skill / "references").mkdir(parents=True)
            (skill / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
            (skill / "SKILL.md").write_text(
                "---\n"
                "name: sample-skill\n"
                "description: Use when testing valid Antigravity skill schemas and links.\n"
                "---\n\n"
                "See [guide](references/guide.md).\n",
                encoding="utf-8",
            )
            proc = run_py("validate_skills", str(root))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_rejects_broken_link_and_duplicate_plugin_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            skills_root = base / "skills"
            sdir = skills_root / "dup-skill"
            sdir.mkdir(parents=True)
            (sdir / "SKILL.md").write_text(
                "---\n"
                "name: dup-skill\n"
                "description: Valid description with broken link.\n"
                "---\n\n"
                "Broken [ref](references/missing.md).\n",
                encoding="utf-8",
            )
            broken_proc = run_py("validate_skills", str(skills_root))
            self.assertEqual(broken_proc.returncode, 1)

            # Fix link, then introduce a colliding plugin skill name
            (sdir / "SKILL.md").write_text(
                "---\n"
                "name: dup-skill\n"
                "description: Clean skill.\n"
                "---\n\nBody.\n",
                encoding="utf-8",
            )
            plug = base / "plugins" / "demo-plugin"
            (plug / "skills" / "dup-skill").mkdir(parents=True)
            (plug / "plugin.json").write_text(
                json.dumps({"name": "demo-plugin", "description": "Demo"}),
                encoding="utf-8",
            )
            (plug / "skills" / "dup-skill" / "SKILL.md").write_text(
                "---\n"
                "name: dup-skill\n"
                "description: Colliding plugin skill.\n"
                "---\n\nBody.\n",
                encoding="utf-8",
            )
            dup_proc = run_py("validate_skills", str(skills_root), "--plugin", str(plug))
            self.assertEqual(dup_proc.returncode, 1)


if __name__ == "__main__":
    unittest.main()
