import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "kernel_module_compdb.py"
SPEC = importlib.util.spec_from_file_location("kernel_module_compdb", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
kernel_module_compdb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kernel_module_compdb)


class KernelModuleCompdbTests(unittest.TestCase):
    def test_fallback_generate_recurses_and_resolves_relative_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            module_dir = Path(tmpdir) / "module"
            source_dir = module_dir / "src"
            cmd_dir = module_dir / "build" / "src"
            source_dir.mkdir(parents=True, exist_ok=True)
            cmd_dir.mkdir(parents=True, exist_ok=True)

            source_file = source_dir / "demo.c"
            source_file.write_text("int demo(void) { return 0; }\n", encoding="utf-8")

            cmd_file = cmd_dir / ".demo.o.cmd"
            cmd_file.write_text(
                """cmd_demo.o := clang -Iinclude -c src/demo.c ; ./post-step
source_demo.o := src/demo.c
""",
                encoding="utf-8",
            )

            output = module_dir / "compile_commands.json"
            kernel_module_compdb.fallback_generate(module_dir, output, module_dir)

            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["directory"], str(module_dir))
            self.assertEqual(data[0]["file"], str(source_file.resolve()))
            self.assertEqual(data[0]["command"], "clang -Iinclude -c src/demo.c")


if __name__ == "__main__":
    unittest.main()
