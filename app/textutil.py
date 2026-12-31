"""Utilidades de texto: normalização para comparação de palavras-chave."""
from __future__ import annotations

import re
import unicodedata


def normalize(text: str) -> str:
    """Minúsculas e sem acentos, para casar palavras-chave com segurança."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return plain.lower()


def contains_any(normalized_text: str, keywords: list[str]) -> list[str]:
    """Retorna as palavras-chave (normalizadas) presentes no texto."""
    found = []
    for kw in keywords:
        pattern = r"(?<![a-z0-9])" + re.escape(normalize(kw)) + r"(?![a-z0-9])"
        if re.search(pattern, normalized_text):
            found.append(kw)
    return found
