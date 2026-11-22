# app/ — Member 4: web app, API, deployment

| File | What to write |
|---|---|
| `server.py` | FastAPI: `POST /chat`, `GET /health`, serves `static/` |
| `pipeline.py` | joins all modules in the right order (crisis → follow-up → need → retrieve/task) |
| `static/index.html` | page layout |
| `static/style.css` | orb animation (idle / thinking / speaking), chat bubbles, crisis banner |
| `static/app.js` | send message, show reply, speak it with `speechSynthesis`, mute toggle |
| `Dockerfile` | for Hugging Face Spaces (Docker SDK) |

Run: `uvicorn app.server:app --reload` then open http://localhost:8000
