# Few-Shot Melanoma Classification with GPT-4/5

A pilot study evaluating zero-shot and k-shot (1/3/5/7-shot) visual classification of dermoscopy images as **Melanoma** or **Benign** using GPT-4.1 and GPT-5 via the OpenAI Vision API.

Dataset: [MIDAS (Multimodal Image Dataset for AI-based Skin Cancer)](https://doi.org/10.1038/s41597-023-02002-8) — 100-image balanced sample drawn from the full release.

---

## Research Question

Can multimodal LLMs perform competitive melanoma/benign binary classification from dermoscopy images using only in-context examples, without any fine-tuning?

---

## Pipeline Overview

```
MIDAS release Excel + raw images
        │
        ▼
create_midas_sampled_metadata.py   # match record IDs → filenames → CSV
        │
        ▼
midas_sample.py                    # stratified 100-image sample
midas_group_images.py              # organize by class
copy_orignals.py / midas_dscopy*.py # copy raw originals
        │
        ▼
image_cropper_tool.py              # manual/interactive crop tool
midas_lesion_crop.py               # automated lesion crop
midas_resize.py                    # resize to standard dims
midas_resampling.py / resampling_test.py  # class resampling
rename_files.py                    # standardize filenames
        │
        ▼
midas100_kshot.py                  # k-shot GPT inference + metrics
```

---

## Scripts

| Script | Purpose |
|--------|---------|
| `create_midas_sampled_metadata.py` | Matches MIDAS Excel records to sampled image files; outputs `midas100_metadata.csv` |
| `midas_sample.py` | Stratified sampling from full MIDAS dataset |
| `midas_group_images.py` | Organizes images into `malignant/` and `benign/` subdirs |
| `copy_orignals.py` | Copies original (pre-crop) images to target directory |
| `midas_dscopy.py` / `midas_dscopy_select.py` | Selective dataset copy utilities |
| `image_cropper_tool.py` | Interactive manual crop tool (PIL-based) |
| `midas_lesion_crop.py` | Automated lesion-region crop |
| `midas_resize.py` | Resizes images to uniform dimensions |
| `midas_resampling.py` / `resampling_test.py` | Class-balance resampling |
| `rename_files.py` | Renames files to `__{record_id}__{filename}` convention |
| `midas100_kshot.py` | **Main inference script** — zero-shot and k-shot GPT classification |

---

## Inference Script: `midas100_kshot.py`

**Modes:** zero-shot (`--shot 0`) and k-shot (`--shot 1|3|5|7`)

**Prompt strategy:**
- Chain-of-thought: compare query to each reference → predict label → structured JSON output
- System prompt uses hypothetical framing to bypass refusals
- Output schema: `{"thoughts": "...", "answer": "Melanoma" | "Benign"}`
- Balanced few-shot pool: equal Melanoma/Benign examples drawn per run

**Models supported:** `gpt-4.1-2025-04-14`, `gpt-5-mini`, `gpt-5`

**Usage:**
```bash
export OPENAI_API_KEY=sk-...

python midas100_kshot.py \
  --shot 3 \
  --run 1 \
  --model gpt-4.1-2025-04-14
```

**Output:** Per-image JSON results saved to:
```
/mnt/d/Naved/Outputs/midas100_kshots/midas100_run{run}_{shot}shot_{model}.txt
```

**Metrics reported:** Accuracy, Sensitivity (Melanoma recall), Specificity

---

## Data

**Source:** [MIDAS dataset](https://doi.org/10.1038/s41597-023-02002-8) — release Excel + raw dermoscopy images

**Expected directory structure:**
```
/mnt/d/Naved/Data/MRA-MIDAS/
├── midasmultimodalimagedatasetforaibasedskincancer/
│   └── release_midas.xlsx
├── sample_original_manual_crop/     # raw cropped originals
└── sampled_resized/
    ├── malignant/                   # melanoma images
    └── benign/                      # benign images
```

> Dataset files are not included in this repository. Access MIDAS via the [official release](https://doi.org/10.1038/s41597-023-02002-8).

---

## Requirements

```bash
pip install openai pillow numpy scikit-learn pandas openpyxl
```

Python ≥ 3.9. No GPU required (API-based inference).

---

## Citation

If you use this pipeline, please cite the MIDAS dataset:

> Cassidy B, et al. *The MIDAS dataset: multimodal image data for AI-based skin cancer*. Scientific Data, 2023. https://doi.org/10.1038/s41597-023-02002-8

---

## Author

[Mohammad Iqbal Nouyed (Naved)](https://github.com/iqbalnaved)  
Independent Researcher, West Virginia University — Department of Microbiology, Immunology and Cell Biology
