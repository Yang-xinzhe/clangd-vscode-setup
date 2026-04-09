---
name: clangd-vscode-setup
description: Configure clangd and VS Code for C and C++ projects by generating or locating a correct compile_commands.json, fixing `.clangd` flag incompatibilities, and updating `.vscode/settings.json` to make clangd authoritative. Use when users report missing headers, `Too many errors emitted`, broken diagnostics, go-to-definition stopping at declarations, cross-compilation issues, Linux kernel module indexing issues, or ask for a fast clangd setup for CMake, Meson, Make, Ninja, or kernel-based projects.
---

# Clangd VS Code Setup

## Overview

Make clangd reliable by solving three things in order: a real compilation
database, a minimal `.clangd` for flags clang cannot parse, and VS Code
settings that point the extension at the right database and toolchain.

## Workflow

1. Inspect the repository before changing anything.
- Search for `compile_commands.json`, `.clangd`, `.vscode/settings.json`,
  `CMakeLists.txt`, `meson.build`, `Makefile`, `modules.order`, and `.*.cmd`.
- Determine whether the project is ordinary C or C++, cross-compiled, or a
  Linux kernel or external module.

2. Choose the compilation database source.
- Existing `compile_commands.json`: prefer it.
- CMake: regenerate with `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`.
- Meson: use the build directory's `compile_commands.json`.
- Plain Make or Ninja without a database: capture with `bear -- make ...` or
  `intercept-build`.
- Linux kernel or external module: prefer `scripts/kernel_module_compdb.py` in
  this skill when the kernel tree provides
  `scripts/clang-tools/gen_compile_commands.py`.

3. Update `.clangd` only when the compile commands still contain flags clangd
cannot parse.
- Prefer `CompileFlags.Remove` over hardcoding include directories.
- Set `Compiler:` only when the project relies on a non-default driver name.
- Keep `.clangd` narrow and project-specific.
- Read `references/troubleshooting.md` for common GCC-only flags and symptoms.

4. Update `.vscode/settings.json`.
- Use `scripts/merge_vscode_settings.py` so unrelated settings survive.
- Disable Microsoft C and C++ IntelliSense and squiggles when clangd should be
  authoritative.
- Set `clangd.arguments` with `--background-index`,
  `--compile-commands-dir=...`, and `--query-driver=...` when cross-toolchain
  builtins are missing.

5. Validate the result.
- Restart clangd in VS Code.
- If needed, clear the workspace clangd cache and reindex.
- If `Go to Definition` lands on a declaration only, the defining translation
  unit is still missing from the compilation database. Expand the database
  scope instead of patching headers.
- If `clangd` exists in PATH, run `clangd --check=<file>` on a representative
  source file.

## Build Recipes

Read `references/recipes.md` when selecting commands for CMake, Meson, plain
Make, or kernel modules.

Read `references/troubleshooting.md` when the symptom is known but the root
cause is not.

## Bundled Scripts

### `scripts/merge_vscode_settings.py`

Merge recommended clangd settings into `.vscode/settings.json` without
clobbering unrelated keys.

Example:

```bash
python3 /path/to/merge_vscode_settings.py \
  --workspace /path/to/repo \
  --compile-commands-dir kmd \
  --query-driver '/path/to/toolchain/bin/*gcc'
```

### `scripts/kernel_module_compdb.py`

Generate `compile_commands.json` for Linux kernel external modules. Prefer the
kernel's official generator and fall back to parsing local `.*.cmd` files.

Example:

```bash
python3 /path/to/kernel_module_compdb.py \
  --module-dir /path/to/repo/kmd \
  --kernel-dir /path/to/linux-6.1.44 \
  --output /path/to/repo/kmd/compile_commands.json
```

## Decision Rules

- Prefer the smallest fix that gives clangd the real compiler invocation.
- Do not hand-maintain long include path lists when a build-generated database
  is possible.
- Do not treat declaration-only navigation as a header problem. It is usually
  an indexing or database scope problem.
- For kernel work, prefer a database that includes the kernel tree when the
  user wants to inspect implementations in `drivers/`, `mm/`, `fs/`, or
  `arch/`.
- Preserve user settings and existing repo conventions unless they directly
  conflict with clangd.
