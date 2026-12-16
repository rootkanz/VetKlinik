-- =====================================================================
--  04_ornek_sorgular.sql  —  Raporda kullanılacak örnek DDL ve DML sorguları
--  (Uygulamanın kullandığı sorguların sade hâlleri.)
--  Not: 01-03 dosyaları çalıştırıldıktan sonra sırayla çalıştırılabilir.
-- =====================================================================
USE vetklinik;

-- ============================ DDL ====================================

-- D1. Sahip tablosuna doğum tarihi sütunu eklemek (ALTER TABLE ... ADD)
ALTER TABLE Sahip ADD COLUMN DogumTarihi DATE NULL AFTER Soyad;

-- D2. Eklenen sütunu kaldırmak (ALTER TABLE ... DROP)
ALTER TABLE Sahip DROP COLUMN DogumTarihi;

-- D3. Veteriner telefonlarının tekrar etmemesi için UNIQUE kısıtı eklemek
ALTER TABLE Veteriner ADD CONSTRAINT uq_veteriner_tel UNIQUE (Telefon);

-- D4. Muayene açıklamalarını aramak için indeks oluşturmak
CREATE INDEX idx_muayene_teshis ON Muayene (Teshis);

-- D5. Geçici bir yedek tablo oluşturmak ve silmek (CREATE TABLE ... AS / DROP)
CREATE TABLE Ilac_Yedek AS SELECT * FROM Ilac;
DROP TABLE Ilac_Yedek;

-- ============================ DML ====================================

-- M1. Uygulamadan yeni üye olan sahip: önce hesap, sonra sahip kaydı
INSERT INTO Kullanici (Email, SifreHash, Rol)
VALUES ('okan.tas@mail.com', 'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip');
INSERT INTO Sahip (KullaniciID, Ad, Soyad, Telefon, Email)
VALUES (LAST_INSERT_ID(), 'Okan', 'Taş', '05411234567', 'okan.tas@mail.com');

-- M2. Sahibin yeni hayvan eklemesi
INSERT INTO Hayvan (SahipID, IrkID, Ad, DogumTarihi, Cinsiyet)
VALUES ((SELECT SahipID FROM Sahip WHERE Telefon = '05411234567'), 1, 'Zeytin', '2025-05-01', 'D');

-- M3. Randevu almak (aynı veteriner/tarih/saat doluysa UNIQUE kısıtı hata verir)
INSERT INTO Randevu (HayvanID, VeterinerID, Tarih, Saat, SahipNotu)
VALUES ((SELECT HayvanID FROM Hayvan WHERE Ad = 'Zeytin'), 1,
        DATE_ADD(CURDATE(), INTERVAL 7 DAY), '15:00:00', 'İlk kontrol');

-- M4. Veteriner muayene kaydı girer (yordam randevuyu da Tamamlandi yapar)
CALL sp_MuayeneKaydet((SELECT MAX(RandevuID) FROM Randevu), 'Genel kontrol', 'Sağlıklı', 300.00);

-- M5. Muayeneye reçete yazmak (trigger stoktan düşer)
--     (Ilac tablosu trigger içinde güncellendiği için fiyat önce değişkene alınır.)
SET @muayene = (SELECT MAX(MuayeneID) FROM Muayene);
SET @fiyat   = (SELECT BirimFiyat FROM Ilac WHERE IlacID = 3);
INSERT INTO Recete (MuayeneID, IlacID, Miktar, Doz, BirimFiyat)
VALUES (@muayene, 3, 1, 'Tek doz', @fiyat);

-- M6. Aşı uygulamak (sonraki tarih yordam içinde hesaplanır)
CALL sp_AsiUygula((SELECT HayvanID FROM Hayvan WHERE Ad = 'Zeytin'), 2, 1, CURDATE(), NULL);

-- M7. Sahibin telefonunu güncellemek
UPDATE Sahip SET Telefon = '05419999999' WHERE Email = 'okan.tas@mail.com';

-- M8. İlaç stoğuna yeni sevkiyat eklemek
UPDATE Ilac SET StokMiktari = StokMiktari + 50 WHERE IlacAdi = 'Probiyotik';

-- M9. Sahibin planlanmış bir randevuyu iptal etmesi
UPDATE Randevu SET Durum = 'Iptal' WHERE RandevuID = 15 AND Durum = 'Planlandi';

-- M10. Reçeteden bir ilacı çıkarmak (trigger stoğa geri ekler)
DELETE FROM Recete WHERE MuayeneID = @muayene AND IlacID = 3;

-- M11. Ödeme almak
INSERT INTO Odeme (MuayeneID, Tutar, OdemeTarihi, Yontem)
VALUES (13, 394.00, CURDATE(), 'Kredi Karti');

-- ---------------------------- SELECT ---------------------------------

-- S1. Bir sahibin hayvanları (ırk ve tür ile) — 3 tablolu JOIN
SELECT h.HayvanID, h.Ad, t.TurAdi, i.IrkAdi, h.Cinsiyet, h.DogumTarihi
FROM Hayvan h
JOIN Irk i ON i.IrkID = h.IrkID
JOIN Tur t ON t.TurID = i.TurID
WHERE h.SahipID = 1
ORDER BY h.Ad;

-- S2. Bir veterinerin yaklaşan randevuları
SELECT r.Tarih, r.Saat, h.Ad AS Hayvan, CONCAT(s.Ad, ' ', s.Soyad) AS Sahip, r.SahipNotu
FROM Randevu r
JOIN Hayvan h ON h.HayvanID = r.HayvanID
JOIN Sahip s  ON s.SahipID  = h.SahipID
WHERE r.VeterinerID = 3 AND r.Durum = 'Planlandi' AND r.Tarih >= CURDATE()
ORDER BY r.Tarih, r.Saat;

-- S3. Bir hayvanın muayene geçmişi ve yazılan ilaçlar (LEFT JOIN + GROUP_CONCAT)
SELECT r.Tarih, CONCAT(v.Ad, ' ', v.Soyad) AS Veteriner, m.Teshis,
       GROUP_CONCAT(il.IlacAdi ORDER BY il.IlacAdi SEPARATOR ', ') AS Ilaclar
FROM Muayene m
JOIN Randevu r   ON r.RandevuID = m.RandevuID
JOIN Veteriner v ON v.VeterinerID = r.VeterinerID
LEFT JOIN Recete rc ON rc.MuayeneID = m.MuayeneID
LEFT JOIN Ilac il   ON il.IlacID = rc.IlacID
WHERE r.HayvanID = 2
GROUP BY m.MuayeneID, r.Tarih, v.Ad, v.Soyad, m.Teshis
ORDER BY r.Tarih DESC;

-- S4. Önümüzdeki 30 gün içinde aşısı gelen veya geçmiş hayvanlar (VIEW)
SELECT HayvanAdi, SahipAdSoyad, SahipTelefon, AsiAdi, SonrakiTarih, KalanGun
FROM v_AsiTakvimi
WHERE KalanGun <= 30
ORDER BY KalanGun;

-- S5. Kritik seviyenin altındaki ilaçlar (VIEW)
SELECT * FROM v_KritikStok;

-- S6. Veteriner başına muayene sayısı ve toplam muayene ücreti (GROUP BY)
SELECT CONCAT(v.Ad, ' ', v.Soyad) AS Veteriner, v.Uzmanlik,
       COUNT(m.MuayeneID) AS MuayeneSayisi, IFNULL(SUM(m.Ucret), 0) AS ToplamUcret
FROM Veteriner v
LEFT JOIN Randevu r ON r.VeterinerID = v.VeterinerID
LEFT JOIN Muayene m ON m.RandevuID = r.RandevuID
GROUP BY v.VeterinerID, v.Ad, v.Soyad, v.Uzmanlik
ORDER BY MuayeneSayisi DESC;

-- S7. Aylık gelir (saklı yordam)
CALL sp_AylikGelir(2026);

-- S8. Borcu olan sahipler (VIEW + HAVING)
SELECT CONCAT(s.Ad, ' ', s.Soyad) AS Sahip, s.Telefon, SUM(mh.Kalan) AS ToplamBorc
FROM v_MuayeneHesap mh
JOIN Randevu r ON r.RandevuID = mh.RandevuID
JOIN Hayvan h  ON h.HayvanID  = r.HayvanID
JOIN Sahip s   ON s.SahipID   = h.SahipID
GROUP BY s.SahipID, s.Ad, s.Soyad, s.Telefon
HAVING ToplamBorc > 0;

-- S9. En çok reçete edilen ilaçlar (GROUP BY + ORDER BY + LIMIT)
SELECT il.IlacAdi, COUNT(*) AS ReceteSayisi, SUM(rc.Miktar) AS ToplamMiktar
FROM Recete rc
JOIN Ilac il ON il.IlacID = rc.IlacID
GROUP BY il.IlacID, il.IlacAdi
ORDER BY ReceteSayisi DESC
LIMIT 3;

-- S10. Hiç randevu almamış hayvanlar (NOT EXISTS alt sorgusu)
SELECT h.Ad, CONCAT(s.Ad, ' ', s.Soyad) AS Sahip
FROM Hayvan h
JOIN Sahip s ON s.SahipID = h.SahipID
WHERE NOT EXISTS (SELECT 1 FROM Randevu r WHERE r.HayvanID = h.HayvanID);

-- S11. Belirli bir veterinerin belirli bir gündeki dolu saatleri
--      (uygulama boş saatleri bu sorguyla hesaplar)
SELECT Saat FROM Randevu
WHERE VeterinerID = 1 AND Tarih = '2026-12-14' AND Durum <> 'Iptal';
