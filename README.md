# MindMate 🤖💬

**A chat companion that listens, guides and refers university students who feel low.**
NLP course project · Department of CSE, ULAB · 2026

### 👉 Try it live: **[mindmate-d8wz.onrender.com](https://mindmate-d8wz.onrender.com)**
<sub>Hosted on Render's free plan: if nobody has used it for a while, the first load can take about a minute while the server wakes up.</sub>

MindMate is a web chat with a Siri-style animated orb. A student types how they feel; MindMate
checks for crisis first, works out what the student needs right now (**someone to listen**, **advice**, or
**a small task to do now**), and replies using real counselor answers. The reply pops up as a text bubble and is
read aloud by the browser.

> ⚠️ MindMate is a support and referral tool, **not a doctor**. It never diagnoses and never suggests medicine.
> Crisis messages always go to human help first.

---

## How it works

```
Student types ─► FastAPI /chat ─► 1. Crisis check ──(risk)──► helplines only
                                  2. Need classifier (TF-IDF + Naive Bayes)
                                  3. unclear? ask ONE follow-up: "talk, or a task?"
                                  4. vent/advice ─► Whoosh + cosine retrieval of counselor answers
                                     task        ─► task bank (WHO-based)
                 ◄── JSON reply ── orb speaks it (Web Speech API)
```

NLP topics used: text cleaning, TF-IDF, cosine similarity, Whoosh indexing, Naive Bayes, confusion matrix
(optional: DistilBERT and sentence embeddings on a GPU, yours or Kaggle's, for comparison).

## Folder structure (who writes what)

```
mindmate/
├── shared/contract.py        everyone  · JSON format all modules return (ask group before changing)
├── data/                     Member 1  · datasets + need classifier
│   ├── notebooks/01-04_*.ipynb    own machine or Kaggle (04 = GPU, optional)
│   ├── src/load_datasets.py, labels.py, need_classifier.py  ← predict_need(text)
│   ├── raw/        (downloads, never committed)
│   └── processed/  (clean CSVs, task_examples.csv)
├── retrieval/                Member 2  · counselor-answer search
│   ├── notebooks/01-03_*.ipynb    (03 = GPU, optional)
│   ├── src/build_corpus.py, index.py, adapt_reply.py, retrieve.py  ← retrieve(text, need)
│   └── index/      (Whoosh index files)
├── safety/                   Member 3  · crisis check, dialogue logic, task bank (+ Render deployment)
│   ├── crisis.py   ← check_crisis(text), crisis_reply()
│   ├── dialogue.py ← DialogueManager
│   ├── crisis_phrases.json, referrals.json, tasks.json
│   └── tests/
├── app/                      Member 4  · web app + API
│   ├── server.py, pipeline.py
│   ├── static/index.html, style.css, app.js   (orb, chat, voice)
│   └── Dockerfile  (Render)
├── models/                   saved .pkl files (from your machine or Kaggle)
├── tests/test_pipeline.py    end-to-end tests (the "can't sleep before exams" use case)
├── team/                     one step-by-step guide per member (start here!)
└── docs/                     concept note, implementation plan, diagrams, slides
```

**Rule:** only write code inside the files of your folder and keep the function names in the stubs.
Every stub already returns a placeholder, so the whole app runs from day 1 and improves as each part is finished.

## The shared contract

```json
{ "reply": "...", "risk": false, "need": "vent | advice | task | unclear",
  "follow_up": false, "task": {"id": "...", "title": "...", "steps": ["..."]}, "services": ["campus counselor"] }
```
Defined in [`shared/contract.py`](shared/contract.py).

## Getting started

Training and evaluation run **either on your own laptop/GPU or on Kaggle** — each guide in [`team/`](team/) has both options.
On your own machine: `git clone`, `pip install -r requirements.txt`, done. On Kaggle the repo is private, so clone it with your
own GitHub token stored in Kaggle Secrets as `GITHUB_TOKEN`:
```python
from kaggle_secrets import UserSecretsClient
token = UserSecretsClient().get_secret("GITHUB_TOKEN")
!git clone https://{token}@github.com/anisha274/mindmate.git /kaggle/working/mindmate
%cd /kaggle/working/mindmate
!pip install -q -r requirements.txt
```
Use a GPU (yours or Kaggle's T4) only for the optional notebooks (`data/notebooks/04_*`, `retrieval/notebooks/03_*`).

To run the web app, use your own laptop with Python 3.10+ or **GitHub Codespaces** (Code → Codespaces → Create):
```bash
pip install -r requirements.txt
uvicorn app.server:app --reload      # open http://localhost:8000
pytest                               # run all tests
```
**Live demo: https://mindmate-d8wz.onrender.com**

Deployed by **Umme Mehajabin Anisha (Member 3)** on **Render** (free plan, Docker, `app/Dockerfile`, Singapore region).
Every merge into `main` redeploys it automatically. The free plan sleeps after 15 minutes idle, so open the link
2-3 minutes before a demo.

## Datasets

| Dataset | Use | Link |
|---|---|---|
| MentalChat16K (MIT) | main retrieval corpus | https://huggingface.co/datasets/ShenLab/MentalChat16K |
| CounselChat (MIT) | retrieval corpus (replaces the gated Amod dataset) | https://huggingface.co/datasets/nbertagnolli/counsel-chat |
| ESConv | need-classifier labels | https://github.com/thu-coai/Emotional-Support-Conversation |
| WHO "Doing What Matters in Times of Stress" | task bank | https://www.who.int/publications/i/item/9789240003927 |

## Timeline

| Week | Goal |
|---|---|
| 1 | Repo set up, datasets loading, UI working with placeholder replies |
| 2 | Each module works on its own |
| 3 | Integration behind `/chat`, end-to-end use case, deploy to Render |
| 4 | Evaluation (classifier metrics, crisis recall, reply ratings), report, demo |

## Team

| Member | Name | Role | Branch | Guide |
|---|---|---|---|---|
| 1 | Ambia Khatun Bindu | Datasets + need classifier | `m1-data` | [guide](team/member1-ambia-data.md) |
| 2 | Nusrat Ahmed Niva | Retrieval engine | `m2-retrieval` | [guide](team/member2-niva-retrieval.md) |
| 3 | Umme Mehajabin Anisha | Safety, dialogue, task bank, deployment (Render) | `m3-safety` | [guide](team/member3-anisha-safety.md) |
| 4 | Mahdia Hossain | Web app, API | `m4-app` | [guide](team/member4-mahdia-app.md) |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the branch and pull-request rules.

## Safety rules
1. The crisis check runs first on every message; if it fires, show helplines and nothing else.
2. No diagnosis, no medicine suggestions, ever.
3. Replies come only from counselor answers or the vetted task bank.
4. Helpline: Kaan Pete Roi 09612-119911 · Emergency 999.
