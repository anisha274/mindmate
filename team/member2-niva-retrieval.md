# Member 2: Nusrat Ahmed Niva (233014217)
## Role: Retrieval engine (find the best counselor answer)

**Your branch:** `m2-retrieval` &nbsp;·&nbsp; **Your folder:** `retrieval/` &nbsp;·&nbsp; **Commit tag:** `m2:`

## ⛔ Golden rules (read first)
1. **Only edit the files listed in "Your files" below.** Do not rename, move or delete any file or folder.
2. **Keep every function name, its inputs and its return type exactly as they are in the stub.** Other members' code calls them.
3. **Never edit `shared/contract.py`** without asking the WhatsApp group first.
4. **Never push to `main`.** Work on your branch: `m2-retrieval`, then open a Pull Request.
5. Do not commit datasets or big model files (> 50 MB). `.gitignore` already blocks `data/raw/` and `retrieval/index/`.
6. Before every Pull Request, run `pytest` and make sure everything passes.
7. If you think a file name or path must change, ask the group. Don't just do it.

## 📁 Your files (exact paths — do not rename)
| Path | What goes in it |
|---|---|
| `retrieval/notebooks/01_build_corpus.ipynb` | merge MentalChat16K + Amod into one corpus |
| `retrieval/notebooks/02_build_index_and_eval.ipynb` | build the Whoosh index, cosine re-ranking, top-k evaluation |
| `retrieval/notebooks/03_embedding_rerank_gpu.ipynb` | **optional, GPU**: MiniLM sentence-embedding re-ranking |
| `retrieval/src/build_corpus.py` | `build_corpus()` |
| `retrieval/src/index.py` | `build_index()` and `search()` (Whoosh) |
| `retrieval/src/adapt_reply.py` | `adapt_reply()` — shorten a long answer into a chat reply |
| `retrieval/src/retrieve.py` | `retrieve()` used by the app |
| `retrieval/corpus.csv` | **new file you create** (keep < 50 MB) |
| `retrieval/index/` | Whoosh index files (ignored by git — rebuilt from `corpus.csv`) |
| `models/tfidf_retrieval.pkl` | **new file you create** (optional): fitted TF-IDF vectorizer |

## 🔒 Functions you must keep exactly like this
The app (`app/pipeline.py`) calls these. You may change what happens **inside**, never the name, inputs or output shape.
```python
# retrieval/src/retrieve.py
def retrieve(text: str, need: str = "advice") -> Dict:
    # returns {"reply": str, "score": float, "source_id": str}

# retrieval/src/index.py
def build_index(corpus_csv: str) -> None
def search(query: str, k: int = 20)        # list of dicts: id, question, answer

# retrieval/src/adapt_reply.py
def adapt_reply(answer: str, max_sentences: int = 3) -> str

# retrieval/src/build_corpus.py
def build_corpus() -> pd.DataFrame          # columns: id, question, answer, source
```

## ✅ Your tasks, step by step
**Week 1 — corpus**
1. Set up your GPU machine (Option A below) or Kaggle (Option B). Use Member 1's loaders: `from data.src.load_datasets import load_mentalchat16k, load_amod, clean_text`.
   (If they're not ready yet, load the two datasets directly with `datasets.load_dataset` and switch later.)
2. In `build_corpus()`: merge both, drop empty/duplicate rows, drop answers shorter than ~20 words, give each row an `id` like `mc_000123` / `am_000045`.
3. Save `retrieval/corpus.csv` (columns exactly: `id,question,answer,source`).

**Week 2 — search**
4. `build_index()`: Whoosh schema with `id` (ID, stored), `question` (TEXT, stored), `answer` (TEXT, stored); index into `retrieval/index/`.
5. `search(query, k=20)`: return the top 20 Whoosh hits as dicts.
6. In `retrieve()`: `search()` → re-rank the 20 candidates by **TF-IDF cosine similarity** between the user text and each `question` → take the best → `adapt_reply(best["answer"])`.
7. If nothing scores above a threshold (e.g. 0.1), return a gentle generic listening reply (keep the same dict shape).
8. `adapt_reply()`: keep 2–4 sentences, remove links and names like "Dr. Smith", keep it warm.

**Week 3 — evaluation**
9. Notebook 02: hold out 200 corpus questions, paraphrase or shorten them, and measure **top-1 / top-5 accuracy** (is the original answer retrieved?).
10. Optional notebook 03 (your GPU): re-rank with `sentence-transformers/all-MiniLM-L6-v2`; compare with TF-IDF in a small table.

## 🧪 How to check your work
- `pytest` passes.
- `from retrieval.src.retrieve import retrieve; retrieve("I can't sleep before exams")` returns a relevant 2–4 sentence reply with `score > 0`.
- Notebook 02 shows top-1 and top-5 accuracy.

## 📦 What you hand over
- `retrieval/corpus.csv` and working `retrieve()`
- Notebooks 01–02 (03 optional)
- Top-k results written in `retrieval/README.md`

## 🤝 Who depends on you
- You need **Member 1 (Ambia)**'s loaders (or load the data yourself for now).
- **Member 4 (Mahdia)** calls `retrieve()` from the app. It currently returns a placeholder reply, so the app works while you build.

## 📝 Note on the index
`retrieval/index/` is ignored by git. The app must rebuild it if missing — add this inside `retrieve()` (first call):
```python
from pathlib import Path
from retrieval.src.index import INDEX_DIR, build_index
if not any(INDEX_DIR.glob("*.toc")):
    build_index(str(Path(__file__).resolve().parents[1] / "corpus.csv"))
```

## 💻 Option A (recommended for you): run on your own GPU
You have a personal GPU, so you can skip Kaggle completely. One-time setup:
```bash
git clone https://github.com/anisha274/mindmate.git      # sign in when asked (or use GitHub Desktop)
cd mindmate
git checkout -b m2-retrieval        # first time only; later just: git checkout m2-retrieval
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install jupyter sentence-transformers
pip install torch --index-url https://download.pytorch.org/whl/cu121   # pick your CUDA version at pytorch.org
python -c "import torch; print(torch.cuda.is_available())"             # should print True
jupyter notebook                    # start it from the repo root
```
In each of your notebooks, **delete the Kaggle setup cell** and use this as the first cell instead:
```python
import sys, os
sys.path.append(os.path.abspath("../.."))   # notebooks live in retrieval/notebooks/, this points to the repo root
```
Rules stay the same: `.venv/` is already ignored by git; never commit `retrieval/index/` or big files.
Save your work with the git commands in "Saving your work to GitHub" below. The **first** push of your new branch is `git push -u origin m2-retrieval`; after that, plain `git push` works. You don't need Codespaces or the Kaggle upload steps.

## 🧪 Option B: running your notebooks on Kaggle
The repo is **private**, so Kaggle needs a token to clone it (one-time setup):
1. GitHub → your profile photo → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
   Repository access: *Only select repositories* → `anisha274/mindmate`. Permissions: **Contents: Read and write**. Copy the token.
2. Kaggle notebook → **Add-ons → Secrets → Add secret**. Label: `GITHUB_TOKEN`, value: the token. Tick it for this notebook.
3. Turn **Internet ON** (Settings panel on the right).
4. First cell of every notebook:
```python
from kaggle_secrets import UserSecretsClient
token = UserSecretsClient().get_secret("GITHUB_TOKEN")
!git clone -b m2-retrieval https://{token}@github.com/anisha274/mindmate.git /kaggle/working/mindmate
%cd /kaggle/working/mindmate
!pip install -q -r requirements.txt
import sys; sys.path.append("/kaggle/working/mindmate")
```
(If your branch doesn't exist yet, create it first on GitHub: branch dropdown on the repo page → type `m2-retrieval` → *Create branch from main*.)

Never paste the token inside a notebook cell or commit it.

## 🔀 Saving your work to GitHub
**On your own machine (Option A)** or **GitHub Codespaces** (repo page → green **Code** button → **Codespaces** → **Create codespace on `m2-retrieval`**), run in the terminal:
```bash
git checkout m2-retrieval
pytest
git add retrieval/
git commit -m "m2: short description of what you did"
git push
```
Then on GitHub, click **Compare & pull request** → base: `main`, compare: `m2-retrieval` → ask one teammate to review.

**Notebooks from Kaggle (Option B only):** File → Download notebook, then upload it on GitHub into the **same path** (open the folder on your branch → *Add file → Upload files*), replacing the old file with the **same name**.
Clear outputs first if the file is large (Kaggle: *Run → Clear all outputs* before downloading).

## ❓ Stuck?
Post in the WhatsApp group with: the file path, what you tried, and the error message (screenshot is fine).
