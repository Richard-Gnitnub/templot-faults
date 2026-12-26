# Templot fault investigations

## Exit-road chairs on a twisted E timber

[Reduced crossover sleepers and per-rail support](REDUCED.md) covers the follow-up to the pivot correction.

[564G correction and regression checks](FIX.md) · The original observation below remains the reference for both builds.

**Reproduced in 564G.** After one clockwise click on E16, the main-side chair moved almost four times as far as the timber crossing. The turnout-side chair moved left while its crossing moved right. Splitting the exit first removed the large error.

The table gives model millimetres along the straight rails. Positive means right on the trackpad. The intersection comes from the twisted timber centre line. The chair positions come from a separate trace that reproduced the unchanged build’s display.

| Exit | Side | Intersection shift | Chair shift | Error |
|---|---|---:|---:|---:|
| Attached E16 | Main | −0.222 | −0.855 | −0.633 |
| Attached E16 | Turnout | +0.222 | −0.396 | −0.618 |
| Split A16 | Main | −0.222 | −0.237 | −0.015 |
| Split A16 | Turnout | +0.222 | +0.222 | 0.000 |

### Repeat the observation

1. Start a fresh 564G session in a disposable Templot MCP desktop. Use the startup T-55 turnout, 25.4 mm gauge, 5.5 mm/ft, left hand, REA semi-curved B switch and 1 in 6 V-crossing. Select **geometry > straight**. Leave the original length and timbering in place.
2. Enable **real > 3D chairing > or menu > experimental chairing**. Leave the chair settings unchanged. Zoom into the attached exit and open **real > shove timbers**.
3. Select **E16**, a 46.75 × 4.58 mm sleeper with two ordinary S1 chairs. Check centre 920.73 mm, zero twist, crab and throw. Record both crossings and both chairs. Click **c-w** once. The display reads −1°. Compare the sides of each chair with the timber centre line at its own gauge face.
4. Start fresh for **a-c-w** (+1°). Start fresh again for **tools > make split > make separate exit track** before any twist. In this case **A16** at local centre 179.27 mm sits at the original E16 position. Check the physical location before repeating the clockwise click. Preserve zoom and compare the same physical sides.

### Where the displacement starts

In the original 564G `math_unit.pas`, the timber outline uses a 12.700 mm pivot. At line 31688 the chair calculation assigns `yeq := aq3offset(xtimbcl,dummy_k)/2`. Attached E16 then uses 48.092583 mm. Split A16 keeps 12.700 mm. The curving corrections were zero in both runs.

For a straight sleeper the longitudinal shift at gauge face `y` is `(p − y) tan θ`, where `p` is the pivot and θ is the signed twist. The two gauge faces are at 0 and 25.4 mm. With θ = −1°, the pivot change alone predicts −0.617780 mm on both rails. The measured difference between attached and split was −0.617780 mm on each rail.

Rail 1 also gets a skew adjustment at line 32408. In this test it adds −0.015278 mm in both runs. Rail 3 resets that term at line 32876. The small residual matters when checking any later correction.

### Evidence and limits

| Check | Status | Observation |
|---|---|---|
| E0, S0, Ezero | PASS | Initial positions match. One clockwise click after the anti-clockwise test restored zero. |
| E1 | FAIL | Attached clockwise errors were −9.5 px main and −8.5 px turnout. |
| E2 | FAIL | Fresh anti-clockwise errors were +9.5 px and +8.5 px. |
| S1 | PASS on screen | Split first. Both errors were within 0.5 px. The model trace shows the rail 1 residual above. |
| P1 | PASS on screen | Straight plain track A14, one clockwise click. Both errors within 0.5 px. |
| T1 | PASS on screen | Turnout timber T7, 2.27° to 1.27°. All four chairs within 1 px at this zoom. |
| Original reporter’s exact setup | BLOCKED | Original build and layout unknown. |
| Other releases, opposite hand, curves, further E positions, reduced sleepers, BOX reopen, exports, physical validation | NOT RUN | No repair or manufacturing qualification. |

[Trackpad readings](trackpad.csv) use the midpoint of the paired chair sides at the gauge face. The timber reference is the visible centre line, or the midpoint of the two edges on T7. Rows adjacent to an obscured crossing avoid the rail stroke. The 1.5 px comparison allowance covers raster rounding and sampling. It is specific to these captures. The straight gauge spans 368 px. T7 has a different zoom and uses its own visible intersections.

[Diagnostic readings](trace.csv) record the outline pivot, the pivot immediately before and after the assignment, the transformed seat and two opposite chair marks. The recorded marks independently locate the seat. The comparison uses 10⁻⁸ mm for decimal trace rounding. Both E and split captures at zero and −1° matched the corresponding unmodified-build PNGs byte for byte. The counts and hashes concern this lab run only.

### Build and checks

The [latest Lazarus IDE experiment](https://github.com/Richard-Gnitnub/templot-idle/actions/runs/51062384665) used 564G. This investigation rebuilt the [11 August 2026 source](https://85a.uk/templot/club/index.php?threads/564g-code-files.1602/) in Default mode with Free Pascal 3.2.2, Lazarus 4.2 libraries and the Win32 widget set targeting Win64. The build driver was lazbuild 3.0. The welcome panel showed 5.64.g. Both local runs used the same isolated Wine runner, soda-experimental_8.0. Only the second build added trace statements.

| SHA-256 input or executable | Digest |
|---|---|
| 564G archive, 162 original files verified | `751a1a07c408375765e84aa99dcbd7967df76559feb07ebad000fc6ca0c1d585` |
| Original math_unit.pas | `a54088723328532265913e1b07c02cdd5b1121e2d0cb2db1843a6432ef73deae` |
| Unchanged source, stripped executable | `0305116379280dbb7fabf056f1c85ac9931959e0e87da0d7bad57eb85c1da30c` |
| Diagnostic executable | `e6832a03da197aa0152ff348f7a4b5a6928b8372acd26220e491b6bb155bb32a` |

Run the numerical checks with Python 3.12 and its standard library. In PyCharm choose the project interpreter in `.venv`. On Linux use the following commands from the repository root.

```sh
python3.12 -m venv .venv
sha256sum -c measurements.sha256
.venv/bin/python -B -m unittest -v test_chairs
.venv/bin/python -B chairs.py
```

GitHub Actions reports whether the measurements ran on each pull request. GUI acquisition runs separately through Templot MCP. Keep application binaries, source trees, screenshots and personal layouts outside the repository.

### Merging a 564G investigation

Open a draft against `main`. Review the combined diff and record the exact head commit. The owner authorises each merge. The required checks are **E-timber measurements** and **564G Windows placement**. Use GitHub auto-merge only for an authorised revision. The branch must be current with `main`.

- **Documentation only.** Both required checks report chair tests as **NOT RUN** when the [complete change](.github/ci/chair_scope.py) contains only ordinary, non-executable `README.md`, `FIX.md`, `REDUCED.md`, Markdown under `docs/` or `enhancements/`, or the Sketchboard [file register](enhancements/sketchboard/file-register.csv). No Windows runner or private package is needed. These files must remain independent of chair tests. Remove an exemption before using a document as a test input.
- **All other changes.** Code, tests, evidence, workflow edits, mixed changes and uncertain comparisons require full checks. Each PR compares its base with the entire head, including both paths of a rename. The [measurement workflow](.github/workflows/e-timber.yml) covers drafts and checks the push to `main` against the previous tip. A manual dispatch always requests full tests.
- The [Windows workflow](.github/workflows/windows-564g.yml) checks the routing rules on every PR to `main`. For full checks, placement requires all four desktop groups and three export groups from a ready same-repository PR or a manual branch run. A skipped, missing or failed group blocks placement. Run the routing regressions locally with `python3 -IB .github/ci/test_chair_scope.py -v`.
- Stage inputs only for a trusted revision before marking ready. A fresh run needs the private test package listed in [the input verifier](windows/inputs.py). The maintainer stages it as an unpublished draft, verifies the download, and sets a short-lived signed URL as the environment secret `E_TIMBER_WIN64_INPUT`. Use environment `564g-<full commit SHA>` restricted to `refs/pull/<number>/merge` for the PR or to the exact branch for manual dispatch. Never pass the URL as a workflow input. Remove temporary staging after the run, including on failure. For a changed head, stage the reviewed revision and rerun the full workflow.
- Verify 34 desktop results, eight export sessions and 24 file digests. The placement check covers chair geometry. Raw STL mesh defects remain a separate failure. No release or manufacturing approval follows from these checks.

To verify a documentation-only PR, open both required checks in GitHub Actions. In **E-timber measurements**, look for a successful **Record documentation-only change** step and a skipped **Verify measurements and controls** step. In **Native Windows 564G**, the `native` job should be skipped and **564G Windows placement** should pass. Both summaries should say **NOT RUN** for the chair tests.

## Engineering enhancements

- [RVF-01 · Convert DOC and PDF contributions to editable Companion pages](enhancements/companion-doc-pdf-to-rvf.md) — Proposed utility for contributors and editors using AM-Notebook.
- [SB-01 · Open-source Sketchboard for Templot5](enhancements/sketchboard/README.md) — [12 user requirements](enhancements/sketchboard/requirements.md), [integration and provenance review](enhancements/sketchboard/provenance.md) and [247-file register](enhancements/sketchboard/file-register.csv).
