import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REAL_ROOT = Path(__file__).resolve().parent.parent.parent
BASH_BODY = "[[ -n x ]] && echo ok\n"


class BashScriptDeclaration(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(REAL_ROOT / "scripts", self.tmp / "scripts",
                        ignore=shutil.ignore_patterns("tests", "__pycache__"))
        shutil.copy(REAL_ROOT / "harness.env", self.tmp / "harness.env")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def declare(self, value):
        env = self.tmp / "harness.env"
        lines = [ln for ln in env.read_text(encoding="utf-8").splitlines() if not ln.startswith("BASH_SCRIPTS=")]
        env.write_text("\n".join(lines) + f"\nBASH_SCRIPTS=\"{value}\"\n", encoding="utf-8")

    def script(self, shebang):
        (self.tmp / "scripts" / "custom.sh").write_text(shebang + "\n" + BASH_BODY, encoding="utf-8")

    def validate(self):
        r = subprocess.run([sys.executable, "scripts/validate-harness.py"], cwd=self.tmp,
                           capture_output=True, text=True)
        return r.stdout + r.stderr

    def test_undeclared_bash_script_is_rejected(self):
        self.script("#!/usr/bin/env bash")
        out = self.validate()
        self.assertIn("scripts/custom.sh: expected '#!/usr/bin/env sh' shebang", out)

    def test_declared_bash_script_is_accepted(self):
        self.script("#!/usr/bin/env bash")
        self.declare("scripts/custom.sh")
        self.assertNotIn("scripts/custom.sh", self.validate())

    def test_declared_script_with_sh_shebang_is_rejected(self):
        self.script("#!/usr/bin/env sh")
        self.declare("scripts/custom.sh")
        self.assertIn("scripts/custom.sh: expected '#!/usr/bin/env bash' shebang", self.validate())

    def test_declared_script_with_bash_syntax_error_is_rejected(self):
        (self.tmp / "scripts" / "custom.sh").write_text("#!/usr/bin/env bash\nif then fi (\n", encoding="utf-8")
        self.declare("scripts/custom.sh")
        self.assertIn("scripts/custom.sh: shell syntax error (bash)", self.validate())

    def test_declaring_a_missing_file_is_reported(self):
        self.declare("scripts/nope.sh")
        self.assertIn("BASH_SCRIPTS lists a file that does not exist: scripts/nope.sh", self.validate())


if __name__ == "__main__":
    unittest.main()