# Reduced 564G exit sleepers

The size-2 exit sleeper spans one eighth of the standard length. On T-55 E16 that leaves 5.84375 mm. At −1° its local ends are −10.675 and −4.83125 mm. The two gauge faces intersect the extended axis at −0.001935 and 25.401935 mm. Neither intersection lies on the sleeper, yet the [pivot correction](FIX.md) alone still produced two S1 chairs.

**Scope.** The stock 564G crossover generator always requests full length. The diagnostic build selects the dormant path for E16 only. Ordinary Shorten keeps the full-length flag. One step gives 44.00 mm and both chairs still have support. This change leaves that path and the crossover generator alone.

## Candidate

[apply_stub.py](apply_stub.py) applies the previous pivot correction to pristine 564G, then inserts two blocks in the timber drawing routine. After chair selection, it projects each final timber end onto the local gauge axis about the pivot. Only a reduced E sleeper can lose a chair. Each rail whose gauge face is outside the projected interval gets the existing null chair before rendering. This preserves existing omissions, honours twist and avoids division near 90°. Support here means a gauge-face crossing, without a separate allowance for the entire chair footprint.

The input hash, output hash and new-file mode protect the source. Use the original 11 August 2026 unit and a fresh output path.

```sh
python3 apply_stub.py /path/to/original/math_unit.pas /path/to/new/math_unit.pas
```

Expected resulting SHA-256 is `826cc0cb0ae061420c477ba21d745b97205fb18d90e7bf467b33dda43f977242`.

## Desktop observations

Local Templot MCP ran 12 paired Win64 scenarios under Wine. In this comparison both builds already include the pivot change. The [before](windows/stub_before.psv) and [after](windows/stub_after.psv) samples contain the first complete E1 and E16 redraws of the straight stub. Distances below are model millimetres.

| E16 case | Length | Rails crossing | Earlier chairs | Candidate chairs |
|---|---:|---|---|---|
| Ordinary straight LH, curved RH, ordinary crossover | 46.75 | 1 and 3 | 1 and 3 | 1 and 3 |
| Shortened, single and reopened crossover | 44.00 | 1 and 3 | 1 and 3 | 1 and 3 |
| Forced straight LH, curved RH, untwisted crossover | 5.84375 | None | 1 and 3 | None |
| Forced crossover with stored −2.75 mm | 3.09375 | None | 1 and 3 | None |
| Forced, extended 8.25 mm | 14.09375 | 1 | 1 and 3 | 1 |
| Same with 27.5 mm lateral shift | 14.09375 | 3 | 1 and 3 | 3 |
| Forced, extended 35.75 mm | 41.59375 | 1 and 3 | 1 and 3 | 1 and 3 |

The three extension controls inject final ends in the diagnostic build. Every reduced redraw retains three actual outline segments and 16 web marks. The straight stub loses two sockets, two seats, four jaws, two grips and two keys. Adjacent E1 retains both chairs. The checker requires a completed redraw, checks parts independently of seat events and compares retained coordinates with pre-existing controls within 1e−8 mm. Those counts cover generated components before export.

## Regression checks

```sh
sha256sum -c measurements.sha256
sha256sum -c candidate.sha256
sha256sum -c windows/evidence.sha256
sha256sum -c windows/stub.sha256
python3 -B -m unittest -v test_chairs test_fix test_guard
python3 -B -m unittest discover -s windows -v
```

The original crossover records and six desktop replay tests retain the earlier failure. New tests compile the two insertions with Free Pascal, reject missing and wrong-rail guards, and detect incomplete or damaged measurement records. Native Windows Actions uses four jobs with 10 normal launches and 24 instrumented launches. Templot MCP checks fresh BOX loads and reads each diagnostic run. The five BOX files and four private executables require temporary staging. Only their [hashes](windows/stub_pins.json), the new code and numerical evidence belong here.

**Limits.** The original reporter's layout is unavailable. No physical validation or manufacturing approval.
