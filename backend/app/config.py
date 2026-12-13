from pydantic_settings import BaseSettings, SettingsConfigDict


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://araba:araba@127.0.0.1:5433/araba"
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    web_base_url: str = "http://127.0.0.1:3000"
    hata_dizini: str = "data/hata_sayfalari"
    saat_dilimi: str = "Europe/Istanbul"
    degerleme_min_ornek: int = 30
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_gorsel_model: str = "qwen3-vl:8b-instruct"  # fotoğraf sınıflandırma ve belge okuma
    otomatik_analiz: bool = True  # fotoğraf/açıklama analizi kuyruğu 15 dakikada bir çalışsın mı
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-opus-5-5"
    vapid_konu: str = "mailto:bildirim@araba-takip.invalid"
    gunluk_ozet_saati: str = "21:30"  # boşsa günlük özet kapalı
    kayit_push: bool = True  # kayıt özetleri telefona da gitsin mi (Telegram etkilenmez)

    # Otomatik tarama (yalnızca tarayıcı konteyneri kullanır)
    sahibinden_eposta: str | None = None
    sahibinden_sifre: str | None = None
    tarayici_profil: str = "/profil"
    okuyucular_js: str = "/app/okuyucular.js"


ayarlar = Ayarlar()
