# How we work

## Team and ownership
| Member | Name | ID | Role | Folder | Branch | Your guide |
|---|---|---|---|---|---|---|
| 1 | Ambia Khatun Bindu | 233014148 | Datasets + need classifier | `data/` | `m1-data` | [team/member1-ambia-data.md](team/member1-ambia-data.md) |
| 2 | Nusrat Ahmed Niva | 233014217 | Retrieval engine | `retrieval/` | `m2-retrieval` | [team/member2-niva-retrieval.md](team/member2-niva-retrieval.md) |
| 3 | Umme Mehajabin Anisha | 233014020 | Safety, dialogue, task bank, deployment (Render) | `safety/` | `m3-safety` | [team/member3-anisha-safety.md](team/member3-anisha-safety.md) |
| 4 | Mahdia Hossain | 233014123 | Web app, API | `app/` | `m4-app` | [team/member4-mahdia-app.md](team/member4-mahdia-app.md) |

Shared files: `shared/contract.py` (**ask the group before changing**), `docs/`, `README.md`, `requirements.txt` (tell the group when you add a package).

**Start by reading your own guide in `team/`.** It lists your exact files, the functions you must keep, and step-by-step tasks.

## Branches
- Never push straight to `main`.
- Work on your own branch: `m1-data`, `m2-retrieval`, `m3-safety`, `m4-app`.
- Open a Pull Request into `main`; one other member reviews it.

## Rules
1. Keep function names and return types exactly as in the stub files. The app calls them.
2. Run `pytest` before opening a PR.
3. Do not commit datasets (`data/raw/`) or big model files. Small `.pkl` files (<50 MB) go in `models/`.
4. Notebooks run on Kaggle. Clear outputs before committing (`Kernel → Restart & Clear Output`).
5. Commit messages: `m2: add cosine re-ranking`.
