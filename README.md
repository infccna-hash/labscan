# LabScan — lab imaging workbench

A browser-based microscopy imaging workbench for the biomedical lab, in the spirit of routine-lab imaging software. Everything runs locally in the browser: no server, no install, images never leave the machine.

**Run it:** open `index.html` in Chrome, Edge or Firefox, or enable GitHub Pages (Settings → Pages → Deploy from branch → `main` / root).

## Features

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

`V` select · `L` line · `W` arrow · `P` polyline · `K` caliper · `R` rectangle · `C` circle · `G` polygon · `O` contour · `A` angle · `D` line angle · `N` count · `T` text · `F` fit · `+`/`-` zoom · `Enter` finish shape · `Esc` cancel · `Del` delete selected · `Ctrl+Z` / `Ctrl+Y` undo/redo

## Limits

- Opens JPEG, PNG and WebP (TIFF only where the browser supports it; no CZI).
- No live camera, video, time-lapse or barcode scanning.
- Objective presets assume a typical 5 MP camera on a 0.5× adapter — calibrate with a stage micrometer for real measurements.
- Detection and live/dead/transfection classification use thresholding, not trained AI models. Research use only; not for diagnostic decisions.
