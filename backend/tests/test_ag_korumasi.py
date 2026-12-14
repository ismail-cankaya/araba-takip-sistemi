import httpx
import pytest

from app import aciklama, bulgular, fotograf


def test_testlerde_gercek_ollama_ve_indirme_kapali():
    """conftest'teki koruma: model ve fotoğraf istemcileri dışarı istek göndermez."""
    with pytest.raises(httpx.ConnectError):
        aciklama.ozet_uret("Araç hatasız boyasız.")
    with pytest.raises(httpx.ConnectError):
        bulgular.ollama_sor("Taksiden çıkmadır.")
    for istemci in (fotograf.gorsel_istemcisi, fotograf.indirme_istemcisi):
        with istemci() as c, pytest.raises(httpx.ConnectError):
            c.get("http://127.0.0.1:11434/api/ps")
