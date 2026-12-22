# Preserve the E sleeper pivot in 564G

A one-line guard in `math_unit.pas` leaves the exit sleeper's original pivot in place. In the T-55 test the timber turns about 12.700 mm. The old chair calculation overwrote that with 48.092583 mm on E16 and 54.852999 mm on E22. The replacement applies the existing stock-rail calculation only when `timb_str <> 'E'`. The skew correction on rail 1 and the behaviour of other timber types remain in place.

## What moved

The straight, left-hand E16 result below uses one clockwise click from zero. Positive distances go right along the track. Every entry is in model millimetres.

| Gauge face | Rail crossing shift | Original seat shift | Candidate shift | Existing split-first control |
|---|---:|---:|---:|---:|
| Main | −0.221679 | −0.854737 | −0.236957 | −0.236957 |
| Turnout | +0.221679 | −0.396101 | +0.221679 | +0.221679 |

Both seats move 0.617780 mm to the right relative to the faulty result. The main seat retains the same −0.015278 mm skew allowance seen on the split exit. The [original observations](README.md) and [split measurements](trace.csv) predate the change.

## Reproduce the candidate

Use a separate copy of [564G dated 11 August 2026](https://85a.uk/templot/club/index.php?threads/564g-code-files.1602/). Provide the pristine unit and an unused output filename in an existing scratch directory. The script checks the SHA-256 of both the input and the result, preserves CRLF and refuses to overwrite files.

```sh
python3.12 apply_564g.py original/math_unit.pas scratch/math_unit.pas
```

In the disposable build tree substitute that unit for the original. The insertion precedes the assignment at original line 31688. Build with the [same IDE toolchain](README.md#build-and-checks). The tested stripped Win64 candidate has SHA-256 `2bf53aded0eedb519237ad1196db77e3ba07fd03541b8cb6be7a551f0dde64b7`. The separate diagnostic build has SHA-256 `3e87f8e0f9fd20e33a51eee6dd1df593eb444514bd13cb36637d30a3eef91259`. Private build inputs and raw captures stay outside Git.

## Regression protocol

Use fresh Templot MCP desktops. For each case start at zero, click clockwise, return to zero, click anticlockwise and return again. Check the actual displayed angles and both chair marks at each redraw. The [50 observations](positions.csv) retain two seats per observation. Each measured seat agreed with the midpoint of opposite chair marks before reduction.

| Case | T-55 geometry | Hand | Sleeper | Result on both ±1° tests |
|---|---|---|---|---|
| SL | Straight | Left | E16 | Original FAIL, candidate PASS |
| SR | Straight | Right | E16 | Original FAIL, candidate PASS |
| CL | Startup curve | Left | E16 | Original FAIL, candidate PASS |
| CR | Inverted startup curve | Right | E16 | Original FAIL, candidate PASS |
| Far | Straight | Left | E22 | Original FAIL, candidate PASS |

The expected station and gauge determine each zero position independently of the candidate. Compare the transformed seats in the tangent and normal directions there. For circular track the gauge faces have radii 3,630 ± 12.7 mm. Intersect the twisted timber centre line with each actual circle, selecting the near intersection. The established 564G construction uses local tangents. At 1° its deviation from the circle after accounting for rail 1 skew is below 0.00000013 mm along track and 0.000008 mm across it. These bounds are specific to this radius and twist. Trace comparisons against the tangent construction use 0.00000001 mm.

**PASS** for zero, reverse direction from a separate fresh start, reset, the split A16 workaround, plain A14 and all four crossings on T7. The standard builds produced the same control canvas pixels as the retained originals. The canvas excludes the toolbar. The direct E16 captures use the original 1.5 px allowance. See [measured outputs](outputs.json).

## Save, reopen and export

**PASS** for straight left-hand and curved right-hand E16 after one clockwise click. The uninstrumented builds saved a single control template to native BOX. Each matching diagnostic opened its file on a fresh desktop and traced the regenerated seats before and after reselection. The candidate also recalculated the original straight BOX correctly. Its trace was identical to opening the candidate's own BOX. The BOX writer rounds twist to nine significant digits. Reopened seat coordinates agree within 10⁻⁸ mm.

The same standard builds exported the stored template as press-fit 2D DXF and chairs-on-timbers 3D DXF plus raw ASCII STL. Read the socket rectangle centres, S1SEAT insertion points and STL gauge-face edge midpoints. The 2D socket centre is offset across the rail by about 0.917 mm. Compare the along-rail position separately.

| Straight left E16 gauge face | Original 2D socket x | Candidate 2D socket x | Candidate 3D DXF seat x | Candidate STL seat x |
|---|---:|---:|---:|---:|
| Main | 919.875 | 920.495 | 920.4938 | 920.4940 |
| Turnout | 920.335 | 920.955 | 920.9525 | 920.9525 |

All four straight E16 web roots also move with the pivot. Two had a gap of about 0.39 mm in the original 2D drawing. The candidate shows 0.23–0.24 mm overlap on all four. The only changed straight 2D entities were the two chair bases, eight socket edges and sixteen web edges. In each exported pair, two out of 227 3D seats changed. The remaining seat geometry and 664 checked timber wall triangles were unchanged. The curved right-hand correction is approximately (−0.598, −0.155) mm in drawing coordinates.

**Mesh quality remains unresolved.** Both versions emitted zero normals and zero-area facets. Wood texture, keys and bolt rotations can vary. The measurements cover placement only. They cannot establish whole-file equivalence or printability.

## Run the checks

Use Python 3.12 and Free Pascal 3.2.2. The workflow retains the original tests, verifies the data hashes, checks measurements against independent geometry and compiles the actual guard inside a synthetic Pascal fixture. That fixture must also detect a missing guard and a guard targeting the wrong timber. Templot builds, GUI input and raw file inspection run locally. GitHub Actions rechecks the reduced observations.

```sh
sha256sum -c measurements.sha256
sha256sum -c candidate.sha256
.venv/bin/python -B -m unittest -v test_chairs test_fix test_guard
.venv/bin/python -B chairs.py
```

**BLOCKED** for the reporter's exact input and release. The example is a controlled 564G reproduction. **NOT RUN** for a reduced-length crossover exit, other releases, native Windows or physical validation. The 564G exit generator explicitly requests full length in this path. No release or manufacturing approval.
