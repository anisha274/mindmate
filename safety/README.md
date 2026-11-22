# safety/ — Member 3 (Anisha): crisis check, dialogue logic, task bank

**Status: done (rules + dialogue + tasks + tests). One optional step left: train the risk model on Kaggle.**

| File | What it does |
|---|---|
| `crisis.py` | `check_crisis(text)` runs FIRST on every message. Layers: normalise → remove harmless idioms → phrase list → regex patterns → optional ML model (`models/risk_model.pkl`). `crisis_reply()` returns helplines in English + Bangla. |
| `crisis_phrases.json` | ~90 risk phrases (English, Banglish, Bangla script), 10 regex patterns, safe idioms ("dying to see", "kill time"…) |
| `referrals.json` | Kaan Pete Roi 09612-119911 (3pm–3am daily), 999, ULAB Counseling Center +880 1709-632454 (Sun–Thu 9–5). Checked 22 Nov 2026. |
| `dialogue.py` | `DialogueManager`: one follow-up max, maps answers ("something to do" → task, "what should I do" → advice, "just listen" → vent, plus Banglish), picks a task by matching words like *sleep, exam, lonely, angry* to task tags |
| `tasks.json` | 20 short "do it now" tasks, each with a source (WHO *Doing What Matters in Times of Stress*, NHS Every Mind Matters) |
| `notebooks/01_train_risk_classifier.ipynb` | optional: trains TF-IDF + Logistic Regression on a Kaggle dataset as crisis layer 4 |
| `tests/test_messages.csv` | 55 messages (25 risk, 30 safe incl. tricky idioms) |
| `tests/heldout_messages.csv` | 20 messages written **after** the rules were finished (10 risk, 10 safe) — used only to measure generalisation |

## Results (22 Nov 2026)

| Test set | Recall (risk caught) | False alarms |
|---|---|---|
| `test_messages.csv` (25 risk / 30 safe) | **25/25 = 100%** | 0/30 |
| `heldout_messages.csv` (10 risk / 10 safe) | **2/10 = 20%** | 0/10 |

**What this means:** the rules catch the phrasings we thought of, but most new phrasings slip through
(e.g. "I want to stop existing", "no one cares if I live or die"). Keyword lists alone are not enough for a
safety-critical check. That is why layer 4 (a trained classifier) exists. Next step: run
`notebooks/01_train_risk_classifier.ipynb` on Kaggle, pick a threshold that keeps held-out recall high,
upload `risk_model.pkl` to `models/`, and re-measure this table. Never tune the rules on `heldout_messages.csv`
— write new held-out messages instead, or the number stops being honest.

## Run the tests
```bash
pytest safety/ tests/
```
