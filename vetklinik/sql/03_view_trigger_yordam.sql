-- =====================================================================
--  03_view_trigger_yordam.sql  —  View, trigger ve saklı yordamlar
--  Örnek veriler girildikten SONRA çalıştırılır (trigger'lar stok düşürdüğü
--  için örnek reçeteler stoktan iki kez düşülmesin diye).
--  MySQL Workbench / phpMyAdmin bu dosyadaki DELIMITER komutlarını tanır.
-- =====================================================================
USE vetklinik;

-- ---------------------------------------------------------------------
-- VIEW'LAR
-- ---------------------------------------------------------------------

-- Hayvan + ırk + tür + sahip bilgisi tek satırda
CREATE OR REPLACE VIEW v_HayvanDetay AS
SELECT h.HayvanID, h.Ad AS HayvanAdi, h.DogumTarihi, h.Cinsiyet, h.ChipNo,
       i.IrkID, i.IrkAdi, t.TurID, t.TurAdi,
       s.SahipID, CONCAT(s.Ad, ' ', s.Soyad) AS SahipAdSoyad, s.Telefon AS SahipTelefon
FROM Hayvan h
JOIN Irk i   ON i.IrkID  = h.IrkID
JOIN Tur t   ON t.TurID  = i.TurID
JOIN Sahip s ON s.SahipID = h.SahipID;

-- Randevu + hayvan + sahip + veteriner (+ varsa muayene numarası)
CREATE OR REPLACE VIEW v_RandevuDetay AS
SELECT r.RandevuID, r.Tarih, r.Saat, r.Durum, r.SahipNotu,
       h.HayvanID, h.Ad AS HayvanAdi, t.TurAdi,
       s.SahipID, CONCAT(s.Ad, ' ', s.Soyad) AS SahipAdSoyad, s.Telefon AS SahipTelefon,
       v.VeterinerID, CONCAT(v.Ad, ' ', v.Soyad) AS VeterinerAdSoyad, v.Uzmanlik,
       m.MuayeneID
FROM Randevu r
JOIN Hayvan h    ON h.HayvanID = r.HayvanID
JOIN Irk i       ON i.IrkID = h.IrkID
JOIN Tur t       ON t.TurID = i.TurID
JOIN Sahip s     ON s.SahipID = h.SahipID
JOIN Veteriner v ON v.VeterinerID = r.VeterinerID
LEFT JOIN Muayene m ON m.RandevuID = r.RandevuID;

-- Her muayenenin toplam tutarı, ödenen ve kalan borç
CREATE OR REPLACE VIEW v_MuayeneHesap AS
SELECT m.MuayeneID, m.RandevuID, m.Ucret,
       IFNULL(rc.IlacToplam, 0)                                   AS IlacToplam,
       m.Ucret + IFNULL(rc.IlacToplam, 0)                         AS GenelToplam,
       IFNULL(od.Odenen, 0)                                       AS Odenen,
       m.Ucret + IFNULL(rc.IlacToplam, 0) - IFNULL(od.Odenen, 0)  AS Kalan
FROM Muayene m
LEFT JOIN (SELECT MuayeneID, SUM(Miktar * BirimFiyat) AS IlacToplam
           FROM Recete GROUP BY MuayeneID) rc ON rc.MuayeneID = m.MuayeneID
LEFT JOIN (SELECT MuayeneID, SUM(Tutar) AS Odenen
           FROM Odeme GROUP BY MuayeneID) od ON od.MuayeneID = m.MuayeneID;

-- Her hayvanın her aşısı için EN SON uygulama ve kalan gün
CREATE OR REPLACE VIEW v_AsiTakvimi AS
SELECT au.UygulamaID, au.HayvanID, h.Ad AS HayvanAdi, h.SahipID,
       CONCAT(s.Ad, ' ', s.Soyad) AS SahipAdSoyad, s.Telefon AS SahipTelefon,
       a.AsiID, a.AsiAdi, au.UygulamaTarihi, au.SonrakiTarih,
       DATEDIFF(au.SonrakiTarih, CURDATE()) AS KalanGun
FROM AsiUygulama au
JOIN Hayvan h ON h.HayvanID = au.HayvanID
JOIN Sahip s  ON s.SahipID  = h.SahipID
JOIN Asi a    ON a.AsiID    = au.AsiID
WHERE au.UygulamaTarihi = (SELECT MAX(x.UygulamaTarihi) FROM AsiUygulama x
                           WHERE x.HayvanID = au.HayvanID AND x.AsiID = au.AsiID);

-- Stoğu kritik seviyede veya altında olan ilaçlar
CREATE OR REPLACE VIEW v_KritikStok AS
SELECT IlacID, IlacAdi, Birim, StokMiktari, KritikSeviye,
       KritikSeviye - StokMiktari AS Eksik
FROM Ilac
WHERE StokMiktari <= KritikSeviye;

-- ---------------------------------------------------------------------
-- TRIGGER'LAR
-- ---------------------------------------------------------------------
DROP TRIGGER IF EXISTS trg_recete_bi;
DROP TRIGGER IF EXISTS trg_recete_ai;
DROP TRIGGER IF EXISTS trg_recete_bu;
DROP TRIGGER IF EXISTS trg_recete_au;
DROP TRIGGER IF EXISTS trg_recete_ad;
DROP TRIGGER IF EXISTS trg_randevu_bi;
DROP TRIGGER IF EXISTS trg_odeme_bi;

DELIMITER $$

-- Reçeteye ilaç eklenmeden önce stok yeterli mi?
CREATE TRIGGER trg_recete_bi BEFORE INSERT ON Recete
FOR EACH ROW
BEGIN
    DECLARE v_stok INT;
    SELECT StokMiktari INTO v_stok FROM Ilac WHERE IlacID = NEW.IlacID;
    IF v_stok < NEW.Miktar THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Yetersiz stok: bu ilactan yeterli miktar yok.';
    END IF;
END$$

-- Reçeteye ilaç eklenince stoktan düş
CREATE TRIGGER trg_recete_ai AFTER INSERT ON Recete
FOR EACH ROW
BEGIN
    UPDATE Ilac SET StokMiktari = StokMiktari - NEW.Miktar WHERE IlacID = NEW.IlacID;
END$$

-- Reçetedeki miktar artırılırsa ek miktar için stok yeterli mi?
CREATE TRIGGER trg_recete_bu BEFORE UPDATE ON Recete
FOR EACH ROW
BEGIN
    DECLARE v_stok INT;
    IF NEW.Miktar > OLD.Miktar THEN
        SELECT StokMiktari INTO v_stok FROM Ilac WHERE IlacID = NEW.IlacID;
        IF v_stok < NEW.Miktar - OLD.Miktar THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Yetersiz stok: miktar artirilamaz.';
        END IF;
    END IF;
END$$

-- Reçete miktarı değişince stok farkını uygula
CREATE TRIGGER trg_recete_au AFTER UPDATE ON Recete
FOR EACH ROW
BEGIN
    UPDATE Ilac SET StokMiktari = StokMiktari + OLD.Miktar - NEW.Miktar
    WHERE IlacID = NEW.IlacID;
END$$

-- Reçeteden ilaç silinince stoğa geri ekle
CREATE TRIGGER trg_recete_ad AFTER DELETE ON Recete
FOR EACH ROW
BEGIN
    UPDATE Ilac SET StokMiktari = StokMiktari + OLD.Miktar WHERE IlacID = OLD.IlacID;
END$$

-- Geçmiş tarihe randevu alınamaz
CREATE TRIGGER trg_randevu_bi BEFORE INSERT ON Randevu
FOR EACH ROW
BEGIN
    IF NEW.Tarih < CURDATE() THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Gecmis bir tarihe randevu alinamaz.';
    END IF;
END$$

-- Ödeme, muayenenin kalan borcundan fazla olamaz
CREATE TRIGGER trg_odeme_bi BEFORE INSERT ON Odeme
FOR EACH ROW
BEGIN
    DECLARE v_kalan DECIMAL(10,2);
    SELECT Kalan INTO v_kalan FROM v_MuayeneHesap WHERE MuayeneID = NEW.MuayeneID;
    IF NEW.Tutar > v_kalan THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Odeme tutari kalan borctan fazla olamaz.';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- SAKLI YORDAMLAR
-- ---------------------------------------------------------------------
DROP PROCEDURE IF EXISTS sp_MuayeneKaydet$$
DROP PROCEDURE IF EXISTS sp_AsiUygula$$
DROP PROCEDURE IF EXISTS sp_AylikGelir$$

-- Randevu için muayene kaydını oluşturur ya da günceller ve randevuyu
-- 'Tamamlandi' yapar. İki işlem tek transaction içinde yapılır.
CREATE PROCEDURE sp_MuayeneKaydet(
    IN p_RandevuID INT, IN p_Sikayet VARCHAR(300),
    IN p_Teshis VARCHAR(300), IN p_Ucret DECIMAL(10,2))
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
        INSERT INTO Muayene (RandevuID, Sikayet, Teshis, Ucret)
        VALUES (p_RandevuID, p_Sikayet, p_Teshis, p_Ucret)
        ON DUPLICATE KEY UPDATE Sikayet = VALUES(Sikayet),
                                Teshis  = VALUES(Teshis),
                                Ucret   = VALUES(Ucret);
        UPDATE Randevu SET Durum = 'Tamamlandi' WHERE RandevuID = p_RandevuID;
    COMMIT;
    SELECT MuayeneID FROM Muayene WHERE RandevuID = p_RandevuID;
END$$

-- Aşı uygular; sonraki tarihi aşının geçerlilik süresine göre hesaplar
CREATE PROCEDURE sp_AsiUygula(
    IN p_HayvanID INT, IN p_AsiID INT, IN p_VeterinerID INT,
    IN p_Tarih DATE, IN p_Notlar VARCHAR(200))
BEGIN
    DECLARE v_gun INT;
    SELECT GecerlilikGun INTO v_gun FROM Asi WHERE AsiID = p_AsiID;
    INSERT INTO AsiUygulama (HayvanID, AsiID, VeterinerID, UygulamaTarihi, SonrakiTarih, Notlar)
    VALUES (p_HayvanID, p_AsiID, p_VeterinerID, p_Tarih,
            DATE_ADD(p_Tarih, INTERVAL v_gun DAY), p_Notlar);
END$$

-- Verilen yılın aylara göre geliri
CREATE PROCEDURE sp_AylikGelir(IN p_Yil INT)
BEGIN
    SELECT MONTH(OdemeTarihi) AS Ay, COUNT(*) AS OdemeSayisi, SUM(Tutar) AS Gelir
    FROM Odeme
    WHERE YEAR(OdemeTarihi) = p_Yil
    GROUP BY MONTH(OdemeTarihi)
    ORDER BY Ay;
END$$

DELIMITER ;
