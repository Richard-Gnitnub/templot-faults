# Convert DOC and PDF contributions to editable Companion pages

**Engineering enhancement · Proposed · RVF-01**

A contributor should be able to write a Templot Companion page in Word or supply a PDF. The editor should receive an editable RichView Format (`.rvf`) file that opens in AM-Notebook and can be used in the Companion.

Martin Wynne suggested this in [Templot Club post 25888](https://85a.uk/templot/club/index.php?threads/templot5-more-progress-discussions.1193/post-25888). This records the idea for review. No implementation has been approved or tested.

## Proposed first version

1. Select a Word 97–2003 `.doc` file or a PDF with selectable text. Treat `.docx` support as a separate decision.
2. Convert locally to a new `.rvf` file. Keep headings, paragraph order, emphasis, lists, links and inline illustrations where supported. Preserve the original document.
3. Report anything that needs editorial attention, including uncertain PDF reading order or omitted formatting. Flag image-only scans as requiring OCR. Never report an empty document or a page-sized screenshot as a successful conversion.
4. Open the result in AM-Notebook, edit the text and preview the saved page in the Companion before publication.

Use the [published RVF specification](https://www.trichview.com/help/rvf_specification.html) and dependencies that contributors can build and redistribute without buying TRichView. The converter should work independently of Templot5 and Sketchboard. No changes to the Lazarus build, BOX or SK9 formats are proposed.

## How to verify it

First identify the RVF version and styles accepted by the target readers using a known-good, shareable Companion example. Record expected content independently of the converter.

| Check | Expected result |
|---|---|
| RVF-01-A · Word document | Compare a short illustrated article against the expected text, symbols, headings, list, link target and image placement. Edit a sentence, save and reopen it in AM-Notebook. |
| RVF-01-B · Text PDF | Convert the same article from a PDF. Check reading order and captions in the Companion preview. Confirm text remains editable. |
| RVF-01-C · Missing or damaged input | Reject a missing file, a truncated DOC and a damaged PDF with clear messages. Leave existing files intact. |
| RVF-01-D · Scanned PDF | Explain that text recognition is needed. Leave no misleading output. |

**Status · NOT RUN.** These are proposed acceptance checks. Confirm the target reader versions and example page before implementation.
