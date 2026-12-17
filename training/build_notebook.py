"""Generates training/wbc_classifier.ipynb (run: python3 training/build_notebook.py).
Keeping the notebook as code makes it reviewable in git diffs."""
import json, pathlib

cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md(r"""
# LabScan — white cell classifier (training notebook)

Trains the 5-class white cell classifier used by LabScan's **WBC differential** (`wbc.onnx` + `wbc.json`).

**Runtime:** Google Colab → *Runtime → Change runtime type → T4 GPU*. About 20–40 minutes end to end.

**What this notebook will not do**
- It does not download or redistribute datasets. You download them yourself (cell 2) after reading their terms.
- It claims no accuracy until you have run it. The headline is the **cross-dataset, per-class table** in section 6, with basophils called out. Expect it to be worse than the in-domain number, and expect the basophil row to be the weakest.
- The model is **counting assistance**. In LabScan it only *suggests*; the technician's key decides every cell.
""")

md(r"""
## 1. Licences — read before running

Checked on 2026-12-18:

| Dataset | What the source says | Consequence |
|---|---|---|
| **PBC** (Acevedo et al., *Data in Brief* 2020, 17,092 images, 8 classes, 360×363 jpg) | The UPC repository record lists **CC BY 4.0**. It was not confirmed whether that licence field covers the images or only the article. | Credit the authors in anything you ship. Check the licence on the dataset's own download page. |
| **Raabin-WBC** (Kouzehkanan et al., *Sci Rep* 2022) | The paper says the data is "freely available for all" at raabindata.com. **No explicit dataset licence was found**, and the site could not be fetched when this was written. | Fine for research. **Before selling a model trained on Raabin, get written permission from the Raabin team.** |

Set `I_HAVE_READ_THE_TERMS = True` only after reading the terms on each dataset's own page.
""")
code(r"""
I_HAVE_READ_THE_TERMS = False   # <- set to True after reading both datasets' terms
assert I_HAVE_READ_THE_TERMS, "Read the dataset terms first (see the table above)."
""")

md(r"""
## 2. Data — you provide the zips

Put the zips in your Google Drive (e.g. `MyDrive/labscan_data/`) and set the paths below.

- **PBC**: the "PBC_dataset_normal_DIB" zip from the dataset page linked from DOI 10.1016/j.dib.2020.105474. Folder per class (`neutrophil`, `lymphocyte`, `monocyte`, `eosinophil`, `basophil`, plus `ig`, `erythroblast`, `platelet`, which are skipped).
- **Raabin-WBC**: the **double-labelled cropped cells** (train and test sets) from https://www.raabindata.com/free-data/ . Only double-labelled cells are used, since those are the ones two experts agreed on.

Optional: a **LabScan training export** (`labscan_dataset_*.zip` from the app). It is only for the lab fine-tuning in section 9, and only with the lab's written consent.
""")
code(r"""
from google.colab import drive
drive.mount('/content/drive')

PBC_ZIP          = '/content/drive/MyDrive/labscan_data/PBC_dataset_normal_DIB.zip'
RAABIN_TRAIN_ZIP = '/content/drive/MyDrive/labscan_data/Raabin_Train.zip'
RAABIN_TEST_ZIP  = '/content/drive/MyDrive/labscan_data/Raabin_TestA.zip'   # optional; '' if absent
LABSCAN_EXPORT   = ''   # optional, section 9

# Raabin film (smear) id from a file name. LOOK at the printed sample names in section 3 and set this.
# If no film id can be recovered, the notebook falls back to the official train/test split and SAYS SO in the metrics.
RAABIN_FILM_REGEX = None   # e.g. r'^(\d+)_'  (a capture group that is the same for every cell of one film)
""")
code(r"""
!pip -q install onnx onnxruntime scikit-learn
import os, re, io, json, math, time, random, zipfile, hashlib, shutil, pathlib, datetime
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from scipy import ndimage as ndi
from sklearn.metrics import f1_score, balanced_accuracy_score, confusion_matrix, precision_recall_fscore_support
import torchvision
from torchvision import transforms as T
print('torch', torch.__version__, '| torchvision', torchvision.__version__, '| GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none (this will be slow)')
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
""")

md(r"""
## 3. Configuration and indexing

Class order is the LabScan order. It is written into `wbc.json`, and the app maps outputs by name, never by position.
""")
code(r"""
CFG = dict(
    seed=1234,
    classes=['neutrophil','lymphocyte','monocyte','eosinophil','basophil'],
    img_size=224,
    cell_fraction=0.55,        # cell diameter fills 55% of the crop side; the rest is red-cell context (same rule as the app)
    ring_factor=1.75,          # ring radius = 1.75 x nucleus half-extent (same as the app's detector)
    arch='mobilenet_v3_small',
    epochs=14, batch=96, lr=2e-3, weight_decay=0.02, label_smoothing=0.05,
    class_weight_power=0.5,    # weights ~ (1/freq)^0.5, plus a balanced sampler: handles the ~30:1 neutrophil:basophil imbalance
    val_fraction_films=0.15,
    floor_target_precision={'neutrophil':0.95,'lymphocyte':0.95,'monocyte':0.93,'eosinophil':0.95,'basophil':0.97},
)
random.seed(CFG['seed']); np.random.seed(CFG['seed']); torch.manual_seed(CFG['seed'])
ALIASES = {'neutrophil':'neutrophil','neutrophils':'neutrophil','lymphocyte':'lymphocyte','lymphocytes':'lymphocyte',
           'monocyte':'monocyte','monocytes':'monocyte','eosinophil':'eosinophil','eosinophils':'eosinophil',
           'basophil':'basophil','basophils':'basophil'}
WORK = pathlib.Path('/content/work'); WORK.mkdir(exist_ok=True)

def unzip(z, name):
    if not z: return None
    out = WORK/name
    if not out.exists():
        with zipfile.ZipFile(z) as f: f.extractall(out)
    return out

def index(root, source):
    rows, skipped = [], {}
    for p in pathlib.Path(root).rglob('*'):
        if p.suffix.lower() not in ('.jpg','.jpeg','.png','.bmp','.tif','.tiff'): continue
        cls = next((ALIASES[q.name.lower()] for q in p.parents if q.name.lower() in ALIASES), None)
        if cls is None:
            k = p.parent.name; skipped[k] = skipped.get(k,0)+1; continue
        rows.append(dict(path=str(p), cls=cls, y=CFG['classes'].index(cls), source=source, film=None))
    print(f'{source}: {len(rows)} images used; skipped folders: {skipped}')
    return rows

pbc   = index(unzip(PBC_ZIP,'pbc'), 'PBC')
rtr   = index(unzip(RAABIN_TRAIN_ZIP,'raabin_train'), 'Raabin-train')
rte   = index(unzip(RAABIN_TEST_ZIP,'raabin_test'), 'Raabin-testA') if RAABIN_TEST_ZIP else []
print('Sample Raabin file names (use them to set RAABIN_FILM_REGEX):', [pathlib.Path(r['path']).name for r in rtr[:8]])
for name, rows in [('PBC',pbc),('Raabin-train',rtr),('Raabin-testA',rte)]:
    print(name, {c: sum(r['cls']==c for r in rows) for c in CFG['classes']})
""")

md(r"""
## 4. Splits — by film, never by image

- **Raabin:** if `RAABIN_FILM_REGEX` recovers a film id, train, validation and in-domain test are split **by film**. Otherwise the official Raabin train/test split is used, and `split_type` in the metrics says so.
- **PBC** has no patient ids (cells of one smear can sit on both sides of a random split). It is therefore **only** used as a cross-dataset test set, or as extra training data when Raabin is the test.
""")
code(r"""
def film_of(r):
    if not RAABIN_FILM_REGEX: return None
    m = re.search(RAABIN_FILM_REGEX, pathlib.Path(r['path']).name)
    return m.group(1) if m else None

for r in rtr + rte: r['film'] = film_of(r)
have_films = bool(rtr) and all(r['film'] for r in rtr + rte)
rng = random.Random(CFG['seed'])
if have_films:
    films = sorted({r['film'] for r in rtr + rte}); rng.shuffle(films)
    n = len(films); n_test = max(1, round(n*0.2)); n_val = max(1, round(n*CFG['val_fraction_films']))
    test_f, val_f = set(films[:n_test]), set(films[n_test:n_test+n_val])
    pool = rtr + rte
    R_TRAIN = [r for r in pool if r['film'] not in test_f|val_f]
    R_VAL   = [r for r in pool if r['film'] in val_f]
    R_TEST  = [r for r in pool if r['film'] in test_f]
    SPLIT_TYPE = f'by film ({n} films: {n-n_test-n_val} train / {n_val} val / {n_test} test)'
else:
    # Official split; validation films unknown, so validation is a random 15% of Raabin-train (stated in the metrics).
    idx = list(range(len(rtr))); rng.shuffle(idx); k = int(len(idx)*CFG['val_fraction_films'])
    R_VAL = [rtr[i] for i in idx[:k]]; R_TRAIN = [rtr[i] for i in idx[k:]]; R_TEST = rte
    SPLIT_TYPE = 'official Raabin train/test (film ids not recovered; validation is an image-level split of train and may be optimistic)'
print('Split:', SPLIT_TYPE); print('train', len(R_TRAIN), 'val', len(R_VAL), 'test', len(R_TEST), 'PBC', len(pbc))
""")

md(r"""
## 5. Crops — framed exactly like the app

LabScan's detector finds the violet nucleus and draws a ring with radius **1.75 × the nucleus half-extent**. It then crops a square in which the ring diameter is **55%** of the side, keeping red-cell context around it.

The same rule is applied to every training image here, so the model sees in training what it will see in production. Areas outside the image are filled with the image's mean colour, as the app does.

Note: Raabin "cropped" cells are tight around the cell, so they carry less red-cell context than a live field. That is one reason the lab fine-tuning in section 9 matters.
""")
code(r"""
def otsu(hist):
    total = hist.sum(); levels = np.arange(len(hist)); sum_all = (levels*hist).sum()
    wB = np.cumsum(hist); sB = np.cumsum(levels*hist); wF = total - wB
    with np.errstate(divide='ignore', invalid='ignore'):
        between = wB*wF*((sB/np.maximum(wB,1)) - ((sum_all-sB)/np.maximum(wF,1)))**2
    return int(np.nanargmax(between))

def nucleus_ring(img):
    # Python port of the app's detector (violet excess + darkness, two-stage Otsu), for one centred cell.
    a = np.asarray(img.convert('RGB')).astype(np.float32); R,G,B = a[...,0],a[...,1],a[...,2]
    L = R*.299+G*.587+B*.114
    s = np.clip((R+B)/2 - G + (255-L)*.5, 0, 255).astype(np.uint8)
    h = np.bincount(s.ravel(), minlength=256); t1 = otsu(h)
    h2 = h.copy(); h2[:t1+1] = 0
    t = max((otsu(h2) if h2.sum() else t1+40) - 12, t1+18)
    lab, n = ndi.label(s > t)
    H, W = s.shape
    if n == 0: return W/2, H/2, 0.4*min(H, W)
    sizes = ndi.sum(np.ones_like(s), lab, range(1, n+1))
    cy, cx = H/2, W/2
    # keep components near the image centre (the labelled cell), which merges the lobes of one nucleus
    keep = []
    for i, (yy, xx) in enumerate(ndi.center_of_mass(np.ones_like(s), lab, range(1, n+1))):
        if sizes[i] >= max(20, 0.002*H*W) and math.hypot(yy-cy, xx-cx) < 0.35*min(H, W): keep.append(i+1)
    if not keep: keep = [int(np.argmax(sizes))+1]
    ys, xs = np.nonzero(np.isin(lab, keep))
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    r = CFG['ring_factor'] * max(x1-x0, y1-y0) / 2
    return (x0+x1)/2, (y0+y1)/2, float(np.clip(r, 0.12*min(H, W), 0.6*min(H, W)))

def frame(img, cx, cy, r, size=None):
    size = size or CFG['img_size']; side = 2*r/CFG['cell_fraction']
    a = np.asarray(img.convert('RGB')); mean = tuple(int(v) for v in a.reshape(-1,3).mean(0))
    canvas = Image.new('RGB', (int(round(side)),)*2, mean)
    canvas.paste(img.convert('RGB'), (int(round(side/2 - cx)), int(round(side/2 - cy))))
    return canvas.resize((size, size), Image.BICUBIC)

# Cache the ring per image once (a few minutes for ~40k images)
RING_CACHE = WORK/'rings.json'
rings = json.loads(RING_CACHE.read_text()) if RING_CACHE.exists() else {}
todo = [r for r in pbc + R_TRAIN + R_VAL + R_TEST if r['path'] not in rings]
for i, r in enumerate(todo):
    with Image.open(r['path']) as im: rings[r['path']] = nucleus_ring(im)
    if i % 5000 == 0: print(i, '/', len(todo))
RING_CACHE.write_text(json.dumps(rings))
print('rings cached:', len(rings))
""")
code(r"""
MEAN, STD = [0.485,0.456,0.406], [0.229,0.224,0.225]
class Cells(torch.utils.data.Dataset):
    def __init__(self, rows, train):
        self.rows, self.train = rows, train
        # stain / white-balance / focus variation stands in for other labs' microscopes and cameras
        self.aug = T.Compose([T.RandomHorizontalFlip(), T.RandomVerticalFlip(),
                              T.RandomApply([T.RandomRotation(180, fill=0)], p=0.5),
                              T.ColorJitter(0.35, 0.35, 0.35, 0.06),
                              T.RandomApply([T.GaussianBlur(5, (0.1, 1.6))], p=0.3)])
        self.norm = T.Compose([T.ToTensor(), T.Normalize(MEAN, STD)])
    def __len__(self): return len(self.rows)
    def __getitem__(self, i):
        r = self.rows[i]; cx, cy, rad = rings[r['path']]
        if self.train: rad *= random.uniform(0.88, 1.14); cx += random.uniform(-.06,.06)*rad; cy += random.uniform(-.06,.06)*rad
        with Image.open(r['path']) as im: x = frame(im, cx, cy, rad)
        if self.train: x = self.aug(x)
        return self.norm(x), r['y']

def loader(rows, train):
    ds = Cells(rows, train)
    if train:
        counts = np.bincount([r['y'] for r in rows], minlength=5).astype(float)
        w = (1/np.maximum(counts,1))**CFG['class_weight_power']; sw = [w[r['y']] for r in rows]
        sampler = torch.utils.data.WeightedRandomSampler(sw, num_samples=len(rows), replacement=True)
        return torch.utils.data.DataLoader(ds, CFG['batch'], sampler=sampler, num_workers=2, pin_memory=True, drop_last=True)
    return torch.utils.data.DataLoader(ds, CFG['batch'], shuffle=False, num_workers=2, pin_memory=True)
""")

md(r"""
## 6. Training and the cross-dataset table (the headline)

| Experiment | Train on | Test on | What it tells you |
|---|---|---|---|
| A | Raabin train | Raabin held-out films | In-domain (optimistic) |
| **B** | **PBC** | **Raabin test** | **Cross-dataset: other hospital, other scanner** |
| **C** | **Raabin train** | **PBC (all)** | **Cross-dataset, the reverse** |
| D (shipped) | PBC + Raabin train | Raabin held-out films | The model exported to LabScan |

Read **B and C** before quoting any number. The camera in a Laghouat lab is a cross-dataset case.
""")
code(r"""
def make_model():
    m = torchvision.models.mobilenet_v3_small(weights=torchvision.models.MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, 5)
    return m.to(DEV)

@torch.no_grad()
def predict(model, rows):
    model.eval(); L, Y = [], []
    for x, y in loader(rows, False):
        with torch.autocast(DEV, enabled=DEV=='cuda'): L.append(model(x.to(DEV)).float().cpu())
        Y.append(y)
    return torch.cat(L), torch.cat(Y)

def report(logits, y, name):
    p = logits.argmax(1).numpy(); yt = y.numpy()
    pr, rc, f1, sup = precision_recall_fscore_support(yt, p, labels=range(5), zero_division=0)
    return dict(name=name, n=int(len(yt)), macro_f1=float(f1_score(yt, p, average='macro')),
                balanced_acc=float(balanced_accuracy_score(yt, p)),
                per_class={c: dict(precision=float(pr[i]), recall=float(rc[i]), f1=float(f1[i]), support=int(sup[i])) for i, c in enumerate(CFG['classes'])},
                confusion=confusion_matrix(yt, p, labels=range(5)).tolist())

def train(train_rows, val_rows, tag):
    model = make_model(); dl = loader(train_rows, True)
    counts = np.bincount([r['y'] for r in train_rows], minlength=5).astype(float)
    cw = torch.tensor((counts.sum()/np.maximum(counts,1))**CFG['class_weight_power'], dtype=torch.float32, device=DEV); cw /= cw.mean()
    crit = nn.CrossEntropyLoss(weight=cw, label_smoothing=CFG['label_smoothing'])
    opt = torch.optim.AdamW(model.parameters(), lr=CFG['lr'], weight_decay=CFG['weight_decay'])
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, CFG['lr'], total_steps=CFG['epochs']*len(dl))
    scaler = torch.cuda.amp.GradScaler(enabled=DEV=='cuda'); best, best_state = -1, None
    for ep in range(CFG['epochs']):
        model.train(); t0 = time.time()
        for x, y in dl:
            opt.zero_grad(set_to_none=True)
            with torch.autocast(DEV, enabled=DEV=='cuda'): loss = crit(model(x.to(DEV)), y.to(DEV))
            scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sched.step()
        if val_rows:
            lv, yv = predict(model, val_rows); f = f1_score(yv, lv.argmax(1), average='macro')
            if f > best: best, best_state = f, {k: v.detach().clone() for k, v in model.state_dict().items()}
            print(f'[{tag}] epoch {ep+1}/{CFG["epochs"]} val macro-F1 {f:.3f} ({time.time()-t0:.0f}s)')
    if best_state: model.load_state_dict(best_state)
    return model

RESULTS = {}
if R_TEST:
    mA = train(R_TRAIN, R_VAL, 'A'); RESULTS['A_raabin_in_domain'] = report(*predict(mA, R_TEST), 'A: Raabin train -> Raabin held-out')
if pbc and (R_TEST or rtr):
    target = R_TEST or rtr
    mB = train(pbc, [], 'B');        RESULTS['B_pbc_to_raabin'] = report(*predict(mB, target), 'B: PBC -> Raabin')
if pbc:
    mC = train(R_TRAIN, R_VAL, 'C') if not R_TEST else mA
    RESULTS['C_raabin_to_pbc'] = report(*predict(mC, pbc), 'C: Raabin -> PBC')

def table(results):
    hdr = f"{'experiment':38} {'n':>6} {'macroF1':>8} {'balAcc':>7} " + ' '.join(f"{c[:5]+'.R':>8}" for c in CFG['classes']) + f" {'baso P':>7}"
    print(hdr); print('-'*len(hdr))
    for r in results.values():
        pc = r['per_class']
        print(f"{r['name']:38} {r['n']:>6} {r['macro_f1']:>8.3f} {r['balanced_acc']:>7.3f} " + ' '.join(f"{pc[c]['recall']:>8.3f}" for c in CFG['classes']) + f" {pc['basophil']['precision']:>7.3f}")
print('Split:', SPLIT_TYPE); table(RESULTS)
""")

md(r"""
## 7. Shipped model (D), calibration and per-class floors

Temperature scaling is fitted on the **validation films**. The test set is never used for it. Expected calibration error (ECE) is printed before and after, with a reliability curve.

Each class then gets its own floor: the lowest confidence at which validation precision reaches the target in `CFG`. If the target is unreachable for a class (likely for basophils), its floor is set to 1.01. That means the model **never** suggests that class: in LabScan it shows «0 Indéterminée» and the technician decides.
""")
code(r"""
import matplotlib.pyplot as plt
D_train = R_TRAIN + pbc
mD = train(D_train, R_VAL, 'D')
lv, yv = predict(mD, R_VAL); lt, yt = (predict(mD, R_TEST) if R_TEST else (None, None))

def ece(logits, y, Tm=1.0, bins=15):
    p = F.softmax(logits/Tm, 1); conf, pred = p.max(1); acc = (pred == y).float(); e = 0.0; xs, ys = [], []
    for lo in np.linspace(0, 1, bins, endpoint=False):
        m = (conf > lo) & (conf <= lo+1/bins)
        if m.any(): e += m.float().mean()*abs(acc[m].mean()-conf[m].mean()); xs.append(conf[m].mean().item()); ys.append(acc[m].mean().item())
    return float(e), xs, ys

logT = torch.zeros(1, requires_grad=True); opt = torch.optim.LBFGS([logT], lr=0.05, max_iter=200)
def closure():
    opt.zero_grad(); l = F.cross_entropy(lv/logT.exp(), yv); l.backward(); return l
opt.step(closure); TEMP = float(logT.exp())
e0, x0, y0 = ece(lv, yv); e1, x1, y1 = ece(lv, yv, TEMP)
print(f'temperature {TEMP:.3f} | val ECE before {e0:.3f} -> after {e1:.3f}')
plt.figure(figsize=(4,4)); plt.plot([0,1],[0,1],'k:'); plt.plot(x0,y0,'o-',label='raw'); plt.plot(x1,y1,'o-',label=f'T={TEMP:.2f}')
plt.xlabel('confidence'); plt.ylabel('accuracy'); plt.legend(); plt.title('Reliability (validation films)'); plt.savefig(WORK/'reliability.png', dpi=120, bbox_inches='tight'); plt.show()

pv = F.softmax(lv/TEMP, 1); conf, pred = pv.max(1); FLOORS = {}
for i, c in enumerate(CFG['classes']):
    m = pred == i; tgt = CFG['floor_target_precision'][c]; FLOORS[c] = 1.01
    for thr in np.linspace(0.3, 0.995, 140):
        sel = m & (conf >= thr)
        if sel.sum() >= 20 and (yv[sel] == i).float().mean() >= tgt: FLOORS[c] = float(round(thr, 3)); break
print('per-class floors:', FLOORS, '(1.01 = never suggested)')

if R_TEST:
    RESULTS['D_shipped_on_raabin_test'] = report(lt, yt, 'D: PBC+Raabin -> Raabin held-out')
    pt = F.softmax(lt/TEMP, 1); ct, pr_ = pt.max(1)
    ok = torch.tensor([ct[j] >= FLOORS[CFG['classes'][pr_[j]]] for j in range(len(ct))])
    COVERAGE = float(ok.float().mean()); SEL_ACC = float((pr_[ok] == yt[ok]).float().mean()) if ok.any() else float('nan')
    print(f'test coverage (suggested, not abstained) {COVERAGE:.3f} | accuracy on suggested cells {SEL_ACC:.3f}')
    RESULTS['D_shipped_on_raabin_test'].update(coverage=COVERAGE, accuracy_on_suggested=SEL_ACC, ece_test=ece(lt, yt, TEMP)[0])
print('Split:', SPLIT_TYPE); table(RESULTS)
""")

md(r"""
## 8. Export `wbc.onnx` + `wbc.json` (stamped) and download

`wbc.json` carries everything the app needs, so the app and the notebook can't drift:
- class order, input size and normalisation,
- the crop rule,
- temperature and per-class floors,
- model **id** and **sha256** (the app refuses a mismatched pair),
- the full metrics table, config and data provenance.

LabScan records the model id on every suggested cell.
""")
code(r"""
mD.eval().cpu(); S = CFG['img_size']
onnx_path = WORK/'wbc.onnx'
torch.onnx.export(mD, torch.randn(1,3,S,S), onnx_path, input_names=['input'], output_names=['logits'],
                  dynamic_axes={'input':{0:'N'}, 'logits':{0:'N'}}, opset_version=17)
import onnxruntime as ort
x = torch.randn(4,3,S,S); ref = mD(x).detach().numpy(); got = ort.InferenceSession(str(onnx_path)).run(None, {'input': x.numpy()})[0]
print('ONNX vs torch max abs diff:', float(np.abs(ref-got).max())); assert np.abs(ref-got).max() < 1e-3
sha = hashlib.sha256(onnx_path.read_bytes()).hexdigest()
today = datetime.date.today().strftime('%Y%m%d'); MODEL_ID = f'wbc-mnv3s-{today}-{sha[:8]}'
meta = dict(id=MODEL_ID, stub=False, sha256=sha, task='wbc-5class', classes=CFG['classes'],
            input=dict(name='input', size=S, layout='NCHW', color='RGB', mean=MEAN, std=STD), output=dict(name='logits'),
            crop=dict(mode='cell_fraction', cell_fraction=CFG['cell_fraction'], ring_factor=CFG['ring_factor'],
                      note='square crop centred on the detected cell; ring radius = ring_factor x nucleus half-extent; ring diameter = cell_fraction of the side; outside filled with the image mean colour'),
            temperature=TEMP, thresholds=FLOORS,
            metrics=dict(split_type=SPLIT_TYPE, results=RESULTS, ece_val_before=e0, ece_val_after=e1),
            config=CFG, data=dict(train=['PBC (all)', 'Raabin-WBC train films'], test='Raabin-WBC held-out films',
                                  licences='PBC: CC BY 4.0 per UPC record (attribution); Raabin-WBC: no explicit licence found, written permission needed for commercial use'),
            trained=datetime.datetime.utcnow().isoformat()+'Z', framework=f'torch {torch.__version__}',
            note='Counting assistance, not a diagnostic device. Suggestions are validated by the technician.')
(WORK/'wbc.json').write_text(json.dumps(meta, indent=1))
(WORK/'metrics.json').write_text(json.dumps(meta['metrics'], indent=1)); (WORK/'config.json').write_text(json.dumps(CFG, indent=1))
bundle = WORK/f'labscan_model_{MODEL_ID}.zip'
with zipfile.ZipFile(bundle, 'w') as z:
    for f in ['wbc.onnx','wbc.json','metrics.json','config.json','reliability.png']: z.write(WORK/f, f)
print(MODEL_ID, sha); from google.colab import files; files.download(str(bundle))
""")

md(r"""
**Install in LabScan:** Analyze → WBC differential → *Classifier* → **Install model…**. Select `wbc.onnx` and `wbc.json` together.

The app checks the sha256 and refuses a mismatched pair. Suggestions then appear on each detected cell as «suggestion · à valider». The technician's key still decides, and every accept or override is logged with the model id.
""")

md(r"""
## 9. Lab fine-tuning (phase 2, only with the lab's written consent)

This reads a **LabScan training export**: `manifest.json` plus full-resolution field images, with each cell labelled by the technician's key.

Crops use the detector's ring when the cell matches a candidate. Otherwise they use a 6 µm radius derived from the field's calibration. "Can't tell" cells are left out of the 5-class training.

Fine-tune from model D with a low learning rate, keep **whole fields and whole sessions** on one side of the split, and re-run sections 6–8. A model is better only if the lab-held-out table says so.
""")
code(r"""
def load_labscan_export(zip_path, out_dir=WORK/'labscan_crops'):
    out_dir = pathlib.Path(out_dir); out_dir.mkdir(exist_ok=True); rows = []
    with zipfile.ZipFile(zip_path) as z:
        man = json.loads(z.read('manifest.json'))
        assert man.get('consent') is True, 'Export has no recorded lab consent; do not use it.'
        print('lab:', man.get('lab'), '| consent ref:', man.get('consentRef'), '| fields:', len(man['fields']))
        for f in man['fields']:
            with Image.open(io.BytesIO(z.read(f['imageFullRes']))) as im:
                im = im.convert('RGB')
                for k, p in enumerate(f['points']):
                    if p['cls'] not in CFG['classes']: continue
                    cand = min(f.get('candidates') or [], key=lambda c: math.hypot(c['x']-p['x'], c['y']-p['y']), default=None)
                    r = cand['r'] if cand and math.hypot(cand['x']-p['x'], cand['y']-p['y']) < cand['r']*0.6 else (6/f['cal'] if f.get('cal') else 80)
                    crop = frame(im, p['x'], p['y'], r); fn = out_dir/f"{f['fieldId']}_{k}.png"; crop.save(fn)
                    rows.append(dict(path=str(fn), cls=p['cls'], y=CFG['classes'].index(p['cls']), source='lab', film=f['sessionId'], field=f['fieldId'],
                                     pred=(p.get('pred') or {}).get('cls')))
    print({c: sum(r['cls']==c for r in rows) for c in CFG['classes']})
    acc = [r for r in rows if r['pred'] and r['pred'] != 'cant_tell']
    if acc: print(f'acceptance of the previous model on this export: {sum(r["pred"]==r["cls"] for r in acc)}/{len(acc)}')
    return rows

if LABSCAN_EXPORT:
    LAB = load_labscan_export(LABSCAN_EXPORT)
    for r in LAB: rings[r['path']] = (CFG['img_size']/2,)*2 + (CFG['img_size']*CFG['cell_fraction']/2,)   # already framed
""")

nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
      "language_info": {"name": "python"}, "accelerator": "GPU", "colab": {"provenance": []}}, "cells": cells}
for c in nb["cells"]:
    src = c["source"]; c["source"] = [l + "\n" for l in src.split("\n")[:-1]] + [src.split("\n")[-1]]
out = pathlib.Path(__file__).with_name('wbc_classifier.ipynb'); out.write_text(json.dumps(nb, indent=1))
print('wrote', out, len(cells), 'cells')
