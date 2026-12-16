-- =====================================================================
--  Veteriner Klinik Yönetim ve Hasta Takip Sistemi
--  01_tablolar.sql  —  DDL: veritabanı ve tabloların oluşturulması
--  Hedef: MySQL 8 / MariaDB 10.4+ (XAMPP)
--  Çalıştırma sırası: 01_tablolar -> 02_ornek_veri -> 03_view_trigger_yordam
-- =====================================================================

DROP DATABASE IF EXISTS vetklinik;
CREATE DATABASE vetklinik CHARACTER SET utf8mb4 COLLATE utf8mb4_turkish_ci;
USE vetklinik;

-- ---------------------------------------------------------------------
-- 1) Kullanici : uygulamaya giriş yapan tüm hesaplar (sahip, veteriner, yönetici)
-- ---------------------------------------------------------------------
CREATE TABLE Kullanici (
    KullaniciID  INT AUTO_INCREMENT PRIMARY KEY,
    Email        VARCHAR(100) NOT NULL UNIQUE,
    SifreHash    VARCHAR(255) NOT NULL,
    Rol          VARCHAR(10)  NOT NULL,
    Aktif        TINYINT(1)   NOT NULL DEFAULT 1,
    KayitTarihi  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_kullanici_rol CHECK (Rol IN ('Sahip', 'Veteriner', 'Admin'))
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 2) Sahip : hayvan sahipleri (bir hesaba bağlı olabilir ya da olmayabilir)
-- ---------------------------------------------------------------------
CREATE TABLE Sahip (
    SahipID      INT AUTO_INCREMENT PRIMARY KEY,
    KullaniciID  INT          NULL UNIQUE,
    Ad           VARCHAR(50)  NOT NULL,
    Soyad        VARCHAR(50)  NOT NULL,
    Telefon      VARCHAR(15)  NOT NULL UNIQUE,
    Email        VARCHAR(100) NULL,
    Adres        VARCHAR(200) NULL,
    CONSTRAINT fk_sahip_kullanici FOREIGN KEY (KullaniciID)
        REFERENCES Kullanici (KullaniciID) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 3) Tur : hayvan türleri (Kedi, Köpek, ...)
-- ---------------------------------------------------------------------
CREATE TABLE Tur (
    TurID   INT AUTO_INCREMENT PRIMARY KEY,
    TurAdi  VARCHAR(50) NOT NULL UNIQUE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 4) Irk : türlere bağlı ırklar
-- ---------------------------------------------------------------------
CREATE TABLE Irk (
    IrkID   INT AUTO_INCREMENT PRIMARY KEY,
    TurID   INT         NOT NULL,
    IrkAdi  VARCHAR(50) NOT NULL,
    CONSTRAINT uq_irk_tur_ad UNIQUE (TurID, IrkAdi),
    CONSTRAINT fk_irk_tur FOREIGN KEY (TurID)
        REFERENCES Tur (TurID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 5) Hayvan : kliniğe kayıtlı hayvanlar
-- ---------------------------------------------------------------------
CREATE TABLE Hayvan (
    HayvanID     INT AUTO_INCREMENT PRIMARY KEY,
    SahipID      INT         NOT NULL,
    IrkID        INT         NOT NULL,
    Ad           VARCHAR(50) NOT NULL,
    DogumTarihi  DATE        NULL,
    Cinsiyet     CHAR(1)     NOT NULL,
    ChipNo       VARCHAR(20) NULL UNIQUE,
    CONSTRAINT chk_hayvan_cinsiyet CHECK (Cinsiyet IN ('E', 'D')),
    CONSTRAINT fk_hayvan_sahip FOREIGN KEY (SahipID)
        REFERENCES Sahip (SahipID) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_hayvan_irk FOREIGN KEY (IrkID)
        REFERENCES Irk (IrkID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 6) Veteriner : klinikte çalışan hekimler (her biri bir hesaba bağlı)
-- ---------------------------------------------------------------------
CREATE TABLE Veteriner (
    VeterinerID  INT AUTO_INCREMENT PRIMARY KEY,
    KullaniciID  INT         NULL UNIQUE,
    Ad           VARCHAR(50) NOT NULL,
    Soyad        VARCHAR(50) NOT NULL,
    Uzmanlik     VARCHAR(50) NOT NULL,
    Telefon      VARCHAR(15) NULL,
    CONSTRAINT fk_veteriner_kullanici FOREIGN KEY (KullaniciID)
        REFERENCES Kullanici (KullaniciID) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 7) Randevu : hayvan + veteriner + tarih/saat
--    AktifSlot: iptal edilmemiş randevularda 1, iptal edilenlerde NULL.
--    (VeterinerID, Tarih, Saat, AktifSlot) UNIQUE olduğu için aynı veterinere
--    aynı gün ve saatte ikinci bir aktif randevu verilemez; iptal edilen
--    randevunun saati ise yeniden kullanılabilir (NULL değerler çakışmaz).
-- ---------------------------------------------------------------------
CREATE TABLE Randevu (
    RandevuID        INT AUTO_INCREMENT PRIMARY KEY,
    HayvanID         INT          NOT NULL,
    VeterinerID      INT          NOT NULL,
    Tarih            DATE         NOT NULL,
    Saat             TIME         NOT NULL,
    Durum            VARCHAR(20)  NOT NULL DEFAULT 'Planlandi',
    SahipNotu        VARCHAR(300) NULL,
    OlusturmaTarihi  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    AktifSlot        TINYINT AS (IF(Durum <> 'Iptal', 1, NULL)) STORED,
    CONSTRAINT chk_randevu_durum CHECK (Durum IN ('Planlandi', 'Tamamlandi', 'Iptal')),
    CONSTRAINT uq_randevu_slot UNIQUE (VeterinerID, Tarih, Saat, AktifSlot),
    CONSTRAINT fk_randevu_hayvan FOREIGN KEY (HayvanID)
        REFERENCES Hayvan (HayvanID) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_randevu_veteriner FOREIGN KEY (VeterinerID)
        REFERENCES Veteriner (VeterinerID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 8) Muayene : randevudan doğan muayene kaydı (Randevu ile 1:1)
-- ---------------------------------------------------------------------
CREATE TABLE Muayene (
    MuayeneID  INT AUTO_INCREMENT PRIMARY KEY,
    RandevuID  INT           NOT NULL UNIQUE,
    Sikayet    VARCHAR(300)  NULL,
    Teshis     VARCHAR(300)  NULL,
    Ucret      DECIMAL(10,2) NOT NULL DEFAULT 0,
    CONSTRAINT chk_muayene_ucret CHECK (Ucret >= 0),
    CONSTRAINT fk_muayene_randevu FOREIGN KEY (RandevuID)
        REFERENCES Randevu (RandevuID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 9) Asi : aşı çeşitleri ve geçerlilik süreleri
-- ---------------------------------------------------------------------
CREATE TABLE Asi (
    AsiID         INT AUTO_INCREMENT PRIMARY KEY,
    AsiAdi        VARCHAR(100) NOT NULL UNIQUE,
    GecerlilikGun INT          NOT NULL,
    CONSTRAINT chk_asi_gun CHECK (GecerlilikGun > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 10) AsiUygulama : Hayvan – Asi N:N köprü tablosu (+ uygulayan veteriner)
-- ---------------------------------------------------------------------
CREATE TABLE AsiUygulama (
    UygulamaID     INT AUTO_INCREMENT PRIMARY KEY,
    HayvanID       INT          NOT NULL,
    AsiID          INT          NOT NULL,
    VeterinerID    INT          NOT NULL,
    UygulamaTarihi DATE         NOT NULL,
    SonrakiTarih   DATE         NOT NULL,
    Notlar         VARCHAR(200) NULL,
    CONSTRAINT chk_asi_tarih CHECK (SonrakiTarih > UygulamaTarihi),
    CONSTRAINT fk_au_hayvan FOREIGN KEY (HayvanID)
        REFERENCES Hayvan (HayvanID) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_au_asi FOREIGN KEY (AsiID)
        REFERENCES Asi (AsiID) ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_au_veteriner FOREIGN KEY (VeterinerID)
        REFERENCES Veteriner (VeterinerID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 11) Ilac : ilaç envanteri
-- ---------------------------------------------------------------------
CREATE TABLE Ilac (
    IlacID       INT AUTO_INCREMENT PRIMARY KEY,
    IlacAdi      VARCHAR(100)  NOT NULL UNIQUE,
    Birim        VARCHAR(20)   NOT NULL,
    StokMiktari  INT           NOT NULL DEFAULT 0,
    KritikSeviye INT           NOT NULL DEFAULT 0,
    BirimFiyat   DECIMAL(10,2) NOT NULL,
    CONSTRAINT chk_ilac_stok   CHECK (StokMiktari >= 0),
    CONSTRAINT chk_ilac_kritik CHECK (KritikSeviye >= 0),
    CONSTRAINT chk_ilac_fiyat  CHECK (BirimFiyat >= 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 12) Recete : Muayene – Ilac N:N köprü tablosu (birleşik anahtar)
--     BirimFiyat, yazıldığı günkü fiyatı korumak için burada da tutulur.
-- ---------------------------------------------------------------------
CREATE TABLE Recete (
    MuayeneID  INT           NOT NULL,
    IlacID     INT           NOT NULL,
    Miktar     INT           NOT NULL,
    Doz        VARCHAR(100)  NULL,
    BirimFiyat DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (MuayeneID, IlacID),
    CONSTRAINT chk_recete_miktar CHECK (Miktar > 0),
    CONSTRAINT chk_recete_fiyat  CHECK (BirimFiyat >= 0),
    CONSTRAINT fk_recete_muayene FOREIGN KEY (MuayeneID)
        REFERENCES Muayene (MuayeneID) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_recete_ilac FOREIGN KEY (IlacID)
        REFERENCES Ilac (IlacID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 13) Odeme : bir muayene için yapılan (parçalı olabilen) ödemeler
-- ---------------------------------------------------------------------
CREATE TABLE Odeme (
    OdemeID     INT AUTO_INCREMENT PRIMARY KEY,
    MuayeneID   INT           NOT NULL,
    Tutar       DECIMAL(10,2) NOT NULL,
    OdemeTarihi DATE          NOT NULL,
    Yontem      VARCHAR(20)   NOT NULL,
    CONSTRAINT chk_odeme_tutar  CHECK (Tutar > 0),
    CONSTRAINT chk_odeme_yontem CHECK (Yontem IN ('Nakit', 'Kredi Karti', 'Havale')),
    CONSTRAINT fk_odeme_muayene FOREIGN KEY (MuayeneID)
        REFERENCES Muayene (MuayeneID) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Sık kullanılan sorgular için ek indeksler
-- ---------------------------------------------------------------------
CREATE INDEX idx_randevu_tarih      ON Randevu (Tarih, Saat);
CREATE INDEX idx_asiuyg_sonraki     ON AsiUygulama (SonrakiTarih);
CREATE INDEX idx_odeme_tarih        ON Odeme (OdemeTarihi);
CREATE INDEX idx_hayvan_ad          ON Hayvan (Ad);
