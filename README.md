# clangd-vscode-setup

`clangd-vscode-setup` is a Codex skill plus two small Python helpers for making
`clangd` work reliably in VS Code on real-world C and C++ projects.

It focuses on the problems that usually waste the most time:

- getting a real `compile_commands.json`
- removing only the flags `clangd` cannot parse
- wiring `.vscode/settings.json` so `clangd` is authoritative
- handling kernel module and cross-toolchain edge cases without hardcoded paths

## What is in this repository

- `SKILL.md`: the agent-facing workflow and decision rules
- `agents/openai.yaml`: UI metadata for Codex skill discovery
- `scripts/merge_vscode_settings.py`: merges recommended `clangd` settings into a workspace
- `scripts/kernel_module_compdb.py`: builds `compile_commands.json` for Linux kernel external modules
- `references/`: short troubleshooting and build-system recipes
- `tests/`: stdlib-only regression tests for the helper scripts

## When to use it

Use this skill when one of these symptoms shows up:

- missing headers in VS Code even though the project builds
- `Too many errors emitted`
- `Go to Definition` stops at a declaration
- cross-compiler builtins are missing
- kernel module code indexes, but kernel implementations do not

## Use as a Codex skill

Clone the repository, then place it in your local Codex skills directory. A
symlink is usually the easiest option:

```bash
git clone <repo-url>
SKILLS_DIR="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$SKILLS_DIR"
ln -s "$PWD/clangd-vscode-setup" "$SKILLS_DIR/clangd-vscode-setup"
```

After that, ask Codex to use `$clangd-vscode-setup` on a C or C++ workspace.

## Use the helper scripts directly

Merge `clangd`-first VS Code settings:

```bash
python3 scripts/merge_vscode_settings.py \
  --workspace /path/to/repo \
  --compile-commands-dir build \
  --query-driver '/path/to/toolchain/bin/*gcc'
```

Generate `compile_commands.json` for a kernel external module:

```bash
python3 scripts/kernel_module_compdb.py \
  --module-dir /path/to/repo/kmd \
  --kernel-dir /path/to/linux \
  --output /path/to/repo/kmd/compile_commands.json
```

## Development

This repository intentionally keeps the helper scripts dependency-free. Python
3.10+ is enough.

Run tests locally with:

```bash
python3 -m unittest discover -s tests -v
```

## Contributing

Contributions should stay narrow and reproducible.

- Prefer fixing the compilation database source over adding manual include paths.
- Avoid hardcoded machine-specific paths.
- Keep the scripts in the Python standard library unless there is a strong reason not to.
- Add or update tests for every behavior change.
- Include the failing project shape in issues and PRs: build system, compiler, symptom, and the smallest repro you can provide.

## License

MIT. See [LICENSE](LICENSE).
