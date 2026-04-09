#!/usr/bin/env python3
"""Generate compile_commands.json for a Linux kernel external module."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


KERNEL_GLOB_PATTERNS = (
    "buildroot/output/build/linux-[0-9]*",
    "output/build/linux-[0-9]*",
    "linux-[0-9]*",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--module-dir", required=True, type=Path)
    parser.add_argument("--kernel-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--module-only", action="store_true")
    parser.add_argument("--python", default=sys.executable)
    return parser.parse_args()


def detect_kernel_dir(module_dir: Path) -> Path | None:
    search_roots = [module_dir] + list(module_dir.parents)
    for root in search_roots:
        for pattern in KERNEL_GLOB_PATTERNS:
            for candidate in sorted(root.glob(pattern)):
                if not candidate.is_dir():
                    continue
                if (candidate / "scripts/clang-tools/gen_compile_commands.py").exists():
                    return candidate.resolve()
    return None


def kernel_generator(kernel_dir: Path | None) -> Path | None:
    if kernel_dir is None:
        return None
    candidate = kernel_dir / "scripts/clang-tools/gen_compile_commands.py"
    return candidate if candidate.exists() else None


def run_official_generator(
    python_exe: str,
    generator: Path,
    kernel_dir: Path,
    module_dir: Path,
    output: Path,
    include_kernel: bool,
) -> None:
    command = [
        python_exe,
        str(generator),
        "-d",
        str(kernel_dir),
        "-o",
        str(output),
    ]
    if include_kernel:
        command.append(str(kernel_dir))
    command.append(str(module_dir))
    subprocess.run(command, check=True)


def strip_post_compile_steps(command: str) -> str:
    for separator in (" ; ", ";"):
        if separator in command:
            return command.split(separator, 1)[0].strip()
    return command.strip()


def resolve_source_path(source: str, search_roots: list[Path]) -> Path | None:
    candidate = Path(source)
    if candidate.is_absolute():
        resolved = candidate.resolve()
        return resolved if resolved.exists() else None

    seen: set[Path] = set()
    for root in search_roots:
        resolved = (root / candidate).resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        if resolved.exists():
            return resolved
    return None


def parse_cmd_file(
    cmd_file: Path, working_directory: Path, module_dir: Path
) -> dict[str, str] | None:
    command = None
    source = None

    for raw_line in cmd_file.read_text(encoding="utf-8").splitlines():
        if raw_line.startswith("cmd_") and " := " in raw_line:
            _, command = raw_line.split(" := ", 1)
        elif raw_line.startswith("source_") and " := " in raw_line:
            _, source = raw_line.split(" := ", 1)
            source = source.strip()

    if not command or not source or not source.endswith(".c"):
        return None

    source_path = resolve_source_path(
        source,
        [cmd_file.parent, working_directory, module_dir],
    )
    if source_path is None:
        return None

    return {
        "directory": str(working_directory),
        "command": strip_post_compile_steps(command),
        "file": str(source_path),
    }


def fallback_generate(module_dir: Path, output: Path, working_directory: Path) -> None:
    entries: list[dict[str, str]] = []
    seen_files: set[str] = set()

    for cmd_file in sorted(module_dir.rglob(".*.cmd")):
        entry = parse_cmd_file(cmd_file, working_directory, module_dir)
        if entry is None:
            continue
        if entry["file"] in seen_files:
            continue
        seen_files.add(entry["file"])
        entries.append(entry)

    if not entries:
        raise SystemExit(
            "No compile commands found. Build the module first so kbuild emits .*.cmd files."
        )

    output.write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    args = parse_args()

    module_dir = args.module_dir.resolve()
    kernel_dir = args.kernel_dir.resolve() if args.kernel_dir else None
    if kernel_dir is None and not args.module_only:
        kernel_dir = detect_kernel_dir(module_dir)

    output = args.output.resolve() if args.output else module_dir / "compile_commands.json"
    output.parent.mkdir(parents=True, exist_ok=True)

    generator = None if args.module_only else kernel_generator(kernel_dir)
    if generator is not None and kernel_dir is not None:
        run_official_generator(
            args.python,
            generator,
            kernel_dir,
            module_dir,
            output,
            include_kernel=not args.module_only,
        )
        print(output)
        return 0

    working_directory = kernel_dir if kernel_dir is not None else module_dir
    fallback_generate(module_dir, output, working_directory)
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
