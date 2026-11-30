# Snapshots of the audited system's artefacts

These files are **outputs** of the audited system, not the system. They exist so that
every number in the manuscript can be checked without cloning a second repository.

| file | what it is | size |
|---|---|---|
| `frozen-table.json` | the audited system's frozen numeric table, with a `kind` field per entry | 470 KB |
| `kappa_v3_final.json` | the v3 inter-rater agreement run (57 entries) | 10 KB |
| `J1.json` … `J8.json` | the eight per-criterion proof files | 63 KB |

Fourteen assertions in `paper-source/claim_audit.py` read these. They are the ones
labelled `[主文]` — "main report" — meaning they compare a number in the manuscript
against the audited system's own record of it.

## What you can and cannot do with them

**Can:** confirm that every number the manuscript attributes to the audited system
matches what that system reported, byte for byte, by running one command.

**Cannot:** regenerate these files. They were produced by code in the audited system,
which is a separate project and is not distributed here. If you want to re-run the
generators, set `AUDITEE_ROOT` to a checkout of that system and every one of the
fourteen assertions will read the live artefacts instead of these snapshots.

The distinction matters and the package states it rather than blurring it: holding a
snapshot is not holding the instrument.
