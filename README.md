# LabScan — lab imaging workbench

A browser-based microscopy imaging workbench for the biomedical lab, in the spirit of routine-lab imaging software. Everything runs locally in the browser: no server, no install, images never leave the machine.

Built for labs that already own a microscope and a camera but are stuck with poor software: plug the camera into any PC, open LabScan, and work.

**Run it:** enable GitHub Pages (Settings → Pages → Deploy from branch → `main` / root) and open `https://infccna-hash.github.io/labscan/`. The live camera needs that HTTPS address; opening `index.html` as a file works for everything else.

**Install it:** in Chrome or Edge, click **Install app** in the header (or the install icon in the address bar). LabScan then opens in its own window and keeps working with no internet connection.

**Language:** French or English, switched with the FR / EN button. French is chosen automatically on French- and Arabic-language systems.

## White cell differential (formule leucocytaire)

The daily manual differential, done on screen instead of a mechanical tally counter.

1. **Analyze → WBC differential**: enter the lab's case code (never a patient name), the operator who validates, stain, target (100 or 200) and optionally the WBC count.
2. **Live camera**: centre a field, press **Space** or the foot pedal to snap it.
3. Press **1–5** to choose the type (1 neutrophil, 2 lymphocyte, 3 monocyte, 4 eosinophil, 5 basophil, **0** can't tell), then click each white cell. Clicking a mark with another type relabels it; with the same type removes it.
4. **Space** returns to live for the next field. Counting stops at the target.
5. **Finish and report** prints: counts, percentages, absolute counts from the WBC, cells not classified, and *"White cell differential — manual count, n = 100 — validated by …"*. Counting assistance, not a diagnosis.

Counter mode claims the digit keys and Space/Enter/F9/Page Down, so a foot pedal snaps fields instead of creating stray images. "Keys only" mode keeps a plain tally without positions.

### Training log (stays on the lab's PC)

Every snapped field is stored in the browser's local database with its **full-resolution image** and each labelled cell — `{fieldId, imageFullRes, cal, objective, stain, cameraLabel, operator, timestamp, points:[{x,y,cls,conf}]}` — plus a log of every add, relabel and removal. Unfinished counts survive a reload and can be resumed.

Export (.zip: `manifest.json` + `images/*.png`) is only enabled after entering the lab's name and consent reference and confirming its written consent (Law 18-07). Case codes are never exported.

## Features

- **Live camera** — live view from any USB camera that works as a standard webcam (UVC): camera and resolution picker, objective selection with live scale bar and graticule, freeze, snap to gallery, time-lapse (5 s to 5 min). Snap with Space, Enter, F9 or Page Down, so USB foot pedals that send a key press work too.
- **Calibration** — objective presets (4× to 100×) or a custom scale from a stage micrometer; scale bar and graticule overlay.
- **Annotations and measurements** — line, arrow, polyline, caliper, rectangle, circle, polygon, freehand contour, angle, angle between two lines, cell count and text. Area, perimeter, diameter and angle readouts, colour and size per annotation, undo/redo, mean/SD statistics.
- **Histogram and adjustments** — RGB histogram, black/white point, gamma, Min/Max and Best fit, brightness, contrast, saturation, sharpness, invert, over-exposure indicator, split-view image comparison.
- **Analysis**
  - Cell counting (threshold detection, then manual correction in up to four classes)
  - Counting chamber: live/dead split by trypan-blue stain, viability and cells/mL using the Neubauer formula `cells/µL = cells × dilution ÷ (squares × square area mm² × 0.1 mm)`
  - Confluency (% of field covered, with mask overlay)
  - Transfection efficiency (cells from a phase-contrast image, classed by brightness in the matching fluorescence image)
- **Combine images** — fast panorama stitching, extended depth of field from a focus stack, multichannel colour composite.
- **Files** — list/grid view, search, sort, rename, delete.
- **Reports** — four templates (images grid, one image per page, measurements by type, analysis summary) saved as printable HTML.
- **Export** — annotated PNG/JPEG, plain image, and CSV of all measurements and counts.

Synthetic sample images (stained tissue, phase contrast + GFP pair, counting chamber) load on start so every feature can be tried immediately.

## Shortcuts

`Space` / `Enter` snap (live) · `V` select · `L` line · `W` arrow · `P` polyline · `K` caliper · `R` rectangle · `C` circle · `G` polygon · `O` contour · `A` angle · `D` line angle · `N` count · `T` text · `F` fit · `+`/`-` zoom · `Enter` finish shape · `Esc` cancel · `Del` delete selected · `Ctrl+Z` / `Ctrl+Y` undo/redo

## Limits

- Opens JPEG, PNG and WebP (TIFF only where the browser supports it; no CZI).
- Live camera works with USB cameras that appear as a webcam. Wi-Fi microscope cameras and cameras that only run through their maker's driver software need a separate desktop helper. Camera exposure and white balance are set by the camera itself; no video recording or barcode scanning yet.
- Close the camera maker's software before opening the live camera — only one program can use it at a time.
- Objective presets assume a typical 5 MP camera on a 0.5× adapter — calibrate with a stage micrometer for real measurements.
- Detection and live/dead/transfection classification use thresholding, not trained AI models. Research use only; not for diagnostic decisions.
