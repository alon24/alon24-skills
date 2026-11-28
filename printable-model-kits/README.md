# printable-model-kits (Claude skill)

How to design, check and print model kits with Orca Slicer: multi-plate 3MF, PETG and TPU parts, PLA support, small test prints, beam interlocking.

- `SKILL.md`: the rules and the workflow (start here)
- `references/preprint-checklist.md`: what to check before every print
- `references/print-log.md`: every print result, cause and fix
- `references/interlocking.md`: joining PLA, PETG and TPU in one part
- `references/orca-3mf.md`: 3MF internals and headless slicing
- `scripts/check_3mf.py`, `scripts/check_gcode.py`: the guards
- `tests/test_guards.py`: tests for the guards (`python3 tests/test_guards.py`)
- `evals/evals.json`: prompts the skill must handle correctly

Install on a machine: `ln -s "$PWD" ~/.claude/skills/printable-model-kits`
