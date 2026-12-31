"""Extração estruturada com regex/regras: empresa, valor, datas,
documentos citados e contato. Tudo auditável — sem caixa-preta."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .textutil import contains_any, normalize

VALUE_RE = re.compile(
    r"R\$\s*([\d.]+(?:,\d{2})?|\d+(?:[.,]\d+)?\s*(?:mil|milhões|milhoes|mi|k)?)",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"\(?\d{2}\)?\s?9?\d{4}[- ]\d{4}")
CNPJ_RE = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}")

COMPANY_PATTERNS = [
    re.compile(r"(?:somos|sou)\s+(?:da|do|de)\s+([A-ZÀ-Ú][\wÀ-ú&.\- ]{2,40})"),
    re.compile(r"empresa\s+([A-ZÀ-Ú][\wÀ-ú&.\- ]{2,40})"),
    re.compile(r"(?:cliente|cedente|sacado)\s+([A-ZÀ-Ú][\wÀ-ú&.\- ]{2,40})"),
]

KNOWN_DOCUMENTS = [
    "contrato social", "balanço", "dre", "comprovante de endereço",
    "nota fiscal", "duplicata", "certidão", "extrato bancário",
    "faturamento", "declaração de imposto de renda", "rg", "cnpj",
    "procuração", "ata", "comprovante de pagamento",
]


def parse_brl(raw: str) -> float | None:
    """Converte '1.250.000,00', '250 mil', '1,5 milhões' etc. para float."""
    text = normalize(raw).strip()
    multiplier = 1.0
    for suffix, mult in (("milhoes", 1_000_000), ("milhao", 1_000_000),
                         ("mi", 1_000_000), ("mil", 1_000), ("k", 1_000)):
        if text.endswith(suffix):
            multiplier = mult
            text = text[: -len(suffix)].strip()
            break
    text = text.replace(".", "").replace(",", ".")
    try:
        return float(text) * multiplier
    except ValueError:
        return None


def extract_values(text: str) -> list[float]:
    values = []
    for match in VALUE_RE.finditer(text):
        value = parse_brl(match.group(1))
        if value is not None and value > 0:
            values.append(value)
    return values


def extract_dates(text: str, today: date | None = None) -> list[dict]:
    today = today or date.today()
    found: list[dict] = []
    for day, month, year in DATE_RE.findall(text):
        year_int = int(year)
        if year_int < 100:
            year_int += 2000
        try:
            parsed = date(year_int, int(month), int(day))
        except ValueError:
            continue
        found.append({
            "data": parsed.isoformat(),
            "data_br": parsed.strftime("%d/%m/%Y"),
            "dias_a_partir_de_hoje": (parsed - today).days,
        })
    normalized = normalize(text)
    for word, delta in (("amanha", 1), ("hoje", 0)):
        if re.search(rf"(?<![a-z]){word}(?![a-z])", normalized):
            parsed = today + timedelta(days=delta)
            if not any(item["data"] == parsed.isoformat() for item in found):
                found.append({
                    "data": parsed.isoformat(),
                    "data_br": parsed.strftime("%d/%m/%Y"),
                    "dias_a_partir_de_hoje": delta,
                    "expressao": word,
                })
    return sorted(found, key=lambda item: item["data"])


def extract_company(text: str) -> str | None:
    for pattern in COMPANY_PATTERNS:
        match = pattern.search(text)
        if match:
            name = match.group(1).strip(" .,-")
            # Corta em conectivos comuns para não engolir a frase inteira.
            name = re.split(r"\s+(?:e|que|para|com|solicita|precisa|quer)\s+", name)[0]
            if len(name) >= 3:
                return name.strip()
    return None


def extract_all(text: str, today: date | None = None) -> dict:
    values = extract_values(text)
    dates = extract_dates(text, today=today)
    emails = EMAIL_RE.findall(text)
    phones = PHONE_RE.findall(text)
    cnpjs = CNPJ_RE.findall(text)
    documents = contains_any(normalize(text), KNOWN_DOCUMENTS)
    return {
        "empresa": extract_company(text),
        "valores_brl": values,
        "valor_principal_brl": max(values) if values else None,
        "datas": dates,
        "vencimento_mais_proximo": dates[0] if dates else None,
        "documentos_citados": documents,
        "contato": {
            "emails": emails,
            "telefones": phones,
            "cnpjs_citados": cnpjs,
        },
    }
