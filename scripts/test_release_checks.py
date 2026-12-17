import json
import os
import pathlib
import subprocess
import tempfile
import unittest


class ReleaseCheckTests(unittest.TestCase):
    def run_checks(self, checks):
        script = pathlib.Path(__file__).with_name("wait-for-release-checks.sh")
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory)
            (path / "checks.json").write_text(json.dumps([{"check_runs": checks}]))
            (path / "gh").write_text('#!/bin/sh\ncat "$CHECKS_FILE"\n')
            (path / "sleep").write_text("#!/bin/sh\nexit 42\n")
            (path / "gh").chmod(0o755)
            (path / "sleep").chmod(0o755)
            env = dict(os.environ, PATH=f"{path}:{os.environ['PATH']}",
                       GH_REPO="example/repo", CHECKS_FILE=str(path / "checks.json"))
            return subprocess.run(["bash", str(script), "abcdef"], env=env,
                                  text=True, capture_output=True)

    @staticmethod
    def check(name, conclusion="success", status="completed", started="2026-01-01T00:00:00Z"):
        return {"name": name, "status": status, "conclusion": conclusion,
                "started_at": started, "app": {"id": 15368}}

    def test_requires_all_three_checks(self):
        checks = [self.check(name) for name in ("Integration", "Security", "Bazel gate")]
        self.assertEqual(self.run_checks(checks).returncode, 0)
        self.assertNotEqual(self.run_checks(checks[:-1]).returncode, 0)
        checks[1] = self.check("Security", conclusion="failure")
        self.assertNotEqual(self.run_checks(checks).returncode, 0)

    def test_rejects_check_from_another_app(self):
        checks = [self.check(name) for name in ("Integration", "Security", "Bazel gate")]
        checks[1]["app"]["id"] = 123
        self.assertNotEqual(self.run_checks(checks).returncode, 0)

    def test_uses_latest_attempt_and_rejects_pending(self):
        checks = [self.check(name) for name in ("Integration", "Security", "Bazel gate")]
        checks.append(self.check("Security", conclusion=None, status="in_progress",
                                 started="2026-01-02T00:00:00Z"))
        self.assertNotEqual(self.run_checks(checks).returncode, 0)
        checks[-1]["status"] = "completed"
        checks[-1]["conclusion"] = "success"
        self.assertEqual(self.run_checks(checks).returncode, 0)


if __name__ == "__main__":
    unittest.main()
