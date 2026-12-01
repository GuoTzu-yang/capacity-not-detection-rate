# Supplementary material · S1  Proof regeneration and the checker's own self-test

> Referenced from §11.5. This file carries the *provenance* of the claim, not the claim.

## S1.1 The three measurements, kept apart

| what is measured | who runs it | result |
|---|---|---|
| **Are the proof files alive?** — can each `证明/J<n>.json` be regenerated from its own generator, producing identical judgement fields? | the audited system's `check_proof_regen.py --verify` | **8 of 8 identical** — `judge`, `judge_sha`, `mutations`, every sample's `sensitive_to`, `fake_ratio` |
| **Is that checker itself sound?** | the same tool, `--selftest` | **0 fake tests out of 7** |
| **Are the criteria mutation-sensitive when tested externally?** | this paper, `gate_samples.py` | **9 of 9** |

## S1.2 Which generator produces which proof file

Read live from the system's own tool:

| proof | generator(s) |
|---|---|
| `J1.json` | `mutate_j1.py`, `prompts_gen.py` |
| `J2.json` | `mutate_j2.py` |
| `J3.json` | `mutate_j3.py` |
| `J4.json` | `mkproof_j4.py` |
| `J5.json` | `mutate_j5.py` |
| `J6.json` | `mutate_j6.py` |
| `J7.json` | `mutate_markers.py`, `prompts_gen.py` |
| `J8.json` | `_l99.py`, `mutate_j8.py`, `verify_j8_proof.py` |

## S1.3 What the self-test's seven cases are

A real generator; a script that only names the file without writing it; one that writes the wrong object; one that writes only a directory; one with a directory plus a fingerprint; the real J2 case; and a check that the tool does not identify **itself** as a generator. **Zero of the seven are insensitive to being broken.**

## S1.4 Why this is supplementary and not in the body

**It is provenance, not a finding.** The load-bearing sentence is the first row of S1.1. The rest is what lets a reader check it. **Per the paper's own epistemology — a certifier cannot close its own loop — a checker's self-test should not carry argumentative weight proportional to its length.**

## S1.5 Re-run

```
python 平台/bin/check_proof_regen.py --verify    # 8 of 8 identical
python 平台/bin/check_proof_regen.py --selftest  # 0 fake tests / 7
```
