from dataclasses import dataclass, field

from app.filtreler import IlanVerisi


class YapiDegisti(Exception):
    """Sayfa beklenen yapıda değil: ilanlar okunamadı."""


@dataclass
class SayfaSonucu:
    ilanlar: list[IlanVerisi] = field(default_factory=list)
    site_toplam: int | None = None
    sayfa_no: int | None = None
    site_toplam_sayfa: int | None = None
    atlanan: int = 0  # TL olmayan fiyat vb.
    eksik_alanli: int = 0  # zorunlu alanı okunamayan
