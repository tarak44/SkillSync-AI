import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from app.utils.skills import SKILL_ALIASES, SKILL_CATALOG


CUSTOM_STOPWORDS = {
    "experience",
    "years",
    "year",
    "work",
    "team",
    "role",
    "using",
    "strong",
    "ability",
    "knowledge",
}

STOPWORDS = ENGLISH_STOP_WORDS.union(CUSTOM_STOPWORDS)


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9+#./\s]", " ", text.lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str) -> list[str]:
    normalized = normalize_text(text)
    return [token for token in normalized.split() if len(token) > 2 and token not in STOPWORDS]


def extract_keywords(text: str, limit: int = 20) -> list[str]:
    unique_tokens: list[str] = []
    seen: set[str] = set()

    for token in tokenize(text):
        if token not in seen:
            seen.add(token)
            unique_tokens.append(token)
        if len(unique_tokens) >= limit:
            break

    return unique_tokens


def extract_skills(text: str) -> set[str]:
    normalized = normalize_text(text)
    matched_skills = set()

    for skill in SKILL_CATALOG:
        pattern = rf"(?<!\w){re.escape(skill.lower())}(?!\w)"
        if re.search(pattern, normalized):
            matched_skills.add(skill)

    for alias, canonical in SKILL_ALIASES.items():
        pattern = rf"(?<!\w){re.escape(alias.lower())}(?!\w)"
        if re.search(pattern, normalized):
            matched_skills.add(canonical)

    return matched_skills


def split_into_chunks(text: str, chunk_size: int = 300, overlap: int = 60) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []

    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(len(normalized), start + chunk_size)
        chunks.append(normalized[start:end].strip())
        if end == len(normalized):
            break
        start = max(end - overlap, start + 1)

    return [chunk for chunk in chunks if chunk]
