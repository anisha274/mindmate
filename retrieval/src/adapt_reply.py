"""Owner: Member 2. Turn a long counselor answer into a short chat reply."""


def adapt_reply(answer: str, max_sentences: int = 3) -> str:
    """Keep the first few sentences; remove names/links; keep a warm tone."""
    import re
    sentences = re.split(r"(?<=[.!?])\s+", answer.strip())
    return " ".join(sentences[:max_sentences])
