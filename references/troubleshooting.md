# clangd Troubleshooting

## `Too many errors emitted`

This usually means clangd parsed the file with the wrong command, often the
default fallback command.

Check:

- whether `compile_commands.json` exists
- whether VS Code points clangd at the correct directory
- whether the project was built before generating the database

## Header Errors Start at the First `#include`

This usually means generated headers, target-specific defines, or forced
`-include` headers are missing from the compile command.

Fix the database source. Do not start by hand-writing include paths.

## `Go to Definition` Stops at a Declaration

This is usually an indexing scope problem, not a header problem.

Examples:

- The database includes the current file but not the library source file that
  defines the symbol.
- A kernel module database covers `kmd/*.c` but not `drivers/pci/pci.c`.

Fix by expanding the database to include the defining translation units.

## Cross-Compiler Builtins Are Missing

Symptoms:

- builtin headers are missing
- standard library headers resolve incorrectly
- diagnostics differ from the real build

Fixes:

- add `--query-driver=` for the real compiler driver
- keep `.clangd` focused on `Remove:` rules for incompatible flags
- avoid replacing the real driver with generic include paths unless there is no
  better option

## GCC-Only Flags Break clangd

Prefer `.clangd`:

```yaml
CompileFlags:
  Remove:
    - "-fconserve-stack"
    - "-mindirect-branch=thunk-extern"
```

Remove only the incompatible flags. Do not rewrite the entire command.

## VS Code Still Shows cpptools Diagnostics

Ensure `.vscode/settings.json` disables Microsoft's engine:

- `C_Cpp.intelliSenseEngine = disabled`
- `C_Cpp.errorSquiggles = disabled`

Then restart clangd.
