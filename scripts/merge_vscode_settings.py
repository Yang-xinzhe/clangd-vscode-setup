#!/usr/bin/env python3
"""Merge recommended clangd settings into .vscode/settings.json."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


DEFAULT_CLANGD_ARGS = [
    "--background-index",
    "--clang-tidy",
    "--completion-style=detailed",
    "--header-insertion=never",
    "--pch-storage=memory",
]

MANAGED_ARG_PREFIXES = (
    "--compile-commands-dir=",
    "--query-driver=",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--compile-commands-dir", type=Path)
    parser.add_argument("--query-driver", action="append", default=[])
    parser.add_argument("--clangd-path")
    parser.add_argument("--extra-arg", action="append", default=[])
    parser.add_argument("--keep-cpptools", action="store_true")
    return parser.parse_args()


def strip_json_comments(text: str) -> str:
    result: list[str] = []
    in_string = False
    in_line_comment = False
    in_block_comment = False
    escape = False
    index = 0

    while index < len(text):
        char = text[index]
        next_char = text[index + 1] if index + 1 < len(text) else ""

        if in_line_comment:
            if char in "\r\n":
                in_line_comment = False
                result.append(char)
            index += 1
            continue

        if in_block_comment:
            if char == "*" and next_char == "/":
                in_block_comment = False
                index += 2
                continue
            if char in "\r\n":
                result.append(char)
            index += 1
            continue

        if in_string:
            result.append(char)
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            result.append(char)
            index += 1
            continue

        if char == "/" and next_char == "/":
            in_line_comment = True
            index += 2
            continue

        if char == "/" and next_char == "*":
            in_block_comment = True
            index += 2
            continue

        result.append(char)
        index += 1

    return "".join(result)


def strip_trailing_commas(text: str) -> str:
    result: list[str] = []
    in_string = False
    escape = False
    index = 0

    while index < len(text):
        char = text[index]

        if in_string:
            result.append(char)
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            index += 1
            continue

        if char == '"':
            in_string = True
            result.append(char)
            index += 1
            continue

        if char == ",":
            look_ahead = index + 1
            while look_ahead < len(text) and text[look_ahead].isspace():
                look_ahead += 1
            if look_ahead < len(text) and text[look_ahead] in "}]":
                index += 1
                continue

        result.append(char)
        index += 1

    return "".join(result)


def parse_jsonc(text: str) -> dict:
    cleaned = strip_trailing_commas(strip_json_comments(text)).strip()
    if not cleaned:
        return {}

    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("settings.json must contain a JSON object")
    return data


def load_settings(path: Path) -> dict:
    if not path.exists():
        return {}

    try:
        return parse_jsonc(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Unable to parse {path} as JSON or JSONC") from exc


def make_portable(workspace: Path, value: Path | str) -> str:
    path = Path(value)
    if not path.is_absolute():
        return str(path)

    try:
        relative = os.path.relpath(path, workspace)
    except ValueError:
        return str(path)

    return relative if not relative.startswith("..") else str(path)


def normalize_compile_commands_dir(workspace: Path, value: Path | None) -> str | None:
    if value is None:
        return None

    candidate = value
    if candidate.name == "compile_commands.json":
        candidate = candidate.parent

    return make_portable(workspace, candidate)


def build_clangd_args(
    existing: object,
    compile_commands_dir: str | None,
    query_drivers: list[str],
    extra_args: list[str],
) -> list[str]:
    preserved: list[str] = []
    if isinstance(existing, list):
        for item in existing:
            if not isinstance(item, str):
                continue
            if item in DEFAULT_CLANGD_ARGS:
                continue
            if any(item.startswith(prefix) for prefix in MANAGED_ARG_PREFIXES):
                continue
            preserved.append(item)

    desired = list(DEFAULT_CLANGD_ARGS)
    if compile_commands_dir:
        desired.append(f"--compile-commands-dir={compile_commands_dir}")
    if query_drivers:
        desired.append(f"--query-driver={','.join(query_drivers)}")
    desired.extend(extra_args)

    merged: list[str] = []
    for item in desired + preserved:
        if item not in merged:
            merged.append(item)
    return merged


def main() -> int:
    args = parse_args()

    workspace = args.workspace.resolve()
    settings_path = workspace / ".vscode" / "settings.json"
    settings_path.parent.mkdir(parents=True, exist_ok=True)

    settings = load_settings(settings_path)

    compile_commands_dir = normalize_compile_commands_dir(
        workspace, args.compile_commands_dir
    )
    query_drivers = [make_portable(workspace, item) for item in args.query_driver]

    settings["clangd.arguments"] = build_clangd_args(
        settings.get("clangd.arguments"),
        compile_commands_dir,
        query_drivers,
        args.extra_arg,
    )
    settings["clangd.onConfigChanged"] = "restart"

    if args.clangd_path:
        settings["clangd.path"] = make_portable(workspace, args.clangd_path)

    if not args.keep_cpptools:
        settings["C_Cpp.intelliSenseEngine"] = "disabled"
        settings["C_Cpp.errorSquiggles"] = "disabled"
        settings["C_Cpp.autocomplete"] = "Disabled"

    settings_path.write_text(
        json.dumps(settings, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(settings_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
