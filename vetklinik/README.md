# VetKlinik — Veteriner Klinik Yönetim ve Hasta Takip Sistemi

BLM3001 Veritabanı Yönetim Sistemleri dersi projesi (Grup 13).
MySQL/MariaDB veritabanı + Python Flask web uygulaması.

## Klasör yapısı

```
vetklinik/
├── app.py                 Flask uygulaması (tüm sayfalar ve iş kuralları)
├── db.py                  MySQL bağlantı yardımcıları (PyMySQL)
├── config.py              Veritabanı ayarları (host, kullanıcı, şifre)
├── init_db.py             Veritabanını tek komutla kurar
├── requirements.txt
├── sql/
│   ├── 01_tablolar.sql            DDL: veritabanı + 13 tablo + indeksler
│   ├── 02_ornek_veri.sql          DML: örnek veriler (INSERT)
│   ├── 03_view_trigger_yordam.sql 5 view, 7 trigger, 3 saklı yordam
│   └── 04_ornek_sorgular.sql      Rapor için örnek DDL/DML sorguları (isteğe bağlı)
├── templates/             HTML şablonları (sahip/, veteriner/, admin/)
└── static/                css/style.css, js/app.js
```

## Kurulum (Windows + XAMPP)

1. **XAMPP Control Panel**'den **MySQL**'i başlatın (Apache gerekmez).
2. Python 3.10+ kurulu olsun. Bu klasörde bir terminal açıp:
   ```
   pip install -r requirements.txt
   ```
3. Veritabanını kurun (iki yoldan biri):
   - **Kolay yol:** `python init_db.py`
   - **Workbench / phpMyAdmin ile:** `sql/01_tablolar.sql`, `sql/02_ornek_veri.sql`,
     `sql/03_view_trigger_yordam.sql` dosyalarını **bu sırayla** çalıştırın.

   > Dikkat: 01 dosyası `vetklinik` veritabanını silip baştan oluşturur.
   > 03 dosyası 02'den SONRA çalışmalı (trigger'lar stok düşürdüğü için).

4. Uygulamayı başlatın:
   ```
   python app.py
   ```
   Tarayıcıda **http://127.0.0.1:5000** adresini açın.

MySQL şifreniz boş değilse `config.py` içindeki `DB_PASSWORD` değerini değiştirin.

## Demo hesaplar (hepsinin şifresi: `123456`)

| Rol | E-posta |
|---|---|
| Hayvan sahibi | ayse.yilmaz@mail.com (3 hayvanı var), selin.aydin@mail.com (borcu var) |
| Veteriner | ahmet.korkmaz@vetklinik.com, fatma.yildiz@vetklinik.com, murat.aksoy@vetklinik.com, deniz.polat@vetklinik.com |
| Yönetici | admin@vetklinik.com |

Emre Çelik'in uygulama hesabı yoktur (resepsiyon kaydı). `05398889900` telefonuyla
üye olunursa yeni sahip açılmaz, mevcut kayıt ve hayvanı (Sarı) hesaba bağlanır.

## Özellikler

**Hayvan sahibi:** üye olma, hayvan ekleme/düzenleme/silme, veteriner ve tarih seçip
yalnızca boş saatlerden randevu alma, randevu iptali, muayene–reçete–aşı geçmişi,
aşı hatırlatmaları, ödeme ve borç durumu, profil ve şifre değiştirme.

**Veteriner:** günlük ve yaklaşan randevular, muayene girme/güncelleme
(`sp_MuayeneKaydet`), reçete yazma (stok trigger ile düşer), aşı uygulama
(`sp_AsiUygula`, sonraki tarih otomatik), hasta arama, aşısı yaklaşan hastalar.

**Yönetici:** aylık gelir (`sp_AylikGelir`), veteriner başına muayene, kritik stok,
borçlular, aşısı yaklaşanlar; ödeme alma, veteriner hesabı açma, ilaç stoğu,
tür/ırk/aşı tanımları, hesap aktif/pasif yapma.

## Veritabanı tarafında sağlanan kurallar

- Aynı veterinere aynı tarih/saatte ikinci aktif randevu verilemez
  (`UNIQUE (VeterinerID, Tarih, Saat, AktifSlot)`; iptal edilen saat yeniden kullanılabilir).
- Geçmiş tarihe randevu alınamaz (`trg_randevu_bi`).
- Stokta olmayan miktarda ilaç reçeteye yazılamaz; reçete eklenince/silinince stok güncellenir.
- Kalan borçtan fazla ödeme girilemez (`trg_odeme_bi`).
- Geçmişi olan hayvan, sahip, veteriner, ilaç silinemez (FK `RESTRICT`).
- Şifreler düz metin değil, PBKDF2 özeti olarak saklanır.
