"""
Veteriner Klinik Yönetim ve Hasta Takip Sistemi — Flask uygulaması

Roller:
  Sahip      : üye olur, hayvan ekler, randevu alır/iptal eder, geçmişi ve borcunu görür
  Veteriner  : randevularını görür, muayene ve reçete girer, aşı uygular
  Admin      : veteriner/ilaç/tanım yönetimi, ödeme kaydı ve raporlar

Çalıştırma:  python app.py   ->   http://127.0.0.1:5000
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from functools import wraps

import pymysql
from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import config
from db import calistir, hata_mesaji, kapat, sorgu, yordam

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(kapat)


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def giris_gerekli(*roller):
    """Oturum açılmış ve (verildiyse) rolü uygun olmalı."""
    def dekorator(f):
        @wraps(f)
        def sarici(*args, **kwargs):
            if "kullanici_id" not in session:
                flash("Lütfen önce giriş yapın.", "uyari")
                return redirect(url_for("giris", next=request.path))
            if roller and session.get("rol") not in roller:
                abort(403)
            return f(*args, **kwargs)
        return sarici
    return dekorator


def sifre_hashle(sifre):
    return generate_password_hash(sifre, method="pbkdf2:sha256:100000")


def tarih_coz(metin):
    try:
        return datetime.strptime(metin, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def saat_metni(deger):
    """MySQL TIME (timedelta) değerini 'SS:DD' biçimine çevirir."""
    if deger is None:
        return ""
    if isinstance(deger, timedelta):
        dk = int(deger.total_seconds()) // 60
        return f"{dk // 60:02d}:{dk % 60:02d}"
    return str(deger)[:5]


def tum_saatler():
    bas = datetime.strptime(config.MESAI_BASLANGIC, "%H:%M")
    bit = datetime.strptime(config.MESAI_BITIS, "%H:%M")
    saatler = []
    while bas < bit:
        saatler.append(bas.strftime("%H:%M"))
        bas += timedelta(minutes=config.RANDEVU_DAKIKA)
    return saatler


def musait_saatler(veteriner_id, tarih):
    if tarih.weekday() == 6:  # pazar
        return []
    dolu = {saat_metni(r["Saat"]) for r in sorgu(
        "SELECT Saat FROM Randevu WHERE VeterinerID=%s AND Tarih=%s AND Durum<>'Iptal'",
        (veteriner_id, tarih))}
    simdi = datetime.now()
    sonuc = []
    for s in tum_saatler():
        if s in dolu:
            continue
        if tarih == simdi.date() and s <= simdi.strftime("%H:%M"):
            continue
        sonuc.append(s)
    return sonuc


def aktif_sahip_id():
    return session.get("sahip_id")


def aktif_veteriner_id():
    return session.get("veteriner_id")


def hayvan_erisim_kontrol(hayvan_id):
    """Sahip yalnızca kendi hayvanını görebilir; veteriner ve admin hepsini."""
    hayvan = sorgu("SELECT * FROM v_HayvanDetay WHERE HayvanID=%s", (hayvan_id,), tek=True)
    if not hayvan:
        abort(404)
    if session.get("rol") == "Sahip" and hayvan["SahipID"] != aktif_sahip_id():
        abort(403)
    return hayvan


@app.template_filter("tarih")
def f_tarih(d):
    if not d:
        return ""
    if isinstance(d, str):
        d = tarih_coz(d) or d
    return d.strftime("%d.%m.%Y") if hasattr(d, "strftime") else str(d)


@app.template_filter("saat")
def f_saat(s):
    return saat_metni(s)


@app.template_filter("tl")
def f_tl(x):
    x = Decimal(x or 0)
    metin = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} ₺"


@app.template_filter("yas")
def f_yas(d):
    if not d:
        return "-"
    gun = (date.today() - d).days
    if gun < 365:
        return f"{max(gun // 30, 0)} ay"
    return f"{gun // 365} yaş"


@app.context_processor
def sablon_degiskenleri():
    return {"bugun": date.today(), "rol": session.get("rol"),
            "ad_soyad": session.get("ad_soyad")}


@app.errorhandler(403)
def yasak(_e):
    return render_template("hata.html", kod=403, mesaj="Bu sayfaya erişim yetkiniz yok."), 403


@app.errorhandler(404)
def bulunamadi(_e):
    return render_template("hata.html", kod=404, mesaj="Aradığınız sayfa veya kayıt bulunamadı."), 404


@app.errorhandler(pymysql.err.OperationalError)
def db_hatasi(e):
    return render_template("hata.html", kod=500, mesaj=hata_mesaji(e)), 500


# ---------------------------------------------------------------------------
# Giriş / kayıt
# ---------------------------------------------------------------------------
@app.route("/")
def anasayfa():
    rol = session.get("rol")
    if rol == "Sahip":
        return redirect(url_for("sahip_panel"))
    if rol == "Veteriner":
        return redirect(url_for("veteriner_panel"))
    if rol == "Admin":
        return redirect(url_for("admin_panel"))
    return redirect(url_for("giris"))


@app.route("/giris", methods=["GET", "POST"])
def giris():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        sifre = request.form.get("sifre", "")
        k = sorgu("SELECT * FROM Kullanici WHERE Email=%s", (email,), tek=True)
        if not k or not check_password_hash(k["SifreHash"], sifre):
            flash("E-posta veya şifre hatalı.", "hata")
            return render_template("giris.html", email=email)
        if not k["Aktif"]:
            flash("Hesabınız pasif durumda. Klinikle iletişime geçin.", "hata")
            return render_template("giris.html", email=email)

        session.clear()
        session["kullanici_id"] = k["KullaniciID"]
        session["rol"] = k["Rol"]
        if k["Rol"] == "Sahip":
            s = sorgu("SELECT SahipID, Ad, Soyad FROM Sahip WHERE KullaniciID=%s",
                      (k["KullaniciID"],), tek=True)
            session["sahip_id"] = s["SahipID"] if s else None
            session["ad_soyad"] = f"{s['Ad']} {s['Soyad']}" if s else email
        elif k["Rol"] == "Veteriner":
            v = sorgu("SELECT VeterinerID, Ad, Soyad FROM Veteriner WHERE KullaniciID=%s",
                      (k["KullaniciID"],), tek=True)
            session["veteriner_id"] = v["VeterinerID"] if v else None
            session["ad_soyad"] = f"Vet. Hek. {v['Ad']} {v['Soyad']}" if v else email
        else:
            session["ad_soyad"] = "Klinik Yöneticisi"
        hedef = request.args.get("next")
        if hedef and hedef.startswith("/") and not hedef.startswith("//"):
            return redirect(hedef)
        return redirect(url_for("anasayfa"))
    return render_template("giris.html")


@app.route("/kayit", methods=["GET", "POST"])
def kayit():
    """Hayvan sahibi üyeliği. Telefon numarası resepsiyonda zaten kayıtlıysa
    yeni sahip açılmaz, mevcut sahip kaydı bu hesaba bağlanır."""
    if request.method == "POST":
        f = request.form
        ad, soyad = f.get("ad", "").strip(), f.get("soyad", "").strip()
        telefon = f.get("telefon", "").strip().replace(" ", "")
        email = f.get("email", "").strip().lower()
        sifre, sifre2 = f.get("sifre", ""), f.get("sifre2", "")
        adres = f.get("adres", "").strip() or None

        if not all([ad, soyad, telefon, email, sifre]):
            flash("Lütfen zorunlu alanları doldurun.", "hata")
        elif len(sifre) < 6:
            flash("Şifre en az 6 karakter olmalı.", "hata")
        elif sifre != sifre2:
            flash("Şifreler eşleşmiyor.", "hata")
        else:
            mevcut = sorgu("SELECT SahipID, KullaniciID FROM Sahip WHERE Telefon=%s",
                           (telefon,), tek=True)
            if mevcut and mevcut["KullaniciID"]:
                flash("Bu telefon numarasıyla zaten bir hesap açılmış.", "hata")
                return render_template("kayit.html", form=f)
            from db import get_db
            db = get_db()
            try:
                with db.cursor() as cur:
                    cur.execute("INSERT INTO Kullanici (Email, SifreHash, Rol) VALUES (%s,%s,'Sahip')",
                                (email, sifre_hashle(sifre)))
                    kid = cur.lastrowid
                    if mevcut:
                        cur.execute("""UPDATE Sahip SET KullaniciID=%s, Ad=%s, Soyad=%s,
                                       Email=%s, Adres=COALESCE(%s, Adres) WHERE SahipID=%s""",
                                    (kid, ad, soyad, email, adres, mevcut["SahipID"]))
                    else:
                        cur.execute("""INSERT INTO Sahip (KullaniciID, Ad, Soyad, Telefon, Email, Adres)
                                       VALUES (%s,%s,%s,%s,%s,%s)""",
                                    (kid, ad, soyad, telefon, email, adres))
                db.commit()
            except pymysql.err.MySQLError as e:
                db.rollback()
                flash(hata_mesaji(e), "hata")
                return render_template("kayit.html", form=f)
            if mevcut:
                flash("Hesabınız açıldı ve klinikteki kayıtlarınıza bağlandı. Giriş yapabilirsiniz.", "basari")
            else:
                flash("Hesabınız oluşturuldu. Giriş yapabilirsiniz.", "basari")
            return redirect(url_for("giris"))
        return render_template("kayit.html", form=f)
    return render_template("kayit.html", form={})


@app.route("/cikis")
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "bilgi")
    return redirect(url_for("giris"))


@app.route("/sifre", methods=["GET", "POST"])
@giris_gerekli()
def sifre_degistir():
    if request.method == "POST":
        k = sorgu("SELECT SifreHash FROM Kullanici WHERE KullaniciID=%s",
                  (session["kullanici_id"],), tek=True)
        eski, yeni, yeni2 = (request.form.get(x, "") for x in ("eski", "yeni", "yeni2"))
        if not check_password_hash(k["SifreHash"], eski):
            flash("Mevcut şifre hatalı.", "hata")
        elif len(yeni) < 6 or yeni != yeni2:
            flash("Yeni şifre en az 6 karakter olmalı ve iki alan aynı olmalı.", "hata")
        else:
            calistir("UPDATE Kullanici SET SifreHash=%s WHERE KullaniciID=%s",
                     (sifre_hashle(yeni), session["kullanici_id"]))
            flash("Şifreniz değiştirildi.", "basari")
            return redirect(url_for("anasayfa"))
    return render_template("sifre.html")


# ---------------------------------------------------------------------------
# JSON uç noktaları (JavaScript tarafından kullanılır)
# ---------------------------------------------------------------------------
@app.route("/api/irklar")
@giris_gerekli()
def api_irklar():
    tur = request.args.get("tur", type=int)
    return jsonify(sorgu("SELECT IrkID, IrkAdi FROM Irk WHERE TurID=%s ORDER BY IrkAdi", (tur,)))


@app.route("/api/musait-saatler")
@giris_gerekli()
def api_musait_saatler():
    vet = request.args.get("veteriner", type=int)
    tarih = tarih_coz(request.args.get("tarih"))
    if not vet or not tarih or tarih < date.today():
        return jsonify([])
    return jsonify(musait_saatler(vet, tarih))


# ---------------------------------------------------------------------------
# Ortak: hayvan detay, randevu iptal
# ---------------------------------------------------------------------------
@app.route("/hayvan/<int:hayvan_id>")
@giris_gerekli()
def hayvan_detay(hayvan_id):
    hayvan = hayvan_erisim_kontrol(hayvan_id)
    muayeneler = sorgu("""
        SELECT m.MuayeneID, r.RandevuID, r.Tarih, r.Saat, m.Sikayet, m.Teshis,
               CONCAT(v.Ad,' ',v.Soyad) AS Veteriner, mh.GenelToplam, mh.Kalan
        FROM Muayene m
        JOIN Randevu r   ON r.RandevuID = m.RandevuID
        JOIN Veteriner v ON v.VeterinerID = r.VeterinerID
        JOIN v_MuayeneHesap mh ON mh.MuayeneID = m.MuayeneID
        WHERE r.HayvanID=%s ORDER BY r.Tarih DESC, r.Saat DESC""", (hayvan_id,))
    receteler = {}
    if muayeneler:
        ids = [m["MuayeneID"] for m in muayeneler]
        yer = ",".join(["%s"] * len(ids))
        for rc in sorgu(f"""SELECT rc.MuayeneID, il.IlacAdi, il.Birim, rc.Miktar, rc.Doz
                            FROM Recete rc JOIN Ilac il ON il.IlacID = rc.IlacID
                            WHERE rc.MuayeneID IN ({yer})""", ids):
            receteler.setdefault(rc["MuayeneID"], []).append(rc)
    asilar = sorgu("""
        SELECT au.*, a.AsiAdi, CONCAT(v.Ad,' ',v.Soyad) AS Veteriner,
               DATEDIFF(au.SonrakiTarih, CURDATE()) AS KalanGun
        FROM AsiUygulama au
        JOIN Asi a ON a.AsiID = au.AsiID
        JOIN Veteriner v ON v.VeterinerID = au.VeterinerID
        WHERE au.HayvanID=%s ORDER BY au.UygulamaTarihi DESC""", (hayvan_id,))
    takvim = sorgu("SELECT * FROM v_AsiTakvimi WHERE HayvanID=%s ORDER BY SonrakiTarih", (hayvan_id,))
    randevular = sorgu("""SELECT * FROM v_RandevuDetay WHERE HayvanID=%s AND Durum='Planlandi'
                          ORDER BY Tarih, Saat""", (hayvan_id,))
    return render_template("hayvan_detay.html", h=hayvan, muayeneler=muayeneler,
                           receteler=receteler, asilar=asilar, takvim=takvim,
                           randevular=randevular)


@app.route("/randevu/<int:randevu_id>/iptal", methods=["POST"])
@giris_gerekli("Sahip", "Veteriner", "Admin")
def randevu_iptal(randevu_id):
    r = sorgu("SELECT * FROM v_RandevuDetay WHERE RandevuID=%s", (randevu_id,), tek=True)
    if not r:
        abort(404)
    rol = session["rol"]
    if (rol == "Sahip" and r["SahipID"] != aktif_sahip_id()) or \
       (rol == "Veteriner" and r["VeterinerID"] != aktif_veteriner_id()):
        abort(403)
    if r["Durum"] != "Planlandi":
        flash("Yalnızca planlanmış randevular iptal edilebilir.", "uyari")
    else:
        calistir("UPDATE Randevu SET Durum='Iptal' WHERE RandevuID=%s", (randevu_id,))
        flash(f"{r['HayvanAdi']} için {r['Tarih']:%d.%m.%Y} tarihli randevu iptal edildi.", "basari")
    return redirect(request.referrer or url_for("anasayfa"))


# ---------------------------------------------------------------------------
# SAHİP
# ---------------------------------------------------------------------------
@app.route("/sahip")
@giris_gerekli("Sahip")
def sahip_panel():
    sid = aktif_sahip_id()
    hayvanlar = sorgu("""SELECT * FROM v_HayvanDetay WHERE SahipID=%s ORDER BY HayvanAdi""", (sid,))
    randevular = sorgu("""SELECT * FROM v_RandevuDetay
                          WHERE SahipID=%s AND Durum='Planlandi' AND Tarih>=CURDATE()
                          ORDER BY Tarih, Saat""", (sid,))
    asilar = sorgu("""SELECT * FROM v_AsiTakvimi WHERE SahipID=%s AND KalanGun<=30
                      ORDER BY KalanGun""", (sid,))
    borc = sorgu("""SELECT IFNULL(SUM(mh.Kalan),0) AS Toplam FROM v_MuayeneHesap mh
                    JOIN v_RandevuDetay r ON r.RandevuID = mh.RandevuID
                    WHERE r.SahipID=%s AND mh.Kalan>0""", (sid,), tek=True)["Toplam"]
    return render_template("sahip/panel.html", hayvanlar=hayvanlar, randevular=randevular,
                           asilar=asilar, borc=borc)


def hayvan_formu_kaydet(hayvan_id=None):
    f = request.form
    ad = f.get("ad", "").strip()
    irk = f.get("irk", type=int)
    cinsiyet = f.get("cinsiyet")
    dogum = tarih_coz(f.get("dogum")) if f.get("dogum") else None
    chip = f.get("chip", "").strip() or None
    if not ad or not irk or cinsiyet not in ("E", "D"):
        flash("Ad, ırk ve cinsiyet zorunludur.", "hata")
        return None
    if dogum and dogum > date.today():
        flash("Doğum tarihi gelecekte olamaz.", "hata")
        return None
    try:
        if hayvan_id:
            calistir("""UPDATE Hayvan SET IrkID=%s, Ad=%s, DogumTarihi=%s, Cinsiyet=%s, ChipNo=%s
                        WHERE HayvanID=%s AND SahipID=%s""",
                     (irk, ad, dogum, cinsiyet, chip, hayvan_id, aktif_sahip_id()))
            return hayvan_id
        return calistir("""INSERT INTO Hayvan (SahipID, IrkID, Ad, DogumTarihi, Cinsiyet, ChipNo)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                        (aktif_sahip_id(), irk, ad, dogum, cinsiyet, chip))
    except pymysql.err.MySQLError as e:
        flash(hata_mesaji(e), "hata")
        return None


@app.route("/sahip/hayvan/ekle", methods=["GET", "POST"])
@giris_gerekli("Sahip")
def hayvan_ekle():
    if request.method == "POST":
        hid = hayvan_formu_kaydet()
        if hid:
            flash("Hayvan eklendi.", "basari")
            return redirect(url_for("hayvan_detay", hayvan_id=hid))
    turler = sorgu("SELECT * FROM Tur ORDER BY TurAdi")
    return render_template("sahip/hayvan_form.html", turler=turler, h=None, form=request.form)


@app.route("/sahip/hayvan/<int:hayvan_id>/duzenle", methods=["GET", "POST"])
@giris_gerekli("Sahip")
def hayvan_duzenle(hayvan_id):
    h = hayvan_erisim_kontrol(hayvan_id)
    if request.method == "POST":
        if hayvan_formu_kaydet(hayvan_id):
            flash("Hayvan bilgileri güncellendi.", "basari")
            return redirect(url_for("hayvan_detay", hayvan_id=hayvan_id))
    turler = sorgu("SELECT * FROM Tur ORDER BY TurAdi")
    return render_template("sahip/hayvan_form.html", turler=turler, h=h, form=request.form)


@app.route("/sahip/hayvan/<int:hayvan_id>/sil", methods=["POST"])
@giris_gerekli("Sahip")
def hayvan_sil(hayvan_id):
    hayvan_erisim_kontrol(hayvan_id)
    try:
        calistir("DELETE FROM Hayvan WHERE HayvanID=%s AND SahipID=%s", (hayvan_id, aktif_sahip_id()))
        flash("Hayvan kaydı silindi.", "basari")
        return redirect(url_for("sahip_panel"))
    except pymysql.err.MySQLError as e:
        if e.args and e.args[0] == 1451:
            flash("Bu hayvanın randevu, muayene veya aşı geçmişi olduğu için silinemez.", "hata")
        else:
            flash(hata_mesaji(e), "hata")
        return redirect(url_for("hayvan_detay", hayvan_id=hayvan_id))


@app.route("/sahip/randevu", methods=["GET", "POST"])
@giris_gerekli("Sahip")
def randevu_al():
    sid = aktif_sahip_id()
    hayvanlar = sorgu("SELECT * FROM v_HayvanDetay WHERE SahipID=%s ORDER BY HayvanAdi", (sid,))
    veterinerler = sorgu("SELECT * FROM Veteriner ORDER BY Ad, Soyad")
    if request.method == "POST":
        f = request.form
        hayvan = f.get("hayvan", type=int)
        vet = f.get("veteriner", type=int)
        tarih = tarih_coz(f.get("tarih"))
        saat = f.get("saat", "")
        notu = f.get("not", "").strip() or None
        if hayvan not in {h["HayvanID"] for h in hayvanlar}:
            flash("Lütfen kendi hayvanlarınızdan birini seçin.", "hata")
        elif not vet or not tarih or not saat:
            flash("Veteriner, tarih ve saat seçmelisiniz.", "hata")
        elif saat not in musait_saatler(vet, tarih):
            flash("Seçilen saat artık müsait değil. Lütfen başka bir saat seçin.", "hata")
        else:
            try:
                calistir("""INSERT INTO Randevu (HayvanID, VeterinerID, Tarih, Saat, SahipNotu)
                            VALUES (%s,%s,%s,%s,%s)""", (hayvan, vet, tarih, saat + ":00", notu))
                flash("Randevunuz oluşturuldu.", "basari")
                return redirect(url_for("sahip_randevular"))
            except pymysql.err.MySQLError as e:
                flash(hata_mesaji(e), "hata")
    secili_hayvan = request.args.get("hayvan", type=int)
    return render_template("sahip/randevu_al.html", hayvanlar=hayvanlar,
                           veterinerler=veterinerler, secili_hayvan=secili_hayvan,
                           form=request.form)


@app.route("/sahip/randevular")
@giris_gerekli("Sahip")
def sahip_randevular():
    randevular = sorgu("""SELECT * FROM v_RandevuDetay WHERE SahipID=%s
                          ORDER BY (Durum='Planlandi') DESC, Tarih DESC, Saat DESC""",
                       (aktif_sahip_id(),))
    return render_template("sahip/randevular.html", randevular=randevular)


@app.route("/sahip/odemeler")
@giris_gerekli("Sahip")
def sahip_odemeler():
    sid = aktif_sahip_id()
    hesaplar = sorgu("""SELECT mh.*, r.Tarih, r.HayvanAdi, r.VeterinerAdSoyad
                        FROM v_MuayeneHesap mh
                        JOIN v_RandevuDetay r ON r.RandevuID = mh.RandevuID
                        WHERE r.SahipID=%s ORDER BY r.Tarih DESC""", (sid,))
    odemeler = sorgu("""SELECT o.*, r.HayvanAdi FROM Odeme o
                        JOIN Muayene m ON m.MuayeneID = o.MuayeneID
                        JOIN v_RandevuDetay r ON r.RandevuID = m.RandevuID
                        WHERE r.SahipID=%s ORDER BY o.OdemeTarihi DESC""", (sid,))
    return render_template("sahip/odemeler.html", hesaplar=hesaplar, odemeler=odemeler)


@app.route("/sahip/profil", methods=["GET", "POST"])
@giris_gerekli("Sahip")
def sahip_profil():
    sid = aktif_sahip_id()
    if request.method == "POST":
        f = request.form
        try:
            calistir("""UPDATE Sahip SET Ad=%s, Soyad=%s, Telefon=%s, Adres=%s WHERE SahipID=%s""",
                     (f["ad"].strip(), f["soyad"].strip(), f["telefon"].strip().replace(" ", ""),
                      f.get("adres", "").strip() or None, sid))
            session["ad_soyad"] = f"{f['ad'].strip()} {f['soyad'].strip()}"
            flash("Bilgileriniz güncellendi.", "basari")
        except pymysql.err.MySQLError as e:
            flash(hata_mesaji(e), "hata")
    s = sorgu("SELECT * FROM Sahip WHERE SahipID=%s", (sid,), tek=True)
    return render_template("sahip/profil.html", s=s)


# ---------------------------------------------------------------------------
# VETERİNER
# ---------------------------------------------------------------------------
@app.route("/veteriner")
@giris_gerekli("Veteriner")
def veteriner_panel():
    vid = aktif_veteriner_id()
    bugunku = sorgu("""SELECT * FROM v_RandevuDetay WHERE VeterinerID=%s AND Tarih=CURDATE()
                     AND Durum<>'Iptal' ORDER BY Saat""", (vid,))
    yaklasan = sorgu("""SELECT * FROM v_RandevuDetay WHERE VeterinerID=%s AND Tarih>CURDATE()
                        AND Durum='Planlandi' ORDER BY Tarih, Saat LIMIT 10""", (vid,))
    bekleyen = sorgu("""SELECT * FROM v_RandevuDetay WHERE VeterinerID=%s AND Tarih<CURDATE()
                        AND Durum='Planlandi' ORDER BY Tarih, Saat""", (vid,))
    asilar = sorgu("SELECT * FROM v_AsiTakvimi WHERE KalanGun<=30 ORDER BY KalanGun")
    istat = sorgu("""SELECT COUNT(*) AS Toplam,
                            SUM(MONTH(r.Tarih)=MONTH(CURDATE()) AND YEAR(r.Tarih)=YEAR(CURDATE())) AS BuAy
                     FROM Muayene m JOIN Randevu r ON r.RandevuID=m.RandevuID
                     WHERE r.VeterinerID=%s""", (vid,), tek=True)
    kritik = sorgu("SELECT * FROM v_KritikStok")
    return render_template("veteriner/panel.html", bugunku=bugunku, yaklasan=yaklasan,
                           bekleyen=bekleyen, asilar=asilar, istat=istat, kritik=kritik)


@app.route("/veteriner/randevular")
@giris_gerekli("Veteriner")
def veteriner_randevular():
    durum = request.args.get("durum", "Planlandi")
    params = [aktif_veteriner_id()]
    sql = "SELECT * FROM v_RandevuDetay WHERE VeterinerID=%s"
    if durum in ("Planlandi", "Tamamlandi", "Iptal"):
        sql += " AND Durum=%s"
        params.append(durum)
    sql += " ORDER BY Tarih DESC, Saat DESC" if durum != "Planlandi" else " ORDER BY Tarih, Saat"
    return render_template("veteriner/randevular.html", randevular=sorgu(sql, params), durum=durum)


def veteriner_randevusu(randevu_id):
    r = sorgu("SELECT * FROM v_RandevuDetay WHERE RandevuID=%s", (randevu_id,), tek=True)
    if not r:
        abort(404)
    if r["VeterinerID"] != aktif_veteriner_id():
        abort(403)
    return r


@app.route("/veteriner/muayene/<int:randevu_id>", methods=["GET", "POST"])
@giris_gerekli("Veteriner")
def muayene(randevu_id):
    r = veteriner_randevusu(randevu_id)
    if request.method == "POST":
        if r["Durum"] == "Iptal":
            flash("İptal edilmiş randevu için muayene girilemez.", "hata")
        else:
            f = request.form
            try:
                ucret = Decimal(f.get("ucret", "0").replace(",", ".") or "0")
                yordam("sp_MuayeneKaydet", (randevu_id, f.get("sikayet", "").strip() or None,
                                            f.get("teshis", "").strip() or None, ucret))
                flash("Muayene kaydedildi, randevu tamamlandı olarak işaretlendi.", "basari")
            except (pymysql.err.MySQLError, ArithmeticError) as e:
                flash(hata_mesaji(e) if isinstance(e, pymysql.err.MySQLError)
                      else "Ücret geçerli bir sayı olmalı.", "hata")
        return redirect(url_for("muayene", randevu_id=randevu_id))

    m = sorgu("SELECT * FROM Muayene WHERE RandevuID=%s", (randevu_id,), tek=True)
    recete, hesap = [], None
    if m:
        recete = sorgu("""SELECT rc.*, il.IlacAdi, il.Birim, rc.Miktar*rc.BirimFiyat AS Tutar
                          FROM Recete rc JOIN Ilac il ON il.IlacID=rc.IlacID
                          WHERE rc.MuayeneID=%s ORDER BY il.IlacAdi""", (m["MuayeneID"],))
        hesap = sorgu("SELECT * FROM v_MuayeneHesap WHERE MuayeneID=%s", (m["MuayeneID"],), tek=True)
    ilaclar = sorgu("SELECT * FROM Ilac ORDER BY IlacAdi")
    gecmis = sorgu("""SELECT r.Tarih, m.Teshis, CONCAT(v.Ad,' ',v.Soyad) AS Veteriner
                      FROM Muayene m JOIN Randevu r ON r.RandevuID=m.RandevuID
                      JOIN Veteriner v ON v.VeterinerID=r.VeterinerID
                      WHERE r.HayvanID=%s AND r.RandevuID<>%s ORDER BY r.Tarih DESC LIMIT 5""",
                   (r["HayvanID"], randevu_id))
    return render_template("veteriner/muayene.html", r=r, m=m, recete=recete, hesap=hesap,
                           ilaclar=ilaclar, gecmis=gecmis)


@app.route("/veteriner/muayene/<int:randevu_id>/recete", methods=["POST"])
@giris_gerekli("Veteriner")
def recete_ekle(randevu_id):
    veteriner_randevusu(randevu_id)
    m = sorgu("SELECT MuayeneID FROM Muayene WHERE RandevuID=%s", (randevu_id,), tek=True)
    if not m:
        flash("Reçete yazmadan önce muayene bilgilerini kaydedin.", "uyari")
        return redirect(url_for("muayene", randevu_id=randevu_id))
    ilac_id = request.form.get("ilac", type=int)
    miktar = request.form.get("miktar", type=int)
    doz = request.form.get("doz", "").strip() or None
    ilac = sorgu("SELECT * FROM Ilac WHERE IlacID=%s", (ilac_id,), tek=True)
    if not ilac or not miktar or miktar <= 0:
        flash("İlaç ve pozitif bir miktar seçin.", "hata")
    else:
        try:
            calistir("""INSERT INTO Recete (MuayeneID, IlacID, Miktar, Doz, BirimFiyat)
                        VALUES (%s,%s,%s,%s,%s)""",
                     (m["MuayeneID"], ilac_id, miktar, doz, ilac["BirimFiyat"]))
            flash(f"{ilac['IlacAdi']} reçeteye eklendi.", "basari")
        except pymysql.err.MySQLError as e:
            flash(hata_mesaji(e) if e.args[0] != 1062 else
                  "Bu ilaç zaten reçetede. Miktarı değiştirmek için önce çıkarın.", "hata")
    return redirect(url_for("muayene", randevu_id=randevu_id))


@app.route("/veteriner/muayene/<int:randevu_id>/recete/<int:ilac_id>/sil", methods=["POST"])
@giris_gerekli("Veteriner")
def recete_sil(randevu_id, ilac_id):
    veteriner_randevusu(randevu_id)
    m = sorgu("SELECT MuayeneID FROM Muayene WHERE RandevuID=%s", (randevu_id,), tek=True)
    if m:
        calistir("DELETE FROM Recete WHERE MuayeneID=%s AND IlacID=%s", (m["MuayeneID"], ilac_id))
        flash("İlaç reçeteden çıkarıldı, stok geri eklendi.", "basari")
    return redirect(url_for("muayene", randevu_id=randevu_id))


@app.route("/veteriner/asi", methods=["GET", "POST"])
@giris_gerekli("Veteriner")
def asi_uygula():
    if request.method == "POST":
        f = request.form
        hayvan = f.get("hayvan", type=int)
        asi = f.get("asi", type=int)
        tarih = tarih_coz(f.get("tarih"))
        if not hayvan or not asi or not tarih:
            flash("Hayvan, aşı ve tarih zorunludur.", "hata")
        elif tarih > date.today():
            flash("Uygulama tarihi gelecekte olamaz.", "hata")
        else:
            try:
                yordam("sp_AsiUygula", (hayvan, asi, aktif_veteriner_id(), tarih,
                                        f.get("notlar", "").strip() or None))
                flash("Aşı kaydı eklendi.", "basari")
                if f.get("geri") == "hayvan":
                    return redirect(url_for("hayvan_detay", hayvan_id=hayvan))
                return redirect(url_for("asi_uygula"))
            except pymysql.err.MySQLError as e:
                flash(hata_mesaji(e), "hata")
    hayvanlar = sorgu("SELECT * FROM v_HayvanDetay ORDER BY HayvanAdi")
    asilar = sorgu("SELECT * FROM Asi ORDER BY AsiAdi")
    son = sorgu("""SELECT au.*, h.Ad AS HayvanAdi, a.AsiAdi, CONCAT(v.Ad,' ',v.Soyad) AS Veteriner
                   FROM AsiUygulama au JOIN Hayvan h ON h.HayvanID=au.HayvanID
                   JOIN Asi a ON a.AsiID=au.AsiID JOIN Veteriner v ON v.VeterinerID=au.VeterinerID
                   ORDER BY au.UygulamaTarihi DESC, au.UygulamaID DESC LIMIT 15""")
    return render_template("veteriner/asi.html", hayvanlar=hayvanlar, asilar=asilar, son=son,
                           secili_hayvan=request.args.get("hayvan", type=int))


@app.route("/hastalar")
@giris_gerekli("Veteriner", "Admin")
def hastalar():
    q = request.args.get("q", "").strip()
    sql = "SELECT * FROM v_HayvanDetay"
    params = []
    if q:
        sql += """ WHERE HayvanAdi LIKE %s OR SahipAdSoyad LIKE %s OR SahipTelefon LIKE %s
                   OR ChipNo LIKE %s"""
        params = [f"%{q}%"] * 4
    sql += " ORDER BY HayvanAdi"
    return render_template("hastalar.html", hayvanlar=sorgu(sql, params), q=q)


# ---------------------------------------------------------------------------
# ADMIN
# ---------------------------------------------------------------------------
@app.route("/admin")
@giris_gerekli("Admin")
def admin_panel():
    sayilar = sorgu("""SELECT (SELECT COUNT(*) FROM Sahip) AS Sahip,
                              (SELECT COUNT(*) FROM Hayvan) AS Hayvan,
                              (SELECT COUNT(*) FROM Veteriner) AS Veteriner,
                              (SELECT COUNT(*) FROM Randevu WHERE Durum='Planlandi'
                                      AND Tarih>=CURDATE()) AS Bekleyen""", tek=True)
    yil = request.args.get("yil", date.today().year, type=int)
    gelir = yordam("sp_AylikGelir", (yil,))
    vet_istat = sorgu("""
        SELECT CONCAT(v.Ad,' ',v.Soyad) AS Veteriner, v.Uzmanlik,
               COUNT(m.MuayeneID) AS MuayeneSayisi, IFNULL(SUM(m.Ucret),0) AS ToplamUcret
        FROM Veteriner v
        LEFT JOIN Randevu r ON r.VeterinerID = v.VeterinerID
        LEFT JOIN Muayene m ON m.RandevuID = r.RandevuID
        GROUP BY v.VeterinerID, v.Ad, v.Soyad, v.Uzmanlik ORDER BY MuayeneSayisi DESC""")
    kritik = sorgu("SELECT * FROM v_KritikStok")
    asilar = sorgu("SELECT * FROM v_AsiTakvimi WHERE KalanGun<=30 ORDER BY KalanGun")
    borclular = sorgu("""
        SELECT r.SahipID, r.SahipAdSoyad, r.SahipTelefon, SUM(mh.Kalan) AS Borc
        FROM v_MuayeneHesap mh JOIN v_RandevuDetay r ON r.RandevuID = mh.RandevuID
        GROUP BY r.SahipID, r.SahipAdSoyad, r.SahipTelefon HAVING Borc > 0 ORDER BY Borc DESC""")
    en_cok = sorgu("""SELECT il.IlacAdi, COUNT(*) AS Sayi, SUM(rc.Miktar) AS Miktar
                      FROM Recete rc JOIN Ilac il ON il.IlacID = rc.IlacID
                      GROUP BY il.IlacID, il.IlacAdi ORDER BY Sayi DESC LIMIT 5""")
    gelir_max = max([g["Gelir"] for g in gelir] or [1])
    return render_template("admin/panel.html", sayilar=sayilar, gelir=gelir, yil=yil,
                           gelir_max=gelir_max, vet_istat=vet_istat, kritik=kritik,
                           asilar=asilar, borclular=borclular, en_cok=en_cok)


@app.route("/admin/veterinerler", methods=["GET", "POST"])
@giris_gerekli("Admin")
def admin_veterinerler():
    if request.method == "POST":
        f = request.form
        from db import get_db
        db = get_db()
        try:
            if len(f.get("sifre", "")) < 6:
                raise ValueError("Şifre en az 6 karakter olmalı.")
            with db.cursor() as cur:
                cur.execute("INSERT INTO Kullanici (Email, SifreHash, Rol) VALUES (%s,%s,'Veteriner')",
                            (f["email"].strip().lower(), sifre_hashle(f["sifre"])))
                cur.execute("""INSERT INTO Veteriner (KullaniciID, Ad, Soyad, Uzmanlik, Telefon)
                               VALUES (%s,%s,%s,%s,%s)""",
                            (cur.lastrowid, f["ad"].strip(), f["soyad"].strip(),
                             f["uzmanlik"].strip(), f.get("telefon", "").strip() or None))
            db.commit()
            flash("Veteriner ve giriş hesabı oluşturuldu.", "basari")
            return redirect(url_for("admin_veterinerler"))
        except (pymysql.err.MySQLError, ValueError) as e:
            db.rollback()
            flash(hata_mesaji(e), "hata")
    vetler = sorgu("""SELECT v.*, k.Email, k.Aktif,
                         (SELECT COUNT(*) FROM Randevu r WHERE r.VeterinerID=v.VeterinerID
                           AND r.Durum='Planlandi' AND r.Tarih>=CURDATE()) AS Bekleyen
                      FROM Veteriner v LEFT JOIN Kullanici k ON k.KullaniciID=v.KullaniciID
                      ORDER BY v.Ad""")
    return render_template("admin/veterinerler.html", vetler=vetler)


@app.route("/admin/kullanici/<int:kid>/durum", methods=["POST"])
@giris_gerekli("Admin")
def kullanici_durum(kid):
    if kid == session["kullanici_id"]:
        flash("Kendi hesabınızı pasif yapamazsınız.", "hata")
    else:
        calistir("UPDATE Kullanici SET Aktif = 1 - Aktif WHERE KullaniciID=%s", (kid,))
        flash("Hesap durumu değiştirildi.", "basari")
    return redirect(request.referrer or url_for("admin_panel"))


@app.route("/admin/sahipler", methods=["GET", "POST"])
@giris_gerekli("Admin")
def admin_sahipler():
    if request.method == "POST":
        f = request.form
        try:
            calistir("""INSERT INTO Sahip (Ad, Soyad, Telefon, Email, Adres) VALUES (%s,%s,%s,%s,%s)""",
                     (f["ad"].strip(), f["soyad"].strip(), f["telefon"].strip().replace(" ", ""),
                      f.get("email", "").strip() or None, f.get("adres", "").strip() or None))
            flash("Sahip kaydı eklendi. Aynı telefonla üye olursa kayıt hesabına bağlanır.", "basari")
            return redirect(url_for("admin_sahipler"))
        except pymysql.err.MySQLError as e:
            flash(hata_mesaji(e), "hata")
    sahipler = sorgu("""SELECT s.*, k.Aktif, (SELECT COUNT(*) FROM Hayvan h WHERE h.SahipID=s.SahipID) AS HayvanSayisi
                        FROM Sahip s LEFT JOIN Kullanici k ON k.KullaniciID=s.KullaniciID
                        ORDER BY s.Ad, s.Soyad""")
    return render_template("admin/sahipler.html", sahipler=sahipler)


@app.route("/admin/ilaclar", methods=["GET", "POST"])
@giris_gerekli("Admin")
def admin_ilaclar():
    if request.method == "POST":
        f = request.form
        try:
            calistir("""INSERT INTO Ilac (IlacAdi, Birim, StokMiktari, KritikSeviye, BirimFiyat)
                        VALUES (%s,%s,%s,%s,%s)""",
                     (f["ad"].strip(), f["birim"].strip(), int(f["stok"]), int(f["kritik"]),
                      Decimal(f["fiyat"].replace(",", "."))))
            flash("İlaç eklendi.", "basari")
            return redirect(url_for("admin_ilaclar"))
        except (pymysql.err.MySQLError, ValueError, ArithmeticError) as e:
            flash(hata_mesaji(e) if isinstance(e, pymysql.err.MySQLError)
                  else "Sayısal alanları kontrol edin.", "hata")
    ilaclar = sorgu("SELECT *, StokMiktari<=KritikSeviye AS Kritik FROM Ilac ORDER BY IlacAdi")
    return render_template("admin/ilaclar.html", ilaclar=ilaclar)


@app.route("/admin/ilac/<int:ilac_id>/guncelle", methods=["POST"])
@giris_gerekli("Admin")
def ilac_guncelle(ilac_id):
    f = request.form
    try:
        ekle = int(f.get("ekle") or 0)
        fiyat = Decimal(f["fiyat"].replace(",", "."))
        kritik = int(f["kritik"])
        calistir("""UPDATE Ilac SET StokMiktari=StokMiktari+%s, BirimFiyat=%s, KritikSeviye=%s
                    WHERE IlacID=%s""", (ekle, fiyat, kritik, ilac_id))
        flash("İlaç güncellendi.", "basari")
    except (pymysql.err.MySQLError, ValueError, ArithmeticError, KeyError) as e:
        flash(hata_mesaji(e) if isinstance(e, pymysql.err.MySQLError)
              else "Sayısal alanları kontrol edin.", "hata")
    return redirect(url_for("admin_ilaclar"))


@app.route("/admin/odemeler", methods=["GET", "POST"])
@giris_gerekli("Admin")
def admin_odemeler():
    if request.method == "POST":
        f = request.form
        try:
            calistir("""INSERT INTO Odeme (MuayeneID, Tutar, OdemeTarihi, Yontem)
                        VALUES (%s,%s,%s,%s)""",
                     (int(f["muayene"]), Decimal(f["tutar"].replace(",", ".")),
                      tarih_coz(f.get("tarih")) or date.today(), f["yontem"]))
            flash("Ödeme kaydedildi.", "basari")
            return redirect(url_for("admin_odemeler"))
        except (pymysql.err.MySQLError, ValueError, ArithmeticError, KeyError) as e:
            flash(hata_mesaji(e) if isinstance(e, pymysql.err.MySQLError)
                  else "Tutarı kontrol edin.", "hata")
    acik = sorgu("""SELECT mh.*, r.Tarih, r.HayvanAdi, r.SahipAdSoyad, r.VeterinerAdSoyad
                    FROM v_MuayeneHesap mh JOIN v_RandevuDetay r ON r.RandevuID = mh.RandevuID
                    WHERE mh.Kalan > 0 ORDER BY r.Tarih""")
    odemeler = sorgu("""SELECT o.*, r.HayvanAdi, r.SahipAdSoyad FROM Odeme o
                        JOIN Muayene m ON m.MuayeneID = o.MuayeneID
                        JOIN v_RandevuDetay r ON r.RandevuID = m.RandevuID
                        ORDER BY o.OdemeTarihi DESC, o.OdemeID DESC LIMIT 30""")
    return render_template("admin/odemeler.html", acik=acik, odemeler=odemeler,
                           secili=request.args.get("muayene", type=int))


@app.route("/admin/randevular")
@giris_gerekli("Admin")
def admin_randevular():
    tarih = tarih_coz(request.args.get("tarih"))
    sql, params = "SELECT * FROM v_RandevuDetay", []
    if tarih:
        sql += " WHERE Tarih=%s"
        params.append(tarih)
    sql += " ORDER BY Tarih DESC, Saat DESC LIMIT 100"
    return render_template("admin/randevular.html", randevular=sorgu(sql, params), tarih=tarih)


@app.route("/admin/tanimlar", methods=["GET", "POST"])
@giris_gerekli("Admin")
def admin_tanimlar():
    if request.method == "POST":
        f = request.form
        tip = f.get("tip")
        try:
            if tip == "tur":
                calistir("INSERT INTO Tur (TurAdi) VALUES (%s)", (f["ad"].strip(),))
            elif tip == "irk":
                calistir("INSERT INTO Irk (TurID, IrkAdi) VALUES (%s,%s)", (int(f["tur"]), f["ad"].strip()))
            elif tip == "asi":
                calistir("INSERT INTO Asi (AsiAdi, GecerlilikGun) VALUES (%s,%s)",
                         (f["ad"].strip(), int(f["gun"])))
            flash("Tanım eklendi.", "basari")
        except (pymysql.err.MySQLError, ValueError, KeyError) as e:
            flash(hata_mesaji(e) if isinstance(e, pymysql.err.MySQLError)
                  else "Alanları kontrol edin.", "hata")
        return redirect(url_for("admin_tanimlar"))
    turler = sorgu("""SELECT t.*, GROUP_CONCAT(i.IrkAdi ORDER BY i.IrkAdi SEPARATOR ', ') AS Irklar
                      FROM Tur t LEFT JOIN Irk i ON i.TurID=t.TurID GROUP BY t.TurID, t.TurAdi
                      ORDER BY t.TurAdi""")
    asilar = sorgu("SELECT * FROM Asi ORDER BY AsiAdi")
    return render_template("admin/tanimlar.html", turler=turler, asilar=asilar)


if __name__ == "__main__":
    app.run(debug=True)
