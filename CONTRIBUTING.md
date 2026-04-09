# Contributing

This repository is small on purpose. Contributions are welcome, but the bar is
that each change should make `clangd` setup more predictable without adding
heavy dependencies or project-specific assumptions.

## Good contributions

- new failure modes with a reproducible example
- fixes for build-system detection or `compile_commands.json` generation
- safer `.vscode/settings.json` handling
- tighter troubleshooting guidance based on real projects
- regression tests for bugs that were previously hard to reproduce

## What to include in an issue or PR

- the build system: CMake, Meson, plain Make, kernel module, or something custom
- the compiler or toolchain involved
- the exact symptom in VS Code or `clangd --check`
- the smallest directory layout or fixture that reproduces the problem
- whether the existing `compile_commands.json` was stale, incomplete, or missing

## Review guidelines for this repo

- Prefer the smallest fix that keeps the real compiler invocation intact.
- Do not solve database problems by hardcoding long include lists.
- Keep scripts dependency-free unless a new dependency is clearly justified.
- Add tests under `tests/` for every behavior change in `scripts/`.

## Local verification

```bash
python3 -m unittest discover -s tests -v
```
