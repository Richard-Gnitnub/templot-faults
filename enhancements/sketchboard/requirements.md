# Sketchboard user requirements

[SB-01 proposal](README.md) · [Evidence and limits](provenance.md)

The 26 December 2026 review identified these behaviours from the supplied forms and source, with [intended uses](https://85a.uk/templot/archive/topics/topic_1971.php), [Trackpad examples](https://85a.uk/templot/archive/topics/topic_2376.php) and [background shape guidance](https://85a.uk/templot/archive/topics/topic_2016.php). IDs and wording follow the original requirements report. The proposed replacement has yet to demonstrate them.

Source references use line numbers in the reviewed archive. D and S refer to `dtp_unit.pas` and `dtp_settings_unit.pas`. DF and SF are their matching `.dfm` forms. C is `copyboard_unit.pas`. E is `dtpDocument.pas` in the modified engine.

| ID | User goal | Expected behaviour | Source lines |
|---|---|---|---|
| 01 | Start a drawing | Begin with a blank page, the current track plan or a saved SK9 drawing. Set paper dimensions, orientation, margins, colour, guides and snapping. | S 1029-1152, D 676-740, SF 12145-12682 |
| 02 | Choose the track | Show all background templates, a selected group or the current control template. Fit the view to the design, background shapes or a chosen boundary. | SF 11878-11999, D 5819-5872 |
| 03 | Set the detail | Switch between diagram and detailed track. Choose grids, pictures, symbols and colours. Use detail for the control template or partial templates omitted from diagrams. | D 3491-3504, 5833-5850, SF 12008-12137 |
| 04 | Place one plan | Place one scale-linked view as a vector or bitmap, fitted to the page or a drawn area. Add further views as ordinary images. Only the linked view sets the model rulers. | S 1193-1226, E 1676-1720 |
| 05 | Work to scale | Distinguish page millimetres from model millimetres. Use rulers, numeric positions, dimensions and angles to fit a platform or building to the track. | S 1486-1512, D 6592-6650 |
| 06 | Update safely | Refresh automatically, update manually or lock the saved view. Reposition and scale artwork when the reference changes. Keep fixed items such as titles in place. | D 648-669, D 5685-5774 |
| 07 | Draw and label | Add shapes, lines, arrows, polygons, freehand areas and plain or formatted text. Change outlines, fills, opacity and fonts. Size a mimic panel from a chosen track area. | S 6291-6371, S 6429-6520 |
| 08 | Import artwork | Bring in PNG, GIF, JPG, BMP, EMF or WMF images. Paste or scan images. Use encoded bitmap filenames for scale and credits, or draw a box to size the image manually. | D 8140-8182, S 4460-4775 |
| 09 | Edit and reuse | Move, resize, rotate, align, group, split, reorder or lock items. Reuse a group as a custom symbol, or keep a library of items in a Copyboard SK9 file. | DF 810-965, S 5528-5558, C 467-547 |
| 10 | Check the fit | Show artwork on the Trackpad using the plan as a scale reference. Edit the artwork in Sketchboard. Select faster rendering or higher display quality as needed. | D 6755-6818, SF 12754-12829 |
| 11 | Protect work | Save and reopen SK9 drawings. Warn before replacing unsaved work. Restore up to ten batches of deletions. Clear artwork separately from the trackplan. | D 676-787, 1494-1506, D 7060-7098, 7762-7777 |
| 12 | Print and share | Print to fit or at page size across one or more sheets. Export PDF, PNG, GIF, JPG or BMP. For model-size templates, include artwork through Trackpad Output. | D 995-1090, 6965-7025, D 7923-7934 |

## Scale and position

A goods shed 120 mm long in the model spans 12 mm on a 1:10 page and 6 mm at 1:20. Refit the track view. The shed stays at its model coordinates and the title stays at its page coordinates. If a siding moves, the shed remains where the modeller placed it. Check the fit on the Trackpad and move the shed explicitly if needed.

When the matching BOX file is unavailable, locking the plan protects the saved view. Automatic refresh uses the current Trackpad and could substitute another layout.

## Proposed acceptance checks

**NOT RUN.** Use shareable reference files with expected results recorded independently of the candidate. Retain a valid example, an absent input and a damaged variant for each relevant check. Record application builds, file digests, scale, tolerances and results before making compatibility claims.

| Check | IDs | What to verify |
|---|---|---|
| SB-01-A · Plan selection | 01–04 | Open a blank page and a saved page. Compare control, group and full views against known templates in both detail modes. A second ordinary image must leave the model rulers unchanged. |
| SB-01-B · Overlay | 05–07, 10 | Run the goods shed example above with distinct, nonzero X and Y offsets. Reject swapped axes, an inverted sign, duplicate rails or a moving title. Confirm cancellation and missing or stale results preserve the last good overlay. |
| SB-01-C · Artwork | 07–09 | Paste and import images with known scale and credits. Transfer a grouped symbol through Copyboard. Verify opacity, stacking and grouping after reopening. Flag missing resources and unsupported content. |
| SB-01-D · Persistence | 06, 09, 11 | Open a real SK9 in the replacement, save a copy, reopen in legacy Sketchboard and repeat in reverse. Compare linked plan data, groups, locks, text, EMF and untouched payloads. Test unsaved changes, deletion recovery, a truncated stream and an unrecognised object. |
| SB-01-E · Geometry | 02–06, 10–11 | Load known BOX files by version. Check track geometry, custom timbers and selected templates. Reject unsupported input safely. Reopen any future BOX exports in Templot and confirm the original file's digest is unchanged. |
| SB-01-F · Output | 05, 07, 12 | Check page size, line breaks, text editability in the drawing, image exports and tiled output. Measure the 12 mm and 6 mm examples on the page. Verify full-size construction output separately through Trackpad Output. |
