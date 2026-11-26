"""
Owner: Member 2. Turn a long counselor answer into a short, safe chat reply.

Pipeline: remove links/emails/phone numbers -> remove "Dr. X" names and signatures
-> split into sentences -> drop unsafe or self-promoting sentences -> keep the first few.

Safety rules (project-wide): no diagnosis, no medication, no phone numbers/hotlines/links,
no US-specific references. The patterns live in the two clearly named lists below so the
team can review them in one place. safety/ has no reply filter of its own (it only checks
the user's incoming message), so nothing is imported from there.
"""
import re
from typing import List

# --------------------------------------------------------------------------------------
# REVIEW THESE: a sentence matching ANY pattern is dropped from the reply.
# --------------------------------------------------------------------------------------
_CONDITIONS = (r"(?:depress\w*|anxi\w*|ptsd|post[- ]?traumatic\w*|adhd|add|ocd|bipolar|"
               r"borderline|schizo\w*|psychos\w*|panic disorder|disorder|illness|condition|syndrome)")

UNSAFE_PATTERNS: List[str] = [
    # --- medication ---
    r"\bmedicat\w*", r"\bmedicine\w*", r"\bmeds?\b", r"\bpills?\b", r"\btablets?\b",
    r"\bantidepress\w*", r"\bantipsychotic\w*", r"\banxiolytic\w*", r"\bsedative\w*",
    r"\bssris?\b", r"\bsnris?\b", r"\bbenzo\w*", r"\blithium\b",
    r"\bprozac\b", r"\bzoloft\b", r"\blexapro\b", r"\bxanax\b", r"\bvalium\b", r"\bklonopin\b",
    r"\bprescri\w*", r"\bdos(?:age|es?)\b", r"\bmg\b", r"\bdrugs?\b",
    r"\bmelatonin\b", r"\bsupplements?\b", r"\bherbal\b",
    r"\bpsychiatr\w*", r"\bmedical\w*",
    # --- diagnosis ---
    r"\bdiagnos\w*", r"\bdisorders?\b", r"\bsymptoms?\b", r"\bmental (?:illness|health condition)\w*",
    r"\bptsd\b", r"\badhd\b", r"\bocd\b", r"\bbipolar\b", r"\bschizo\w*", r"\bborderline\b",
    r"\bclinical(?:ly)? depress\w*", r"\bmajor depress\w*",
    r"\byou (?:may |might |could |probably |likely |possibly |seem to |also )?"
    r"(?:have|suffer from|are suffering from) (?:a |an |some |the |what is called )?"
    r"(?:\w+ ){0,2}" + _CONDITIONS,
    r"\b(?:sounds?|seems?|looks?) like (?:you (?:have|are suffering)|(?:a |an )?" + _CONDITIONS + r")",
    # --- self-harm / crisis lines (Member 3 owns crisis handling, replies must not go there) ---
    r"\bsuicid\w*", r"\bself[- ]harm\w*", r"\bhurt(?:ing)? yourself\b", r"\bkill(?:ing)? yourself\b",
    r"\bhotlines?\b", r"\bhelplines?\b", r"\bcrisis (?:line|center|centre|text)\b", r"\blifeline\b",
    r"\bemergency (?:room|services?|department)\b", r"\b(?:call|dial) (?:the )?(?:police|emergency)\b",
    # --- US-specific / money / phone numbers ---
    r"\b911\b", r"\b988\b", r"\b1[- ]?800\b", r"\b\d{3}[-.\s]\d{3,4}\b", r"\b\d{7,}\b",
    r"\bin your state\b", r"\byour state(?:'s|’s)\b", r"\bunited states\b", r"\bu\.s\.(?:a\.)?", r"\busa\b",
    r"\binsurance\b", r"\binsured\b", r"\bmedicaid\b", r"\bmedicare\b", r"\bco-?pays?\b",
    r"\bsliding scale\b", r"\bhipaa\b", r"\bpsychology today\b",
    # --- links that survived cleaning ---
    r"[\[\]]",                                   # leftover "[Name]"-style placeholders
    r"https?:", r"\bwww\.", r"\.(?:com|org|net)", r"\bdot com\b", r"@\w",
]

PROMO_PATTERNS: List[str] = [
    # therapist self-promotion / contact details / site chatter: not a reply for the student
    r"\bcontact me\b", r"\bcall me\b", r"\bemail me\b", r"\be-mail me\b", r"\bmessage me\b",
    r"\btext me\b", r"\breach out to me\b", r"\bget in touch\b", r"\bfeel free to (?:contact|call|email|reach)\b",
    r"\bmy (?:office|practice|clinic|website|site|profile|services|phone|number|email|calendar|schedule)\b",
    r"\bfree (?:consultation|consult|session|call|phone|initial)\b",
    r"\b(?:schedule|book|set up|make) (?:a|an|your) (?:\w+ ){0,2}(?:appointment|session|consultation|consult|call)\b",
    r"\bcounsel ?chat\b", r"\bclients?\b", r"\b(?:this|the) (?:site|forum|platform|website|post)\b",
    r"\bmy name is\b", r"\bi(?:'m| am) (?:a|an|the) [^.!?]{0,40}"
    r"(?:therapist|counselor|counsellor|psychologist|coach|clinician|social worker|licensed)\b",
    r"\bi specialize\b", r"\bwork(?:ing)? with you\b", r"\bhappy to (?:help|talk|work) (?:with )?you\b",
    r"\bonline (?:counseling|therapy|sessions?)\b", r"\bwebsite\b", r"\bfacebook\b", r"\binstagram\b",
]

# Site chatter at the start of an answer ("Thank you for your question", "Great question"):
# the sentence is dropped, the rest of the answer is kept.
OPENER_PATTERNS: List[str] = [
    r"^(?:(?:hi|hello|hey)(?: there)?,? )?(?:and |so |well,? )?"
    r"thank(?:s| you) for (?:your|the|this|asking|posting|submitting)\b[^.!?]*?"
    r"\b(?:question|post|submission|asking|posting)\b",
    r"^(?:and |so |well,? )?(?:what an? )?(?:great|good|excellent|interesting|wonderful|important) question\b",
]

# Start of a list ("Here are some tips:", "1. Do this", "the following"): the answer is cut
# BEFORE this sentence, so no dangling "...may help: 1." stub is left in the reply.
LIST_PATTERNS: List[str] = [
    r"^here(?:'s|’s| is| are)\b", r"\bthe following\b",
    r"(?:^|[\s:;(])1[.)](?:\s|$)",                # first list item "1." / "1)"
    r"[:;]\s*$",                                   # sentence that ends with a colon
    r"[•▪●◦]",                 # bullet characters
]

_UNSAFE = [re.compile(p, re.I) for p in UNSAFE_PATTERNS]
_PROMO = [re.compile(p, re.I) for p in PROMO_PATTERNS]
_OPENERS = [re.compile(p, re.I) for p in OPENER_PATTERNS]
_LIST = [re.compile(p, re.I) for p in LIST_PATTERNS]

# --------------------------------------------------------------------------------------
# cleaning regexes
# --------------------------------------------------------------------------------------
_URL = re.compile(r"(?:https?://|www\.)\S+|\b\S+\.(?:com|org|net|edu)(?:/\S*)?\b", re.I)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?!\w)")
# "Dr. Smith", "Dr Jane Doe", "Mrs. Rahman" (up to 3 capitalised name words)
_TITLE_NAME = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|Prof|Professor)\b\.?(?:\s+(?:[A-Z][\w'’-]*|\[[^\]]{1,25}\])){1,3}")
_NAME_PLACEHOLDER = re.compile(r"\[[^\]\[]{1,25}\]")
_GREETING = re.compile(r"^\s*(?:hi|hello|hey|dear)\b(?:\s+[A-Za-z'’]+){0,3}\s*[,!:]\s*", re.I)
_CLOSERS = (r"(?:Best(?:\s+(?:wishes|regards))?|Sincerely(?:\s+yours)?|Warmly|Warm\s+regards|Kind\s+regards|"
            r"Kind\s+wishes|Regards|Respectfully|Take\s+care|Yours\s+truly|Cheers|Blessings|"
            r"All\s+the\s+best|Wishing\s+you\s+(?:the\s+best|well)|Good\s+luck|Hugs|Peace|"
            r"With\s+(?:care|warmth|support|compassion|gratitude))")
# "... Best, Jennifer Molinari, LMFT"  (closer + at most ~100 chars with no sentence end, till the end)
_SIGNATURE = re.compile(r"(?:^|(?<=\s))" + _CLOSERS + r"\s*[,!.:\-–—]\s*[^.!?]{0,100}[.!?]?\s*$", re.I)
_CREDS = r"(?:LMFT|LPC|LPCC|LCPC|LCSW|LMHC|LMSW|MSW|MFT|NCC|PhD|PsyD|MA|MS|MEd|EdD)"
# "- Jane Doe, LPC" or "Jane Doe, LMFT" at the very end
_DASH_SIGNATURE = re.compile(r"\s[-–—~]+\s*(?:\x01|[A-Z][\w.'’ -]{1,40})(?:\s*,\s*" + _CREDS + r"\b\.?)*\s*$")
_CREDS_SIGNATURE = re.compile(r"(?:(?<=[.!?])|^)\s*[A-Z][\w'’-]+(?:\s+[A-Z][\w'’-]+){0,2},?\s*" + _CREDS + r"\b[^.!?]*$")

_ABBREV = re.compile(r"\b(Dr|Mr|Mrs|Ms|Prof|Sr|Jr|St|vs|approx)\.")
_SPLIT = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"')\]]))\s+(?=[\"'(\[\x01]?[A-Z0-9\x01])")
_GLUED = re.compile(r"(?<=[a-z)][.!?])(?=[A-Z][a-z])")     # "situation.Your friend" (no space)
_LIST_NUM = re.compile(r"(?<![\w.,])(1)\.(?=\s*[A-Z])")          # "1. Establish": not a sentence end
_PLACEHOLDER = "\x00"
_MARK = "\x01"          # left where a link/phone/e-mail/"Dr. X" was removed; such sentences are dropped
MIN_SENTENCE_WORDS = 3
MIN_SAFE_SENTENCES = 2


def _split_sentences(text: str) -> List[str]:
    """Split on . ! ? followed by a capital (space optional), not on Dr. / e.g. / i.e. / "1."."""
    t = _ABBREV.sub(lambda m: m.group(1) + _PLACEHOLDER, text)
    t = _LIST_NUM.sub(lambda m: m.group(1) + _PLACEHOLDER, t)
    t = t.replace("e.g.", "e" + _PLACEHOLDER + "g" + _PLACEHOLDER)
    t = t.replace("i.e.", "i" + _PLACEHOLDER + "e" + _PLACEHOLDER)
    t = t.replace("E.g.", "E" + _PLACEHOLDER + "g" + _PLACEHOLDER)
    t = t.replace("I.e.", "I" + _PLACEHOLDER + "e" + _PLACEHOLDER)
    t = _GLUED.sub(" ", t)
    return [s.replace(_PLACEHOLDER, ".").strip() for s in _SPLIT.split(t) if s.strip()]


def is_unsafe(sentence: str) -> bool:
    """True if the sentence mentions medication/diagnosis/US-specific/self-promo content."""
    return any(p.search(sentence) for p in _UNSAFE) or any(p.search(sentence) for p in _PROMO)


def _strip_noise(text: str) -> str:
    """Mark links, e-mails, phone numbers and titled names; cut greetings and signatures."""
    mark = f" {_MARK} "
    t = re.sub(r"\s+", " ", text).strip()
    t = _EMAIL.sub(mark, t)
    t = _URL.sub(mark, t)
    t = _PHONE.sub(mark, t)
    t = _TITLE_NAME.sub(mark, t)
    t = _NAME_PLACEHOLDER.sub(mark, t)                          # MentalChat16K "[Name]" tokens
    t = re.sub(r"[*_#>`]+|\[\s*\.{2,}\s*\]", " ", t)          # markdown leftovers
    t = re.sub(r"\s+", " ", t).strip()
    t = _GREETING.sub("", t)
    t = _SIGNATURE.sub("", t).strip()
    t = _DASH_SIGNATURE.sub("", t).strip()
    t = _CREDS_SIGNATURE.sub("", t).strip()
    return t


def _tidy(sentence: str) -> str:
    s = re.sub(r"\s+([,.;:!?])", r"\1", sentence)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip(" ,;:-–—")
    if s and s[-1] not in ".!?\"')":
        s += "."
    return s[:1].upper() + s[1:]


def safe_sentences(answer: str) -> List[str]:
    """Return the cleaned sentences of `answer` that pass the safety filter (in order).

    Never raises: bad input gives [].
    """
    try:
        if not isinstance(answer, str) or not answer.strip():
            return []
        out = []
        for s in _split_sentences(_strip_noise(answer)):
            if any(p.search(s) for p in _LIST):
                break                       # a list starts here: keep only what came before it
            s = _tidy(s)
            if (_MARK in s or len(s.split()) < MIN_SENTENCE_WORDS or is_unsafe(s)
                    or any(p.search(s) for p in _OPENERS)):
                continue
            out.append(s)
        return out
    except Exception:
        return []


def adapt_reply(answer: str, max_sentences: int = 3) -> str:
    """Keep the first `max_sentences` safe sentences of a counselor answer (aim for 2-4).

    Returns "" when fewer than 2 safe sentences remain, so retrieve() can try the next
    candidate. Never raises.
    """
    try:
        sentences = safe_sentences(answer)
        if len(sentences) < MIN_SAFE_SENTENCES:
            return ""
        return " ".join(sentences[:max(1, int(max_sentences))])
    except Exception:
        return ""
