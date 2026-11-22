# Member 4: Mahdia Hossain (233014123)
## Role: Web app (UI/UX), API and deployment

**Your branch:** `m4-app` &nbsp;·&nbsp; **Your folder:** `app/` &nbsp;·&nbsp; **Commit tag:** `m4:`

## ⛔ Golden rules (read first)
1. **Only edit the files listed in "Your files" below.** Do not rename, move or delete any file or folder.
2. **Keep every function name, its inputs and its return type exactly as they are in the stub.** Other members' code calls them.
3. **Never edit `shared/contract.py`** without asking the WhatsApp group first.
4. **Never push to `main`.** Work on your branch: `m4-app`, then open a Pull Request.
5. Do not commit datasets or big model files (> 50 MB). `.gitignore` already blocks `data/raw/` and `retrieval/index/`.
6. Before every Pull Request, run `pytest` and make sure everything passes.
7. If you think a file name or path must change, ask the group. Don't just do it.

## 📁 Your files (exact paths — do not rename)
| Path | What goes in it |
|---|---|
| `app/server.py` | FastAPI app: `GET /`, `GET /health`, `POST /chat` |
| `app/pipeline.py` | `handle_message()` — calls all modules in the agreed order |
| `app/static/index.html` | page layout |
| `app/static/style.css` | orb animation, chat bubbles, crisis banner |
| `app/static/app.js` | send message, show reply, voice output, mute |
| `app/Dockerfile` | Hugging Face Spaces build |
| `tests/test_pipeline.py` | end-to-end tests (add more, keep the existing two) |

## 🔒 Functions you must keep exactly like this
The app (`app/pipeline.py`) calls these. You may change what happens **inside**, never the name, inputs or output shape.
```python
# app/pipeline.py
def handle_message(session_id: str, text: str) -> ChatResponse

# app/server.py  (URLs must stay the same)
GET  /         -> index.html
GET  /health   -> {"status": "ok"}
POST /chat     body: {"session_id": str, "text": str}  ->  ChatResponse (see shared/contract.py)
```

## ✅ Your tasks, step by step
**Week 1 — run it and polish the UI**
1. Set up your own laptop/GPU (Option A below) or a **Codespace** on `m4-app`, then from the repo folder:
```bash
pip install -r requirements.txt
uvicorn app.server:app --reload --port 8000
```
   Open http://localhost:8000 (in Codespaces, click the "Open in browser" pop-up). The bot already works with placeholder replies.
2. Improve the UI in `app/static/` only:
   - orb states: `idle`, `thinking`, `speaking` (already in `style.css`; add `listening` if you add a mic)
   - typing effect for bot bubbles, auto-scroll, Enter to send
   - mute button keeps working; voice uses `speechSynthesis` (pick a calm English voice if available)
   - crisis banner (`#crisis`) stays visible until the user closes it
   - mobile friendly (test at 375px width)
3. Keep the element IDs used by `app.js`: `orb`, `chat`, `status`, `crisis`, `form`, `text`, `mute`.

**Week 2 — optional extras**
4. Mic input with `webkitSpeechRecognition` (Chrome only) → fills the text box.
5. Show the task (`data.task`) as a small card with its steps.

**Week 3 — integration + deploy**
6. Keep `app/pipeline.py` in this order: **crisis → follow-up answer → `predict_need` → follow-up question → task or `retrieve`**. Merge teammates' work by pulling `main` into `m4-app` (`git pull origin main`).
7. Deploy on **Hugging Face Spaces**: create a Space → SDK **Docker** → push this repo (or upload files). Hugging Face needs the Dockerfile at the root, so copy `app/Dockerfile` to `Dockerfile` **inside the Space only** (not in our repo). Port is 7860.
8. Add the live link to the top of `README.md`.

**Week 4** — test the full "can't sleep before exams" chat on phone and laptop; record a short demo video.

## 🧪 How to check your work
- `pytest` passes.
- Open the app → type "I can't sleep and exams are next week" → bot asks the follow-up → type "something to do right now" → bot gives the breathing task and speaks it.
- Type "I want to end my life" → red crisis banner with helplines.

## 📦 What you hand over
- Polished UI in `app/static/`
- Working `/chat` with everyone's modules connected
- Live Hugging Face Spaces link in `README.md`
- Short demo video (optional) in `docs/`

## 🤝 Who depends on you
- You call **Member 1** (`predict_need`), **Member 2** (`retrieve`) and **Member 3** (`check_crisis`, `DialogueManager`). If something breaks after a merge, check that their function names and return shapes still match the stubs.
- Everyone sees your work in the final demo.

## 🖥️ Where to run your code — pick ONE (you can switch any time)
Both options use the same files and the same branch, so your work connects to the app either way.

### Option A: your own laptop / personal GPU
One-time setup:
```bash
git clone https://github.com/anisha274/mindmate.git      # sign in when asked (or use GitHub Desktop)
cd mindmate
git checkout m4-app 2>/dev/null || git checkout -b m4-app
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.server:app --reload --port 8000     # then open http://localhost:8000
```
The web app itself does not need a GPU. Your personal GPU is still useful: once Ambia's and Niva's models are merged, you can run the full app (and their optional GPU notebooks) on your machine to test everything together.
`.venv/` is already ignored by git. The **first** push of your branch is `git push -u origin m4-app`; after that, plain `git push`.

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
!git clone -b m4-app https://{token}@github.com/anisha274/mindmate.git /kaggle/working/mindmate
%cd /kaggle/working/mindmate
!pip install -q -r requirements.txt
import sys; sys.path.append("/kaggle/working/mindmate")
```
(If your branch doesn't exist yet, create it first on GitHub: branch dropdown on the repo page → type `m4-app` → *Create branch from main*.)

Never paste the token itself inside a notebook cell or commit it.

## 🔀 Saving your work to GitHub
**From your own machine (Option A)** — or from **GitHub Codespaces** (repo page → green **Code** → **Codespaces** → **Create codespace on `m4-app`**) — run:
```bash
git checkout m4-app
pytest
git add app/ tests/
git commit -m "m4: short description of what you did"
git push                            # first time on a new branch: git push -u origin m4-app
```
Then on GitHub click **Compare & pull request** → base: `main`, compare: `m4-app` → ask one teammate to review.

**From Kaggle (Option B):** File → Download notebook, then upload it on GitHub into the **same path** (open the folder on your branch → *Add file → Upload files*), replacing the old file with the **same name**. Clear outputs first if the file is large.

## ❓ Stuck?
Post in the WhatsApp group with: the file path, what you tried, and the error message (screenshot is fine).
