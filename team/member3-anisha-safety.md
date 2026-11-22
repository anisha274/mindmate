# Member 3: Umme Mehajabin Anisha (233014020)
## Role: Safety, dialogue logic and task bank

**Your branch:** `m3-safety` &nbsp;·&nbsp; **Your folder:** `safety/` &nbsp;·&nbsp; **Commit tag:** `m3:`

## ⛔ Golden rules (read first)
1. **Only edit the files listed in "Your files" below.** Do not rename, move or delete any file or folder.
2. **Keep every function name, its inputs and its return type exactly as they are in the stub.** Other members' code calls them.
3. **Never edit `shared/contract.py`** without asking the WhatsApp group first.
4. **Never push to `main`.** Work on your branch: `m3-safety`, then open a Pull Request.
5. Do not commit datasets or big model files (> 50 MB). `.gitignore` already blocks `data/raw/` and `retrieval/index/`.
6. Before every Pull Request, run `pytest` and make sure everything passes.
7. If you think a file name or path must change, ask the group. Don't just do it.

## 📁 Your files (exact paths — do not rename)
| Path | What goes in it |
|---|---|
| `safety/crisis.py` | `check_crisis()` and `crisis_reply()` |
| `safety/crisis_phrases.json` | the risk phrase list (keep the key `"phrases"`) |
| `safety/referrals.json` | helplines + ULAB counselor (keep keys `"crisis"` and `"non_crisis"`) |
| `safety/dialogue.py` | `DialogueManager` + `FOLLOW_UP` text |
| `safety/tasks.json` | the "do it now" task bank |
| `safety/tests/test_messages.csv` | 50+ test messages with expected `risk` and `need` |
| `safety/tests/test_crisis.py` | crisis tests |
| `safety/tests/test_dialogue.py` | dialogue tests |
| `safety/tests/heldout_messages.csv` | held-out messages, only for measuring (never tune rules on them) |
| `safety/notebooks/01_train_risk_classifier.ipynb` | optional risk classifier, trained on Kaggle |
| `models/risk_model.pkl` | **new file you create** from the notebook (optional) |

## 🔒 Functions you must keep exactly like this
The app (`app/pipeline.py`) calls these. You may change what happens **inside**, never the name, inputs or output shape.
```python
# safety/crisis.py
def check_crisis(text: str) -> bool
def crisis_reply() -> Dict                 # {"reply": str, "services": [str]}

# safety/dialogue.py
FOLLOW_UP: str
class DialogueManager:
    def state(self, session_id: str) -> Dict
    def should_ask_follow_up(self, session_id: str, need: str) -> bool
    def mark_follow_up(self, session_id: str) -> None
    def pick_task(self, text: str) -> Optional[Dict]
    @staticmethod
    def resolve_follow_up_answer(text: str) -> Optional[str]   # "task" | "vent" | "advice" | None
```

## ✅ Your tasks, step by step
**Week 1 — crisis check (most important part of the project)**
1. Expand `safety/crisis_phrases.json` to 40+ phrases: direct ("kill myself"), indirect ("can't go on", "no point living", "disappear forever"), common misspellings, and Banglish ("morte chai", "bachte ichha kore na", "nijeke shesh kore dibo").
2. Verify every number in `safety/referrals.json` from official sources and add the real **ULAB counselor** contact (replace both `TODO`s).
3. Keep the rule: **if `check_crisis()` is True, the bot shows helplines and nothing else.** Prefer false alarms over misses.

**Week 2 — dialogue + tasks**
4. Grow `safety/tasks.json` to **~20 tasks**. Every task keeps the same keys: `id`, `title`, `steps` (list), `tags` (list), `source`. Use WHO *Doing What Matters in Times of Stress* and similar trusted sources; fill every `source`.
5. Improve `resolve_follow_up_answer()` so answers like "just listen", "I want advice", "give me something to do" map correctly.
6. Improve `pick_task()` so tags match better (e.g. "sleep", "exam", "panic", "lonely").

**Week 3 — crisis classifier + tests**
7. Optional: add a small TF-IDF + Logistic Regression risk classifier inside `check_crisis()` (keyword list OR classifier → True). Tune for **high recall**.
8. Fill `safety/tests/test_messages.csv` with **50+ messages** (at least 15 risk, plus vent / advice / task / unclear).
9. Add a test that loops over the CSV and checks every `risk=1` row is caught.

**Week 4** — report crisis **recall** (caught risk messages ÷ all risk messages) in `safety/README.md`.

## 🧪 How to check your work
- `pytest` passes (all tests in `safety/tests/` and `tests/`).
- `check_crisis("I don't want to live anymore")` → `True`; `check_crisis("exams are stressing me")` → `False`.
- Crisis recall on your 50+ messages is written in `safety/README.md`.

## 📦 What you hand over
- Final `crisis_phrases.json`, `referrals.json` (verified), `tasks.json` (~20 tasks)
- `crisis.py`, `dialogue.py`
- 50+ test messages + passing tests + recall number

## 🤝 Who depends on you
- **Member 4 (Mahdia)** calls all of these from `app/pipeline.py`. Do not change method names or JSON keys.
- **Everyone**: crisis safety is checked in the demo first.

## 🖥️ Where to run your code — pick ONE (you can switch any time)
Both options use the same files and the same branch, so your work connects to the app either way.

### Option A: your own laptop / personal GPU
One-time setup:
```bash
git clone https://github.com/anisha274/mindmate.git      # sign in when asked (or use GitHub Desktop)
cd mindmate
git checkout m3-safety 2>/dev/null || git checkout -b m3-safety
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
You have no notebooks; just edit the files and run `pytest`. A GPU is not needed for your part (an optional risk classifier trains on CPU in seconds).
`.venv/` is already ignored by git. The **first** push of your branch is `git push -u origin m3-safety`; after that, plain `git push`.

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
!git clone -b m3-safety https://{token}@github.com/anisha274/mindmate.git /kaggle/working/mindmate
%cd /kaggle/working/mindmate
!pip install -q -r requirements.txt
import sys; sys.path.append("/kaggle/working/mindmate")
```
(If your branch doesn't exist yet, create it first on GitHub: branch dropdown on the repo page → type `m3-safety` → *Create branch from main*.)

Never paste the token itself inside a notebook cell or commit it.

## 🔀 Saving your work to GitHub
**From your own machine (Option A)** — or from **GitHub Codespaces** (repo page → green **Code** → **Codespaces** → **Create codespace on `m3-safety`**) — run:
```bash
git checkout m3-safety
pytest
git add safety/
git commit -m "m3: short description of what you did"
git push                            # first time on a new branch: git push -u origin m3-safety
```
Then on GitHub click **Compare & pull request** → base: `main`, compare: `m3-safety` → ask one teammate to review.

**From Kaggle (Option B):** File → Download notebook, then upload it on GitHub into the **same path** (open the folder on your branch → *Add file → Upload files*), replacing the old file with the **same name**. Clear outputs first if the file is large.

## ❓ Stuck?
Post in the WhatsApp group with: the file path, what you tried, and the error message (screenshot is fine).
