"""Basit MySQL yardımcıları (PyMySQL)."""
import pymysql
from flask import g

import config


def baglan(veritabani=True):
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME if veritabani else None,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )


def get_db():
    if "db" not in g:
        g.db = baglan()
    return g.db


def kapat(_hata=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def sorgu(sql, params=None, tek=False):
    """SELECT çalıştırır; tek=True ise ilk satırı döndürür."""
    with get_db().cursor() as cur:
        cur.execute(sql, params or ())
        return cur.fetchone() if tek else cur.fetchall()


def calistir(sql, params=None):
    """INSERT/UPDATE/DELETE çalıştırır, commit eder, son eklenen ID'yi döndürür."""
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(sql, params or ())
            son_id = cur.lastrowid
        db.commit()
        return son_id
    except Exception:
        db.rollback()
        raise


def yordam(ad, params=()):
    """Saklı yordam çağırır, ilk sonuç kümesini döndürür ve diğerlerini tüketir."""
    db = get_db()
    try:
        with db.cursor() as cur:
            yer = ", ".join(["%s"] * len(params))
            cur.execute(f"CALL {ad}({yer})", params)
            sonuc = cur.fetchall()
            while cur.nextset():
                pass
        db.commit()
        return sonuc
    except Exception:
        db.rollback()
        raise


def hata_mesaji(e):
    """Veritabanı hatasını kullanıcıya gösterilecek Türkçe bir metne çevirir."""
    if isinstance(e, pymysql.err.MySQLError) and e.args:
        kod, mesaj = e.args[0], (e.args[1] if len(e.args) > 1 else "")
        if kod == 1644:  # trigger içinden SIGNAL
            return mesaj
        if kod == 1062:
            if "uq_randevu_slot" in mesaj:
                return "Bu veterinerin seçilen tarih ve saatte başka bir randevusu var."
            if "Telefon" in mesaj:
                return "Bu telefon numarası zaten kayıtlı."
            if "Email" in mesaj:
                return "Bu e-posta adresi zaten kayıtlı."
            if "ChipNo" in mesaj:
                return "Bu çip numarası başka bir hayvana ait."
            if "PRIMARY" in mesaj:
                return "Bu kayıt zaten mevcut."
            return "Aynı bilgiyle başka bir kayıt var."
        if kod == 1451:
            return "Bu kayda bağlı başka kayıtlar olduğu için silinemez."
        if kod in (3819, 4025):
            return "Girilen değer kurallara uymuyor (CHECK kısıtı)."
        if kod in (2003, 1045, 1049):
            return "Veritabanına bağlanılamadı. XAMPP'te MySQL çalışıyor mu?"
        return f"Veritabanı hatası ({kod}): {mesaj}"
    return str(e)
