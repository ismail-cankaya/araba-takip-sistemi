"""İsteğe bağlı bulut modeli (Anthropic). ANTHROPIC_API_KEY yoksa hiç çağrılmaz.

Buraya yalnızca araç özellikleri, fiyat istatistiği ve açıklamadan çıkarılmış alanlar gönderilir;
ilan linki, ilan no, açıklama metni, satıcı bilgisi ve kullanıcının notları gönderilmez.
"""
import json

import anthropic

from app.config import ayarlar


class AiHatasi(Exception):
    pass


def yapilandirildi() -> bool:
    return bool(ayarlar.anthropic_api_key)


def istemci() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=ayarlar.anthropic_api_key)


def json_iste(sistem: str, kullanici: str, sema: dict) -> dict:
    yanit = istemci().beta.messages.create(
        model=ayarlar.anthropic_model,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": sema}},
        system=sistem,
        messages=[{"role": "user", "content": kullanici}],
    )
    if yanit.stop_reason == "refusal":
        raise AiHatasi("Model isteği reddetti")
    metin = next((b.text for b in yanit.content if b.type == "text"), None)
    if metin is None:
        raise AiHatasi(f"Yanıtta metin yok (stop_reason={yanit.stop_reason})")
    return json.loads(metin)
