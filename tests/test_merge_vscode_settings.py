import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "merge_vscode_settings.py"


class MergeVSCodeSettingsTests(unittest.TestCase):
    def test_cli_accepts_jsonc_and_preserves_existing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir)
            settings_path = workspace / ".vscode" / "settings.json"
            settings_path.parent.mkdir(parents=True, exist_ok=True)
            settings_path.write_text(
                """{
  // VS Code settings files commonly contain comments and trailing commas.
  "editor.formatOnSave": true,
  "clangd.arguments": [
    "--log=verbose",
  ],
}
""",
                encoding="utf-8",
            )

            subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--workspace",
                    str(workspace),
                    "--compile-commands-dir",
                    str(workspace / "build" / "compile_commands.json"),
                    "--query-driver",
                    "/opt/toolchains/bin/*gcc",
                ],
                check=True,
            )

            data = json.loads(settings_path.read_text(encoding="utf-8"))
            self.assertTrue(data["editor.formatOnSave"])
            self.assertEqual(data["clangd.onConfigChanged"], "restart")
            self.assertEqual(data["C_Cpp.intelliSenseEngine"], "disabled")
            self.assertEqual(data["C_Cpp.errorSquiggles"], "disabled")
            self.assertEqual(data["C_Cpp.autocomplete"], "Disabled")

            arguments = data["clangd.arguments"]
            self.assertIn("--background-index", arguments)
            self.assertIn("--clang-tidy", arguments)
            self.assertIn("--compile-commands-dir=build", arguments)
            self.assertIn("--query-driver=/opt/toolchains/bin/*gcc", arguments)
            self.assertIn("--log=verbose", arguments)


if __name__ == "__main__":
    unittest.main()
