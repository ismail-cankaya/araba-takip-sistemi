from sqlalchemy import inspect


def test_migration_tablolari_olusturur(engine):
    tablolar = set(inspect(engine).get_table_names())
    assert {
        "aramalar",
        "ilanlar",
        "fiyat_goruntuleri",
        "arama_ilan",
        "yakalamalar",
        "marka_model_agaci",
    } <= tablolar
