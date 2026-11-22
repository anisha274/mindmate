# Hugging Face Spaces (Docker SDK). Build from the repo root:
#   docker build -f app/Dockerfile .
# In the Space, a copy of this file sits at the root as "Dockerfile" (NOT in our GitHub repo).
# HF runs containers as user 1000, so the app folder is owned by that user
# (retrieve() may need to write retrieval/index/ on first start).
FROM python:3.11-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY --chown=user . .

EXPOSE 7860
CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "7860"]
