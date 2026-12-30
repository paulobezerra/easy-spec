import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent / "evals"


class ChecksScriptTest(unittest.TestCase):
    def test_half_line_of_a_cut_run_is_ignored(self):
        call = {"type": "tool_use", "name": "Bash", "input": {"command": "python3 -m unittest"}}
        transcript = json.dumps({"message": {"content": [call]}}) + '\n{"type": "assist'
        for scenario in ("code-test-runs", "code-test-subagents"):
            with self.subTest(scenario), tempfile.TemporaryDirectory() as folder:
                project = Path(folder) / "project"
                tool = project / ".claude/skills/es-init/scripts/es.py"
                tool.parent.mkdir(parents=True)
                tool.write_text("print('record checked')\n")
                (project.parent / "transcript.jsonl").write_text(transcript)
                done = subprocess.run([sys.executable, "-B", str(EVALS / scenario / "checks.py"), str(project)],
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn("python3 -m unittest", done.stdout)
                self.assertIn("record checked", done.stdout)


if __name__ == "__main__":
    unittest.main()
