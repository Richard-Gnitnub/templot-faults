# Open-source Sketchboard for Templot5

**Engineering enhancement · SB-01 · Proposed for review**

A modeller tracing a goods shed over a map should be able to draw a translucent polygon in Sketchboard, see it in the right place on the Trackpad and adjust the track around it. The same drawing should work as a printed layout plan. Martin Wynne [demonstrated this workflow](https://85a.uk/templot/club/index.php?threads/templot5-more-progress-discussions.1193/post-25881) and described the separate Templot5 helper as temporary.

The [replacement proposal](https://85a.uk/templot/club/index.php?threads/templot5-more-progress-discussions.1193/post-25887) aims to keep that workflow and existing drawings usable while allowing contributors to build the editor without commercial Delphi controls. The implementation language and final integration model remain open for review.

- [User requirements 01–12 and acceptance checks](requirements.md)
- [Software origins, licence evidence and build identities](provenance.md)
- [File register with 247 individual recommendations](file-register.csv)

## First prototype

Keep Templot5 responsible for track geometry. Start with a selectable editor behind the existing Sketchboard button. Leave the installed helper intact for comparison. Use the Templot5 export routines to supply a rendered plan, scale and origin. Return an overlay with a model-sized building and a fixed title. Refit the plan to a different scale and check both objects against [the scale example](requirements.md#scale-and-position).

This prototype tests whether the temporary arrangement can support accurate planning. Compare its responsiveness and refresh behaviour with Templot2 before deciding whether to keep a separate process or integrate directly into Lazarus. A standalone mode would also need a way to render BOX data without a running Trackpad.

### Existing interchange in 564g

The following describes the inspected source. Neither the proposed editor nor a live exchange was tested.

| Direction | Files and behaviour |
|---|---|
| Templot5 to Sketchboard | Clear the previous completion flag. If the storage box is empty, store the control template. Write a BOX snapshot to `internal/sb_swap.sbk`, paper colour to `sb_swap_data.txt` and optional background shapes to `sb_swap.bgs3`. Launch `sketchboard.exe` and wait for it to close. |
| Sketchboard to Trackpad | The Trackpad looks for `sb_done.txt`, `sb_swap_back.bmp` and `sb_swap_back.txt`. The 11 numbers in order are dots/mm, model width and height in mm, horizontal and vertical stretch, ruler X and Y offsets, fx, fy, then Trackpad **Y followed by X** offsets. |

See `pad_unit.pas` 5746–5828 and `grid_unit.pas` 4097–4141. No SK9 file passes through this exchange. The rendered input above is a proposed extension using `export_draw_unit.pas` 1833 and `export_unit.pas` 550, 1196. For the new path, isolate each session and write the completion flag last. Cancellation, stale files or invalid placement data must leave the previous view intact.

## Candidate replacements

| Existing function | Candidate | Effect on Templot5 and Lazarus |
|---|---|---|
| DtpDocuments layout and selection | [Qt Graphics View](https://doc.qt.io/qt-6/graphicsview.html) with a separate page and model coordinate system | A separate editor requires a C++ build and packaging. Only the launcher and exchange need host changes for the prototype. |
| Graphics32 drawing | QPainter and QImage | Preserve the track renderer. Verify clipping, line widths, opacity and metafile handling. |
| TRichView editing and preview | [QTextEdit and QTextDocument](https://doc.qt.io/qt-6/richtext.html) | Replace both controls. Existing formatted blocks need an RVF adapter and EMF regeneration. |
| wPDF output | [QPdfWriter](https://doc.qt.io/qt-6/qpdfwriter.html) and QPrinter | Limit the change to Sketchboard. Leave Templot5's separate PDF route alone. |
| XML and compression | QXmlStreamReader or reviewed Templot5 utilities | Retain the host's XML handling. A separate reader must understand the SK9 container and embedded resources. |

The Qt option keeps Qt out of the Lazarus host build. For one Lazarus executable, assess [BGRABitmap](https://github.com/bgrabitmap/bgrabitmap), [RichMemo](https://wiki.freepascal.org/RichMemo) and fpPDF against the same requirements and licence checks. Neither option establishes file compatibility.

## Preserve existing files

**BOX owns the track geometry.** Start with read-only access to `OT0` and `OZ0` from 245a onwards. Verify partial templates, groups, custom timber positions and trailing data. For older `N 0` and `NX0` files, 564g renames the file and calls `t2_converter.exe`. Keep originals untouched. Identify unsupported versions explicitly until an independent conversion path is verified. See `keep_select.pas` 797–810, 3754–4051, 5650–5666 and 6164–6208.

**SK9 owns the artwork and the saved track view.** The supplied writer indicates STOR 1.1 named streams, `Index.xml`, numbered page XML, nested objects, transforms, thumbnails and bitmap or metafile resources including HCK. Preserve the linked plan identifier and its 13 values, fixed and locked items, unknown records and original resources. See `sdStorage.pas` 58–63, 572–620 and 712–747, `dtpDocument.pas` 1213–1216 and `dtp_unit.pas` 6084–6107, 6382–6406 and 6592 onwards.

**Formatted text has two representations.** Preserve the Enhanced Metafile (EMF) appearance and editable RichView Format (RVF) payload, dimensions, margins, background and border. Keep untouched payloads byte-identical. Offer a preview or flag unsupported blocks. Enable editing only where both representations can be saved consistently and reopened. [RVF-01](../companion-doc-pdf-to-rvf.md) could share format tests. Its document converter alone would not cover SK9.

Start with import and inspection. Save to a new file and refuse lossy overwrites. Confirm interoperability in both directions on independent examples before claiming support by version and feature.
