# safety/ — Member 3: crisis check, dialogue logic, task bank

| File | What to write |
|---|---|
| `crisis.py` | `check_crisis(text)` — runs FIRST on every message, tuned for high recall |
| `crisis_phrases.json` | risk phrases (English now; Banglish later) |
| `referrals.json` | helplines + campus counselor (verify numbers!) |
| `dialogue.py` | `DialogueManager` — decides follow-up question vs. reply vs. task |
| `tasks.json` | ~20 short WHO-based "do it now" tasks |
| `tests/test_messages.csv` | 50+ test messages with expected `risk` and `need` |
| `tests/test_crisis.py`, `tests/test_dialogue.py` | pytest tests |

**Rules:** crisis → show helplines and nothing else. Never diagnose, never suggest medicine.
