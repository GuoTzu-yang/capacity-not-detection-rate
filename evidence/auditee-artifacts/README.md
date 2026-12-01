# Snapshots of the audited system's artefacts

These files are **outputs** of the audited system, not the system. They exist so that
every number in the manuscript can be checked without cloning a second repository.

| file | what it is | size |
|---|---|---|
| `frozen-table.json` | the audited system's frozen numeric table, with a `kind` field per entry | 470 KB |
| `kappa_v3_final.json` | the v3 inter-rater agreement run (57 entries) | 10 KB |
| `J1.json` … `J8.json` | the eight per-criterion proof files | 63 KB |
| `auditee-verify.py` | the criterion's own implementation — the code that decides whether a printed number is explained by an output number | 16 KB |

## What `auditee-verify.py` is for

This file is the audited system's number-provenance check. It is the thing this paper's
object of study actually does, and it is here so that the object can be examined rather
than taken on trust.

It is self-contained: standard library only, no absolute paths, no credentials.

```
python auditee-verify.py <paper.tex> --out-dir <directory of evidence JSON>
```

**What you can do with it.** Point it at any LaTeX manuscript and a directory of
evidence files, and it reports what fraction of the numbers printed in the manuscript
can be located in those files. Run it against this paper and this directory and it
reports 234 of 239. The five it cannot place are listed with their context; one of them
(`948`) the manuscript already identifies as unlocatable, and three are the checker's
own parsing artefacts — `0.2.492` yielding `492`, a `\u672a` escape read as `672`, and
a range read as `4571`. A checker that both misses real defects and invents false ones
is exactly the failure mode §10 of the manuscript describes.

**What it does not do.** It does not decide whether a number is *true*, only whether an
output file contains a number the printed value could be a rounding of. A manuscript
whose numbers were all copied from a wrong output would come out at 100%.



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
