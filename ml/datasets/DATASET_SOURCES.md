# AgriMind Dataset Sources, Licenses & Distributions

All datasets are downloaded and processed **100% locally** under `ml/datasets/raw/` and `ml/datasets/processed/` (gitignored; never committed as binary/bulk blobs).

---

## 1. Crop Recommendation Dataset
- **Local File:** `ml/datasets/raw/crop_recommendation.csv`
- **Cleaned Output:** `ml/datasets/processed/crop_recommendation_clean.csv` (`SHA-256`: `7d492d9dfb66692bb3aaf9e7b66d1fc42f6fed8c9b6f5787df6587ec93a74f8e`)
- **Origin & Mirror:** Originally published as the *Crop Recommendation Dataset* (Atharva Ingle / Kaggle, Apache 2.0) and retrieved from the open GitHub mirror `https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/crop_recommendation.csv`.
- **Schema:** `N`, `P`, `K`, `temperature`, `humidity`, `ph`, `rainfall`, `label`
- **Validation Summary:**
  - Initial rows: `2,200` | Duplicates removed: `0` | Out-of-range removed: `0` | Clean rows: `2,200`
  - Distinct crop classes: `22` (`100` samples per class — perfectly balanced):
    `apple`, `banana`, `blackgram`, `chickpea`, `coconut`, `coffee`, `cotton`, `grapes`, `jute`, `kidneybeans`, `lentil`, `maize`, `mango`, `mothbeans`, `mungbean`, `muskmelon`, `orange`, `papaya`, `pigeonpeas`, `pomegranate`, `rice`, `watermelon`.

---

## 2. Plant Leaf Disease Image Dataset (PlantVillage Subset)
- **Local Directory:** `ml/datasets/raw/plant_disease/`
- **Source Repository:** `https://github.com/spMohanty/PlantVillage-Dataset` (`raw/color/`), Hughes & Salathé / Mohanty et al. (*Frontiers in Plant Science*, 2016).
- **License:** **CC0 1.0 Universal (Public Domain Dedication)**
- **Validation Summary (`ml/datasets/processed/disease_dataset_report.json`):**
  - Total valid RGB images: `16,228` (`0` corrupted, `0` below `64x64`)
  - Number of classes: `13` across 5 major crops (Apple, Corn/Maize, Potato, Squash, Tomato):

| Class Label | Valid Image Count |
|---|---:|
| `Apple___Apple_scab` | 630 |
| `Apple___healthy` | 1,645 |
| `Corn_(maize)___Common_rust_` | 1,192 |
| `Corn_(maize)___Northern_Leaf_Blight` | 985 |
| `Corn_(maize)___healthy` | 1,162 |
| `Potato___Early_blight` | 1,000 |
| `Potato___Late_blight` | 1,000 |
| `Potato___healthy` | 152 |
| `Squash___Powdery_mildew` | 1,835 |
| `Tomato___Bacterial_spot` | 2,127 |
| `Tomato___Early_blight` | 1,000 |
| `Tomato___Late_blight` | 1,909 |
| `Tomato___healthy` | 1,591 |
| **Total** | **16,228** |
