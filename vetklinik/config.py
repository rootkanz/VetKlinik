# Veritabanı bağlantı ayarları.
# XAMPP'te varsayılan MySQL kullanıcısı "root", şifresi boştur.
# Farklıysa buradan ya da aynı isimli ortam değişkenlerinden değiştirin.
import os

DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "vetklinik")

SECRET_KEY = os.environ.get("SECRET_KEY", "vetklinik-gelistirme-anahtari")

# Randevu saatleri (her gün bu aralıkta, 30 dakikalık dilimler; pazar kapalı)
MESAI_BASLANGIC = "09:00"
MESAI_BITIS = "17:00"
RANDEVU_DAKIKA = 30
