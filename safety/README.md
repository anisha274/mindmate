# safety/ — Member 3 (Anisha): crisis check, dialogue logic, task bank

**Status: done.** Rules + trained risk model (`models/risk_model.pkl`, TF-IDF + Logistic Regression, trained on Kaggle), dialogue, tasks, tests.

| File | What it does |
|---|---|
| `crisis.py` | `check_crisis(text)` runs FIRST on every message. Layers: normalise → remove harmless idioms → phrase list → regex patterns → optional ML model (`models/risk_model.pkl`). `crisis_reply()` returns a short, gentle reply (English + Bangla, no numbers) for the chat bubble, and `services` as one "Name: number (hours)" line per helpline, which the app shows as tap-to-call buttons in the help box (order from `referrals.json`, 999 last). |
| `crisis_phrases.json` | ~90 risk phrases (English, Banglish, Bangla script), 10 regex patterns, safe idioms ("dying to see", "kill time"…) |
| `referrals.json` | Kaan Pete Roi 09612-119911 (3pm–3am daily), ULAB Counseling Center +880 1709-632454 (Sun–Thu 9–5), Emergency 999 (kept last). Checked 22 Nov 2026. |
| `dialogue.py` | `DialogueManager`: one follow-up max, maps answers ("something to do" → task, "what should I do" → advice, "just listen" → vent, plus Banglish), picks a task by matching words like *sleep, exam, lonely, angry* to task tags |
| `tasks.json` | 20 short "do it now" tasks, each with a source (WHO *Doing What Matters in Times of Stress*, NHS Every Mind Matters) |
| `notebooks/01_train_risk_classifier.ipynb` | optional: trains TF-IDF + Logistic Regression on a Kaggle dataset as crisis layer 4 |
| `tests/test_messages.csv` | 55 messages (25 risk, 30 safe incl. tricky idioms) |
| `tests/heldout_messages.csv` | 20 messages written **after** the rules were finished (10 risk, 10 safe) — used only to measure generalisation |

## Results (24 Nov 2026)

| Test set | Rules only | Rules + model (threshold 0.5) |
|---|---|---|
| `test_messages.csv` (25 risk / 30 safe) | 25/25 caught, 0/30 false alarms | 25/25 caught, 2/30 false alarms |
| `heldout_messages.csv` (10 risk / 10 safe) | 2/10 caught, 0/10 false alarms | **9/10 caught**, 3/10 false alarms |
| Reddit test split (24k posts), model only | | recall 0.93, precision 0.95 |

**What this means:** keyword rules alone caught only 2/10 new phrasings; adding the trained model raises that to 9/10. Remaining gaps: the model is trained on English Reddit posts, so **Banglish/Bangla phrasings rely on the rules only**, and everyday idioms ("this traffic is killing me") can trigger a false alarm, which only shows helplines. Next improvements: more Banglish phrases and a small Banglish training set. Never tune on `heldout_messages.csv`; write new held-out messages instead. Model trained with scikit-learn 1.6.1 (pinned in `requirements.txt`).

## Run the tests
```bash
pytest safety/ tests/
```
