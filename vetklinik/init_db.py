"""
Veritabanını sıfırdan kurar: sql/01, 02 ve 03 dosyalarını sırayla çalıştırır.
(İsterseniz aynı dosyaları MySQL Workbench veya phpMyAdmin'den de çalıştırabilirsiniz.)

Kullanım:  python init_db.py
UYARI: Mevcut 'vetklinik' veritabanı silinip yeniden oluşturulur.
"""
import pathlib
import re

from db import baglan

DOSYALAR = ["01_tablolar.sql", "02_ornek_veri.sql", "03_view_trigger_yordam.sql"]
SQL_KLASORU = pathlib.Path(__file__).parent / "sql"


def ifadelere_bol(metin):
    """SQL metnini ifadelere böler; DELIMITER komutlarını destekler."""
    ifadeler, tampon, ayrac = [], [], ";"
    for satir in metin.splitlines():
        temiz = satir.strip()
        m = re.match(r"(?i)^DELIMITER\s+(\S+)$", temiz)
        if m:
            ayrac = m.group(1)
            continue
        if not tampon and (not temiz or temiz.startswith("--")):
            continue
        tampon.append(satir)
        if temiz.endswith(ayrac):
            ifade = "\n".join(tampon).rstrip()
            ifade = ifade[: -len(ayrac)].strip()
            if ifade:
                ifadeler.append(ifade)
            tampon = []
    if "".join(tampon).strip():
        ifadeler.append("\n".join(tampon))
    return ifadeler


def main():
    con = baglan(veritabani=False)
    try:
        with con.cursor() as cur:
            for ad in DOSYALAR:
                ifadeler = ifadelere_bol((SQL_KLASORU / ad).read_text(encoding="utf-8"))
                for ifade in ifadeler:
                    cur.execute(ifade)
                con.commit()
                print(f"[OK] {ad} ({len(ifadeler)} ifade)")
        print("Veritabanı hazır. Uygulamayı başlatmak için: python app.py")
    finally:
        con.close()


if __name__ == "__main__":
    main()
