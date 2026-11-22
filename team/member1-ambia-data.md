# Member 1: Ambia Khatun Bindu (233014148)
## Role: Datasets + need classifier

**Your branch:** `m1-data` &nbsp;·&nbsp; **Your folder:** `data/` &nbsp;·&nbsp; **Commit tag:** `m1:`

## ⛔ Golden rules (read first)
1. **Only edit the files listed in "Your files" below.** Do not rename, move or delete any file or folder.
2. **Keep every function name, its inputs and its return type exactly as they are in the stub.** Other members' code calls them.
3. **Never edit `shared/contract.py`** without asking the WhatsApp group first.
4. **Never push to `main`.** Work on your branch: `m1-data`, then open a Pull Request.
5. Do not commit datasets or big model files (> 50 MB). `.gitignore` already blocks `data/raw/` and `retrieval/index/`.
6. Before every Pull Request, run `pytest` and make sure everything passes.
7. If you think a file name or path must change, ask the group. Don't just do it.

## 📁 Your files (exact paths — do not rename)
| Path | What goes in it |
|---|---|
| `data/notebooks/01_load_and_clean.ipynb` | load MentalChat16K, Amod, ESConv; clean; dedupe; save CSVs to `data/processed/` |
| `data/notebooks/02_build_need_labels.ipynb` | turn ESConv strategies into `vent` / `advice`; add your hand-labelled `task` examples |
| `data/notebooks/03_train_need_classifier.ipynb` | TF-IDF + Naive Bayes; accuracy, F1, confusion matrix; save the model |
| `data/notebooks/04_distilbert_gpu.ipynb` | **optional, GPU**: fine-tune DistilBERT and compare with Naive Bayes |
| `data/src/load_datasets.py` | the loader functions used by the notebooks (and by Member 2) |
| `data/src/labels.py` | `STRATEGY_TO_NEED` mapping (already filled — adjust only if needed) |
| `data/src/need_classifier.py` | `predict_need()` used by the app |
| `data/processed/task_examples.csv` | **new file you create**: hand-labelled messages, columns `text,label` (label = `task`) |
| `models/need_model.pkl` | **new file you create** from notebook 03 (sklearn Pipeline) |

## 🔒 Functions you must keep exactly like this
The app (`app/pipeline.py`) calls these. You may change what happens **inside**, never the name, inputs or output shape.
```python
# data/src/need_classifier.py
def predict_need(text: str) -> Tuple[str, float]:
    # returns ("vent" | "advice" | "task" | "unclear", confidence 0..1)

# data/src/load_datasets.py
def load_mentalchat16k() -> pd.DataFrame   # columns: question, answer, source
def load_amod() -> pd.DataFrame            # columns: question, answer, source
def load_esconv() -> pd.DataFrame          # columns: text, next_strategy, dialog_id
def clean_text(text: str) -> str
```

## ✅ Your tasks, step by step
**Week 1 — load the data**
1. Set up your machine or Kaggle (see *Where to run your code* below) and open `data/notebooks/01_load_and_clean.ipynb`.
2. Fill `load_mentalchat16k()` and `load_amod()` in `data/src/load_datasets.py` using `datasets.load_dataset(...)`:
   - `ShenLab/MentalChat16K`
   - `Amod/mental_health_counseling_conversations`
3. Fill `load_esconv()`: download `ESConv.json` from https://github.com/thu-coai/Emotional-Support-Conversation and make **one row per seeker message** with the strategy of the **next supporter reply** (`next_strategy`).
4. Use `clean_text()` on all text. Save to `data/processed/mentalchat.csv`, `amod.csv`, `esconv_turns.csv` (small files only; if a CSV is > 50 MB, save it as a Kaggle Dataset instead and write the link in `data/README.md`).

**Week 2 — labels and model**
5. In notebook 02, map `next_strategy` → need with `STRATEGY_TO_NEED` (drop `None`).
6. Write **200–300 `task` messages** yourself (e.g. "give me something to do", "what can I do right now", "I need a quick exercise") into `data/processed/task_examples.csv`.
7. In notebook 03: train/test split (80/20, `stratify`), `Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1,2), min_df=2)), ("nb", MultinomialNB())])`.
8. Report accuracy, macro-F1 and a confusion matrix plot (save the plot as `data/confusion_matrix.png` for the report).
9. Save with `joblib.dump(pipeline, "models/need_model.pkl")`. The classes must be exactly `advice`, `task`, `vent`.
10. Tune `CONFIDENCE_THRESHOLD` in `need_classifier.py` so unclear messages return `"unclear"`.

**Week 3–4 (optional, GPU — yours or Kaggle's)**
11. Notebook 04: fine-tune `distilbert-base-uncased` for 2–3 epochs and put a comparison table (NB vs DistilBERT) at the end. Do **not** commit the DistilBERT weights.

## 🧪 How to check your work
- `pytest` passes.
- In a notebook: `from data.src.need_classifier import predict_need; predict_need("something to do right now")` → `("task", 0.8...)`.
- Notebook 03 shows the confusion matrix and F1.

## 📦 What you hand over
- `models/need_model.pkl`
- Notebooks 01–03 (04 optional) with outputs cleared except the final metrics cell
- `data/processed/task_examples.csv`
- 3–4 lines of results in `data/README.md` (accuracy, F1, what got confused)

## 🤝 Who depends on you
- **Member 2 (Niva)** uses your `load_mentalchat16k()` and `load_amod()` — finish these first (Week 1).
- **Member 4 (Mahdia)** calls `predict_need()` from the app. Until your model exists it returns `"unclear"`, which is fine.

## 🖥️ Where to run your code — pick ONE (you can switch any time)
Both options use the same files and the same branch, so your work connects to the app either way.

### Option A: your own laptop / personal GPU
One-time setup:
```bash
git clone https://github.com/anisha274/mindmate.git      # sign in when asked (or use GitHub Desktop)
cd mindmate
git checkout m1-data 2>/dev/null || git checkout -b m1-data
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install jupyter transformers
pip install torch --index-url https://download.pytorch.org/whl/cu121   # match your CUDA version (pytorch.org)
python -c "import torch; print(torch.cuda.is_available())"         # should print True
jupyter notebook
```
In each notebook, **delete the Kaggle setup cell** and use this as the first cell instead (start Jupyter from the repo folder):
```python
import sys, os
sys.path.append(os.path.abspath("../.."))   # notebooks live in data/notebooks/; this points to the repo root
```
`.venv/` is already ignored by git. The **first** push of your branch is `git push -u origin m1-data`; after that, plain `git push`.

### Option B: Kaggle (free GPU, nothing to install)
The repo is **private**, so Kaggle needs a token to clone it (one-time setup):
1. GitHub → your profile photo → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   Repository access: *Only select repositories* → `anisha274/mindmate`. Permissions: **Contents: Read and write**. Copy the token.
2. Kaggle notebook → **Add-ons → Secrets → Add secret**. Label: `GITHUB_TOKEN`, value: the token. Tick it for this notebook.
3. Turn **Internet ON** (Settings panel on the right). Choose **GPU T4** only for GPU notebooks.
4. First cell of the notebook:
```python
from kaggle_secrets import UserSecretsClient
token = UserSecretsClient().get_secret("GITHUB_TOKEN")
!git clone -b m1-data https://{token}@github.com/anisha274/mindmate.git /kaggle/working/mindmate
%cd /kaggle/working/mindmate
!pip install -q -r requirements.txt
import sys; sys.path.append("/kaggle/working/mindmate")
```
(If your branch doesn't exist yet, create it first on GitHub: branch dropdown on the repo page → type `m1-data` → *Create branch from main*.)

Never paste the token itself inside a notebook cell or commit it.

## 🔀 Saving your work to GitHub
**From your own machine (Option A)** — or from **GitHub Codespaces** (repo page → green **Code** → **Codespaces** → **Create codespace on `m1-data`**) — run:
```bash
git checkout m1-data
pytest
git add data/
git commit -m "m1: short description of what you did"
git push                            # first time on a new branch: git push -u origin m1-data
```
Then on GitHub click **Compare & pull request** → base: `main`, compare: `m1-data` → ask one teammate to review.

**From Kaggle (Option B):** File → Download notebook, then upload it on GitHub into the **same path** (open the folder on your branch → *Add file → Upload files*), replacing the old file with the **same name**. Clear outputs first if the file is large.

## ❓ Stuck?
Post in the WhatsApp group with: the file path, what you tried, and the error message (screenshot is fine).
