# clangd Setup Recipes

## Existing `compile_commands.json`

Use the existing database first. Check whether it covers the files the user
cares about.

- If clangd still reports missing headers, the database may be stale.
- If navigation stops at declarations, the database may omit the defining
  translation units.

## CMake

Prefer the native CMake export:

```bash
cmake -S . -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
```

Typical wiring:

- Database path: `build/compile_commands.json`
- VS Code `--compile-commands-dir=build`

## Meson

Meson produces `compile_commands.json` in the build directory.

Typical wiring:

```bash
meson setup build
```

- Database path: `build/compile_commands.json`
- VS Code `--compile-commands-dir=build`

## Plain Make or Ninja Without a Database

If no build-system-native database exists, capture the build:

```bash
bear -- make
```

or

```bash
intercept-build make
```

Prefer this over manually writing include paths.

## Linux Kernel External Modules

Prefer the kernel's own generator when the kernel tree contains
`scripts/clang-tools/gen_compile_commands.py`.

Example:

```bash
python3 /path/to/kernel_module_compdb.py \
  --module-dir /path/to/repo/kmd \
  --kernel-dir /path/to/linux-6.1.44 \
  --output /path/to/repo/kmd/compile_commands.json
```

If the user wants jump-to-definition from module code into kernel
implementations, generate a database that includes both the kernel tree and the
module directory. A module-only database is enough for syntax checking, but
not for implementation navigation into kernel sources.

## VS Code Wiring

After the database exists, merge settings with:

```bash
python3 /path/to/merge_vscode_settings.py \
  --workspace /path/to/repo \
  --compile-commands-dir kmd \
  --query-driver '/path/to/toolchain/bin/*gcc'
```

Use `--query-driver` when the real compiler is a cross toolchain or a wrapper
that owns builtin include discovery.
