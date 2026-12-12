import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "skills/resume-workbench/scripts/resume.py"


class RequirementsTests(unittest.TestCase):
    def test_requirements_without_a_master_or_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "job.txt"
            path.write_text("Requirements:\n1. Bachelor's degree\n2. Python and SQL", encoding="utf-8-sig")
            result = subprocess.run([sys.executable, str(CLI), "requirements", str(path)],
                                    cwd=directory, capture_output=True, check=True)
            requirements = json.loads(result.stdout)["requirements"]
            self.assertEqual([r["kind"] for r in requirements], ["qualification", "skill_or_responsibility"])
            self.assertIn("python", requirements[1]["keywords"])
            self.assertEqual(list(Path(directory).iterdir()), [path])
