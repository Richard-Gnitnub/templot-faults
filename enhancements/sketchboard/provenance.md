# Sketchboard provenance and reuse decisions

[SB-01 proposal](README.md) · [Requirements](requirements.md) · [File register](file-register.csv)

**Review dated 26 December 2026.** Keep the original ZIP, commercial components, application binaries and artwork outside the public repository. Build the editor independently from documented behaviour and reviewed dependencies. The available evidence does not establish a redistribution grant for the package as a whole.

## What the archive establishes

The archive contains 247 files plus 16 directory entries. They include 123 Pascal sources, 84 compiled Delphi units and three top-level pairs of Pascal units and forms for the main window, settings and Copyboard. There is no complete application project, installer or executable. The archive's assembler and exact relationship to the installed program are unconfirmed.

Nils Haeck of SimDesign created the DtpDocuments engine. Both copies of `dtpDocument.pas` date its origin to 25 October 2002. Martin Wynne described [the supplier](https://85a.uk/templot/archive/topics/topic_1224.php) and [his modifications](https://85a.uk/templot/archive/topics/topic_2566.php). The [Templot2 change log](https://85a.uk/templot/archive/topics/topic_1511.php) records a working development version in 2011 and later SK9 launching.

| Evidence | Finding and proposed treatment |
|---|---|
| Purchased and modified 2.7.1 | `DTP_DOCUMENTS_PAID_MODIFIED/Source/Engine` contains 51 Pascal units. Of these, 41 refer to prior permission. In `dtpShape.pas` 904–908 the engine imports Templot units directly. Replace the engine unless rights covering this version and its changes can be established. |
| Public 2.93 | All 52 files in `DTP_DOUMENTS_OPEN` (archive spelling) match the [public source tree](https://github.com/acbarbosa1964/simdesign/tree/f9380465f621043dfe14ed11e2a31f8104a5ef2b/simlib/dtpdocuments/source). Of 49 Pascal files, 40 retain prior-permission wording and one more specifies written permission. The installer refers to a missing licence. The folder also lacks referenced dependencies including `sdStorage` and `simdesign.inc`. Hold pending clarification. |
| Evidence outside OPEN | Six files in the paid folder also match public files byte for byte. These are `dtpPolygonShape_org.pas`, `dtpDocument.dcr`, `JasPerLib.dll`, `libjpeg.dll`, `libtiff.dll` and `zlib.dll`. These matches do not establish permission to redistribute the libraries. |

The [Google Code project](https://storage.googleapis.com/google-code-archive/v2/code.google.com/simdesign/project.json) carries a BSD label. [Revision 222](https://storage.googleapis.com/google-code-archive/v2/code.google.com/simdesign/commits-page-1.json) added DtpDocuments on 5 March 2015. Martin described an open release in [2018](https://85a.uk/templot/archive/topics/topic_3189.php) and questioned permission for his modified commercial copy in [2020](https://85a.uk/templot/archive/topics/topic_3652.php). Even if the project label covers the later release, its scope for the earlier purchased branch is unresolved.

### Why the top-level forms merit review

The six top-level files have no separate release grant in the ZIP. Contributions can be accepted where rights are confirmed. A control reference alone cannot establish ownership of the calling code. The following comparisons with the SimDesign demo under `trunk/simlib/dtpdocuments/demos/editor` identify specific areas to review.

- The cursor blocks at `dtp_unit.pas` 465–474 and 8572–8582 match `dtpEditorMain.pas` 738–746 and 3295–3305 after trimming indentation and blank lines. The referenced cursor resource is missing.
- The anchor description at `dtp_settings_unit.pas` 1329–1366 resembles `fraShape.pas` 73–102, with differences in case, spacing and control flow. Two referenced demo units are missing. Both demo source headers call for prior permission.
- The save sequence at `copyboard_unit.pas` 428–433 and `dtp_unit.pas` 1719–1724 matches `dtpEditorMain.pas` 2675–2680. This is a common pattern and weak evidence on its own.

## Dependencies and release conditions

These are engineering recommendations. The original purchase agreements were unavailable. Current published terms cannot establish what an earlier agreement permitted or whether any existing release complied.

| Component | Evidence and decision |
|---|---|
| Templot5 | The reviewed 564g units `pad_unit`, `grid_unit`, `keep_select`, `bgkeeps_unit` and `export_draw_unit` have GPL-3.0-or-later headers. Retain notices, mark changes and provide corresponding source under the [GPL](https://opensource.org/license/gpl-3.0). Review `OpenTemplot2024.lpr` 23–33 for output, naming and attribution notices. Check other dependencies separately. |
| TRichView | [Section 3](https://trichview.com/order/license-trichview.html) permits licensed developers to distribute application EXEs and restricts sharing the main components as source or compiled units, including modifications. Section 4 separately addresses demos and additional components. Replace the editor and settings preview. The ZIP lacks `sb_rvf_unit`, `sb_rvf_outer_unit` and required vendor units. |
| wPDF | The [vendor terms](https://www.wpcubed.com/manuals/wpdf/licenseagreement.htm) condition runtime distribution on developer licensing, product type and credits. Keep vendor sources, objects and helpers out of the new build. See `dtp_unit.pas` 7024–7038 and the separate host route `pdf_laz_unit.pas` 332. |
| XML and compression | The paid folder's `dtpNativeXml.pas` and `sdCompressors.pas` contain two-condition grants. Retain copyright, conditions and disclaimers in source and binary documentation and check modifications. Prefer the existing 564g `xml_unit.pas` and `xml_compression_unit.pas`. The OPEN compressor has different wording. |
| Graphics and artwork | Twelve Graphics32 sources cite MPL 1.1. Review [Mozilla's guidance](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) before combining them. The PNG help file's `license.htm` restricts modified redistribution and requires credit. The zlib wrapper cites conflicting versions. Choose reviewed replacements for codecs, rulers and colour controls. Check fonts, library artwork and example diagrams independently. |
| Proposed toolkit | Eleven [Qt Base 6.12.1](https://github.com/qt/qtbase/tree/v6.12.1) source headers including [QTextEdit](https://github.com/qt/qtbase/blob/v6.12.1/src/widgets/widgets/qtextedit.cpp) and [QPdfWriter](https://github.com/qt/qtbase/blob/v6.12.1/src/gui/painting/qpdfwriter.cpp) offer LGPLv3 and GPLv3 options. Review the actual packages, plugins and notices against [Qt's obligations](https://www.qt.io/development/open-source-lgpl-obligations). GPL-3.0-or-later for new project code remains a proposal. |

The [published RVF specification](https://www.trichview.com/help/rvf_specification.html) supports independent format work. RVF differs from RTF. The preview is visible in `dtp_settings_unit.pas` 279 and 1911–1951. The EMF and RVF pairing is evidenced by `dtp_unit.pas` 7611–7664 and `dtpExposedMetafile.pas` 232–247, 316–331. Generic SimDesign samples use STOR 1.0. They cannot substitute for genuine SK9 fixtures.

This review examined source. For a documented clean-room implementation, separate the review from developers working from an independently checked behavioural specification and lawful observations. A separate process alone does not resolve rights. Before distribution, inventory dependencies, verify notices, test a clean build without purchased components and resolve any disputed reuse with the rights holder.

## Evidence and verification limits

The [file register](file-register.csv) keeps the eight original columns and all 247 records. Only the UTF-8 byte-order mark and line endings changed for Git. Match each path, byte length and SHA-256 against the reviewed ZIP. Compare content against all non-directory entries outside `.svn` in the [SimDesign archive](https://storage.googleapis.com/google-code-archive-source/v2/code.google.com/simdesign/source-archive.zip). Identical bytes establish shared content. The register records recommendations for this build, without granting permission.

| Disposition | Files | Interpretation |
|---|---:|---|
| CONDITIONAL | 14 | Two utilities and twelve Graphics32 units require individual compliance checks. |
| HOLD | 60 | Keep out until rights or provenance are resolved. |
| REPLACE | 56 | Implement the behaviour independently or select reviewed alternatives. |
| EXCLUDE | 109 | Omit legacy binaries, objects, resources, help and backups. |
| RECORD | 8 | Retain evidence of notices and instructions for each relevant component. |

[556b](https://sourceforge.net/projects/opentemplot/files/t5_files_556b_06_feb_2025.zip/download) referred Sketchboard users to Templot2. The [564g source](https://85a.uk/templot/club/index.php?threads/564g-code-files.1602/) shows the separate launcher. The [566d installation](https://85a.uk/templot/club/index.php?threads/model-context-protocol-mcp-some-help-from-ai.1697/post-25828) contains distinct `templot_2.exe` and `sketchboard.exe` files. The latter identifies as 32-bit Templot2 2.57.a, build 2.57.1.19114, with embedded TRichViewEdit and wPDF3 names. These observations cannot prove an exact source-to-binary match. Martin also [described the closed helpers](https://85a.uk/templot/club/index.php?threads/templot5-more-progress-discussions.1193/post-25888).

| Prior review result | Scope |
|---|---|
| PASS | ZIP integrity, 247 file records, 58 public byte matches, 162 entries in the 564g source manifest and five installed files compared with the unpacked 566d installer. |
| PASS | [Templot MCP 0.2.0](https://github.com/Richard-Gnitnub/templot-mcp/tree/549c6337e4a23d5afe608796575c7fadfea9a086) passed 62 offline tests and protocol validation. Static queries found 20 Sketchboard menu matches each in 557a and 566d. Menu visibility and functionality were not established. |
| FAIL | Standalone build completeness of the supplied ZIP. The project entry point and required units are missing. |
| BLOCKED | Historical redistribution clearance for the whole collection and exact source mapping to the shipped program. |
| NOT RUN | Compilation of a replacement, live interchange, genuine BOX and SK9 round trips, printing and physical checks. No SK9 example was supplied in the ZIP. |

| Reviewed input | SHA-256 |
|---|---|
| Sketchboard source ZIP | `111b9d4456a29bdee7a78ab1e5ac2373ae06a77e607b52e8620eb5162a9808b8` |
| SimDesign source ZIP | `17cedcaab3cb05bab33da20872d923b8fa0e3340e5c648df10d557e962b62097` |
| 564g source ZIP | `751a1a07c408375765e84aa99dcbd7967df76559feb07ebad000fc6ca0c1d585` |
| 566d installer | `f8d0a42eafc8270fb6bd2dcac393b9f3f43847a04aa542c5d8b37d0ff713ba9e` |
| 566d templot_5.exe | `9f54aff3c44be5844d75b9c1e5978ae9d603d3b9aa36172e0073deb900460a0b` |
| 566d sketchboard.exe | `97e39534a4e9bfce732fce88785eacbd97b02a1ae9e459a48e1c372b6bdd68c2` |
| Original forum CSV | `e618ecdbaaf2f0e7069269500d22dc81ce86c533e0d8c5e626fd747a7c64c988` |
| UTF-8 Git CSV | `40769d64ca5047753bfa58d19eb576ea9df7366e919a96cc259e139e97ef8166` |
