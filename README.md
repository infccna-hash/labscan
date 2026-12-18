# LabScan — lab imaging workbench

A browser-based microscopy imaging workbench for the biomedical lab, in the spirit of routine-lab imaging software. Everything runs locally in the browser: no server, no install, images never leave the machine.

Built for labs that already own a microscope and a camera but are stuck with poor software: install LabScan on the lab PC, plug in the camera, and work. Fully offline, French or English.

## Install

Download from the [Releases page](https://github.com/infccna-hash/labscan/releases):

| System | File | How |
|---|---|---|
| Windows 10/11 | `LabScan-<version>-win-x64.exe` | Run it, choose the folder, done. Start-menu and desktop shortcuts are created. |
| Linux (Ubuntu, Debian, Mint) | `LabScan-<version>-linux-amd64.deb` | `sudo apt install ./LabScan-*.deb`, then open LabScan from the menu. |
| Any Linux | `LabScan-<version>-linux-x86_64.AppImage` | `chmod +x LabScan-*.AppImage` and run it. No install needed. On **Ubuntu 24.04 or newer**, AppImages first need FUSE 2: `sudo apt install libfuse2t64` (older Ubuntu: `libfuse2`). The system also blocks Chromium's sandbox for AppImages, so LabScan starts without it and says so: **use the .deb there** for full protection. |

The installers are not code-signed yet, so Windows SmartScreen may say "unknown publisher": click **More info → Run anyway**.

What the desktop app adds over the web version: no camera permission prompts, native Save dialogs (default folder `Documents/LabScan`), bundled fonts, one window per PC, and the training log kept in the app's own storage across restarts.

## Build it yourself

```bash
npm install
npm start                 # run from source
npm run dist:linux        # dist/*.AppImage and dist/*.deb
npm run dist:win          # dist/*.exe (on Windows, or Linux with Wine)
```

Releases are built by GitHub Actions on GitHub's own Windows and Linux machines. Either push a tag such as `v1.0.0`, or open **Actions → Build installers → Run workflow** and type the version: the installers, plus `SHA256SUMS.txt`, appear on the Releases page a few minutes later. Leave the version empty to build without publishing.

The same app runs in a browser too: `app/` is a static site (serve it over HTTPS for the live camera).

## White cell differential (formule leucocytaire)

The daily manual differential, done on screen instead of a mechanical tally counter.

1. **Analyze → WBC differential**: enter the lab's case code (never a patient name), the operator who validates, stain, target (100 or 200) and optionally the WBC count.
2. **Live camera**: centre a field, press **Space** or the foot pedal to snap it.
3. Press **1–5** to choose the type (1 neutrophil, 2 lymphocyte, 3 monocyte, 4 eosinophil, 5 basophil, **0** can't tell), then click each white cell. Clicking a mark with another type relabels it; with the same type removes it.
4. **Space** returns to live for the next field. Counting stops at the target.
5. **Finish and report** prints: counts, percentages, absolute counts from the WBC, cells not classified, and *"White cell differential — manual count, n = 100 — validated by …"*. Counting assistance, not a diagnosis.

Counter mode claims the digit keys and Space/Enter/F9/Page Down, so a foot pedal snaps fields instead of creating stray images. "Keys only" mode keeps a plain tally without positions.

## Spermogramme (semen analysis)

Analyze → **Spermogramme**, following the WHO laboratory manual, 6th edition (2021). Case code and operator only, no patient name; abstinence, volume and pH entered by hand.

| Assessment | How it is counted | Keys |
|---|---|---|
| Concentration | Snap the counting chamber, click each head in the counted squares; dilution, square size and squares per replicate set the volume | 1 |
| Motility | Keys only, on the live view (Space never snaps here) | 1 PR · 2 NP · 3 IM |
| Vitality (eosin-nigrosin) | Click each spermatozoon, or keys only | 1 live · 2 dead |
| Morphology (strict criteria) | Click each spermatozoon; predominant finding | 1 normal · 2 head · 3 midpiece · 4 tail · 5 excess residual cytoplasm |

Every assessment is counted in **two replicates** (200 each) and their agreement is checked against counting error: Poisson for concentration (difference ≤ 1.96·√(N₁+N₂)), binomial for proportions. The live results table shows concentration, total sperm number, PR, total motility, vitality and normal forms beside the **WHO 2021 lower reference limits** (volume 1.4 mL, 16 × 10⁶/mL, 39 × 10⁶, total motility 42 %, PR 30 %, vitality 54 %, normal forms 4 %, pH 7.2), marking values below a limit with ↓. The report states that these limits are the 5th centile of fertile men and that a value below a limit is not a diagnosis, and ends *"Semen analysis — manual count — validated by …"*. Clicked spermatozoa (concentration, vitality, morphology) go to the training log with their field images, labelled `assessment:class` and replicate.

### Automatic sperm detection and CASA

- **Stills** (concentration, vitality, morphology): each snapped field is scanned for sperm heads (contrast against a 6 µm local background, an erosion step that removes tails and grid lines, size and shape limits in µm) and every candidate gets a ring; 1–5 labels the highlighted one, Tab skips, a click adds a missed one. The detector never assigns a class.
- **Motility (CASA)**: record 1–3 s from the live camera, open a video file, or run the synthetic clip. Heads are detected in every frame, linked into tracks, and each track gets VCL, VSL, VAP, LIN, STR, WOB, ALH and BCF. Tracks are classed progressive / non-progressive / immotile with **adjustable thresholds** (defaults: PR if VAP ≥ 25 µm/s and STR ≥ 80 %, IM if VAP < 4 µm/s). These are not WHO values (the WHO manual does not fix CASA cut-offs) and should be checked against manual counts in each lab. A concentration estimate uses the chamber depth (default 20 µm). The technician reviews the overlay, corrects any track with a key and a click, then adds the tracks to replicate 1 or 2; every track, its kinematics and every correction are logged.
- **Synthetic samples with ground truth**: a moving phase-contrast clip (known PR / NP / IM for each cell) and counting-chamber, vitality and morphology stills with known counts. On four synthetic clips, 66–70 of 68–70 trackable cells were tracked and 3 of 271 matched tracks were misclassified; on the stills, 120/120, 61/60 and 60/60 heads were found. Synthetic images are cleaner than real ones: these numbers check the code, not clinical performance.

### Automatic white cell detection

Each snapped field is scanned for violet nuclei (per-field threshold, sizes from the calibration, lobes of one cell merged) and every candidate gets a dashed ring. Press 1–5 or 0 to label the highlighted ring and jump to the next; Tab skips a false ring; clicking anywhere still adds a cell the detector missed. A ring is only a candidate: nothing is counted until the technician's key says so. Detection is tuned to over-detect rather than miss. Its candidates (labelled, skipped) are stored with each field.

### Classifier slot (optional, offline)

**Install model…** loads a `wbc.onnx` with its `wbc.json` (classes, input, crop rule, temperature, per-class floors, model id, sha256). A file that doesn't match its sha256 is refused. The model runs on the lab PC with the bundled ONNX Runtime and shows «suggestion · à valider» on each ring; below a class's floor it suggests **0 — Indéterminée**. Points keep the technician's `cls` and store the model's guess separately as `pred:{cls, conf, model}`, so accept/override is measurable per class. `training/stub/` holds a meaningless stub model for testing the slot only.

### Training the classifier

`training/wbc_classifier.ipynb` (Google Colab, free GPU): you supply the PBC and Raabin-WBC zips after reading their terms; it splits Raabin by film, weights classes for the ~30:1 imbalance, crops with the app's own detector and framing rule, reports the **cross-dataset per-class table** (PBC → Raabin, Raabin → PBC) as the headline, calibrates with temperature scaling (ECE + reliability curve), sets per-class floors, and exports `wbc.onnx` + a stamped `wbc.json`. Section 9 fine-tunes on a LabScan export (lab consent required). No accuracy is claimed until it has been run.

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
