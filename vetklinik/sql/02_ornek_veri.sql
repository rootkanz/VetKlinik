-- =====================================================================
--  02_ornek_veri.sql  —  DML: örnek verilerin girilmesi (INSERT)
--  1. ara rapordaki veriler korunmuş, uygulama için Kullanici hesapları eklenmiştir.
--  Tüm demo hesapların şifresi: 123456
-- =====================================================================
USE vetklinik;

-- Kullanici (1 yönetici, 4 veteriner, 7 sahip hesabı)
INSERT INTO Kullanici (KullaniciID, Email, SifreHash, Rol) VALUES
(1,  'admin@vetklinik.com',          'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Admin'),
(2,  'ahmet.korkmaz@vetklinik.com',  'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Veteriner'),
(3,  'fatma.yildiz@vetklinik.com',   'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Veteriner'),
(4,  'murat.aksoy@vetklinik.com',    'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Veteriner'),
(5,  'deniz.polat@vetklinik.com',    'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Veteriner'),
(6,  'ayse.yilmaz@mail.com',         'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(7,  'mehmet.demir@mail.com',        'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(8,  'elif.kaya@mail.com',           'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(9,  'can.ozturk@mail.com',          'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(10, 'zeynep.arslan@mail.com',       'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(11, 'burak.sahin@mail.com',         'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip'),
(12, 'selin.aydin@mail.com',         'pbkdf2:sha256:100000$WOYdq4DxKwx6QOab$1b7cd612f54eff1aa38cde764b50df6eab6a3a56bced2d33f4588d296c8d2eaa', 'Sahip');

-- Sahip (8 kayıt; Emre Çelik'in henüz uygulama hesabı yok, resepsiyon kaydı)
INSERT INTO Sahip (SahipID, KullaniciID, Ad, Soyad, Telefon, Email, Adres) VALUES
(1, 6,    'Ayşe',   'Yılmaz', '05321112233', 'ayse.yilmaz@mail.com',   'Esenler, İstanbul'),
(2, 7,    'Mehmet', 'Demir',  '05332223344', 'mehmet.demir@mail.com',  'Beşiktaş, İstanbul'),
(3, 8,    'Elif',   'Kaya',   '05343334455', 'elif.kaya@mail.com',     'Kadıköy, İstanbul'),
(4, 9,    'Can',    'Öztürk', '05354445566', 'can.ozturk@mail.com',    'Bakırköy, İstanbul'),
(5, 10,   'Zeynep', 'Arslan', '05365556677', 'zeynep.arslan@mail.com', 'Üsküdar, İstanbul'),
(6, 11,   'Burak',  'Şahin',  '05376667788', 'burak.sahin@mail.com',   'Bağcılar, İstanbul'),
(7, 12,   'Selin',  'Aydın',  '05387778899', 'selin.aydin@mail.com',   'Şişli, İstanbul'),
(8, NULL, 'Emre',   'Çelik',  '05398889900', NULL,                     'Fatih, İstanbul');

-- Tur (4 kayıt)
INSERT INTO Tur (TurID, TurAdi) VALUES
(1, 'Kedi'), (2, 'Köpek'), (3, 'Kuş'), (4, 'Tavşan');

-- Irk (11 kayıt)
INSERT INTO Irk (IrkID, TurID, IrkAdi) VALUES
(1, 1, 'Tekir'), (2, 1, 'British Shorthair'), (3, 1, 'Van Kedisi'), (4, 1, 'Scottish Fold'),
(5, 2, 'Golden Retriever'), (6, 2, 'Labrador'), (7, 2, 'Kangal'), (8, 2, 'Pug'),
(9, 3, 'Muhabbet Kuşu'), (10, 3, 'Kanarya'),
(11, 4, 'Hollanda Lop');

-- Hayvan (14 kayıt)
INSERT INTO Hayvan (HayvanID, SahipID, IrkID, Ad, DogumTarihi, Cinsiyet, ChipNo) VALUES
(1,  1, 1,  'Pamuk',   '2021-04-12', 'D', 'TR900100000001'),
(2,  1, 5,  'Max',     '2019-08-03', 'E', 'TR900100000002'),
(3,  1, 9,  'Mavi',    '2023-02-20', 'E', NULL),
(4,  2, 2,  'Duman',   '2020-11-05', 'E', 'TR900100000004'),
(5,  2, 2,  'Boncuk',  '2022-06-18', 'D', 'TR900100000005'),
(6,  3, 6,  'Karamel', '2018-03-30', 'D', 'TR900100000006'),
(7,  4, 7,  'Aslan',   '2020-01-14', 'E', 'TR900100000007'),
(8,  4, 1,  'Minnak',  '2024-05-09', 'D', NULL),
(9,  5, 3,  'Tarçın',  '2021-09-22', 'E', 'TR900100000009'),
(10, 5, 8,  'Pofuduk', '2022-12-01', 'E', 'TR900100000010'),
(11, 6, 5,  'Cesur',   '2017-07-07', 'E', 'TR900100000011'),
(12, 7, 11, 'Fındık',  '2023-10-15', 'D', NULL),
(13, 7, 4,  'Misket',  '2022-02-28', 'D', 'TR900100000013'),
(14, 8, 10, 'Sarı',    '2024-03-17', 'E', NULL);

-- Veteriner (4 kayıt)
INSERT INTO Veteriner (VeterinerID, KullaniciID, Ad, Soyad, Uzmanlik, Telefon) VALUES
(1, 2, 'Ahmet', 'Korkmaz', 'Dahiliye',          '05401110001'),
(2, 3, 'Fatma', 'Yıldız',  'Cerrahi',           '05401110002'),
(3, 4, 'Murat', 'Aksoy',   'Egzotik Hayvanlar', '05401110003'),
(4, 5, 'Deniz', 'Polat',   'Dermatoloji',       '05401110004');

-- Randevu (16 kayıt: 13 tamamlanan, 2 planlanan, 1 iptal)
INSERT INTO Randevu (RandevuID, HayvanID, VeterinerID, Tarih, Saat, Durum, SahipNotu) VALUES
(1,  1,  1, '2026-09-07', '10:00:00', 'Tamamlandi', 'İshal'),
(2,  2,  1, '2026-09-07', '10:30:00', 'Tamamlandi', 'Topallama'),
(3,  4,  2, '2026-09-14', '11:00:00', 'Tamamlandi', 'Kısırlaştırma kontrolü'),
(4,  6,  1, '2026-09-21', '14:00:00', 'Tamamlandi', 'Öksürük'),
(5,  7,  2, '2026-09-28', '09:30:00', 'Tamamlandi', 'Patide yara'),
(6,  9,  4, '2026-10-05', '13:00:00', 'Tamamlandi', 'Tüy dökülmesi'),
(7,  3,  3, '2026-10-12', '10:00:00', 'Tamamlandi', 'Halsizlik'),
(8,  8,  1, '2026-10-19', '11:30:00', 'Tamamlandi', 'Genel kontrol'),
(9,  5,  2, '2026-10-26', '15:00:00', 'Tamamlandi', 'Kulak enfeksiyonu'),
(10, 10, 4, '2026-11-02', '10:00:00', 'Tamamlandi', 'Kaşıntı'),
(11, 11, 1, '2026-11-09', '14:30:00', 'Tamamlandi', 'Pire'),
(12, 13, 2, '2026-11-16', '09:00:00', 'Tamamlandi', 'Diş taşı'),
(13, 12, 3, '2026-11-23', '13:30:00', 'Tamamlandi', 'İştahsızlık'),
(14, 14, 3, '2026-12-10', '10:00:00', 'Planlandi',  'Tüy kabarması'),
(15, 1,  1, '2026-12-14', '11:00:00', 'Planlandi',  'Aşı kontrolü'),
(16, 2,  1, '2026-11-30', '16:00:00', 'Iptal',      'Kontrol');

-- Muayene (13 kayıt; her biri tamamlanan bir randevuya bağlı)
INSERT INTO Muayene (MuayeneID, RandevuID, Sikayet, Teshis, Ucret) VALUES
(1,  1,  'İshal, iştahsızlık',          'Bakteriyel gastroenterit',   400.00),
(2,  2,  'Sağ arka bacakta topallama',  'Diz eklemi iltihabı',        450.00),
(3,  3,  'Kısırlaştırma sonrası kontrol','Yara iyileşmesi normal',    600.00),
(4,  4,  'Kuru öksürük',                'Üst solunum yolu enfeksiyonu',400.00),
(5,  5,  'Ön patide derin kesik',       'Enfekte yara',               500.00),
(6,  6,  'Bölgesel tüy dökülmesi',      'Mantar enfeksiyonu',         450.00),
(7,  7,  'Halsizlik, tüy kabarması',    'Vitamin eksikliği',          350.00),
(8,  8,  'Genel sağlık kontrolü',       'Sağlıklı',                   300.00),
(9,  9,  'Kulak kaşıma, kötü koku',     'Otitis externa',             400.00),
(10, 10, 'Yoğun kaşıntı',               'Alerjik dermatit',           450.00),
(11, 11, 'Pire, kaşıntı',               'Dış parazit',                400.00),
(12, 12, 'Ağız kokusu, diş taşı',       'Periodontal hastalık',       500.00),
(13, 13, 'Yem yememe',                  'Sindirim yavaşlaması',       350.00);

-- Asi (5 kayıt)
INSERT INTO Asi (AsiID, AsiAdi, GecerlilikGun) VALUES
(1, 'Kuduz',                     365),
(2, 'Karma Kedi Aşısı (FVRCP)',  365),
(3, 'Karma Köpek Aşısı (DHPPi)', 365),
(4, 'İç-Dış Parazit',            90),
(5, 'Lösemi (FeLV)',             365);

-- AsiUygulama (12 kayıt; bazılarının sonraki tarihi yaklaşmış veya geçmiştir)
INSERT INTO AsiUygulama (UygulamaID, HayvanID, AsiID, VeterinerID, UygulamaTarihi, SonrakiTarih) VALUES
(1,  1,  2, 1, '2025-12-15', '2026-12-15'),
(2,  2,  1, 1, '2026-01-10', '2027-01-10'),
(3,  2,  3, 1, '2026-01-10', '2027-01-10'),
(4,  4,  2, 2, '2026-09-14', '2027-09-14'),
(5,  5,  5, 2, '2025-11-20', '2026-11-20'),
(6,  6,  1, 1, '2026-09-21', '2027-09-21'),
(7,  7,  4, 2, '2026-09-28', '2026-12-27'),
(8,  9,  2, 4, '2026-10-05', '2027-10-05'),
(9,  10, 1, 4, '2026-11-02', '2027-11-02'),
(10, 11, 4, 1, '2026-11-09', '2027-02-07'),
(11, 13, 2, 2, '2025-12-20', '2026-12-20'),
(12, 8,  4, 1, '2026-08-20', '2026-11-18');

-- Ilac (7 kayıt; Probiyotik kritik seviyenin altında)
INSERT INTO Ilac (IlacID, IlacAdi, Birim, StokMiktari, KritikSeviye, BirimFiyat) VALUES
(1, 'Amoksisilin',         'Tablet', 120, 30, 12.50),
(2, 'Meloksikam',          'Tablet', 80,  20, 15.00),
(3, 'Vitamin B Kompleks',  'Ampul',  40,  10, 22.00),
(4, 'Antiparaziter Damla', 'Flakon', 25,  8,  85.00),
(5, 'Serum Fizyolojik',    'Şişe',   60,  15, 18.00),
(6, 'Probiyotik',          'Saşe',   4,   5,  9.50),
(7, 'Antifungal Krem',     'Tüp',    18,  5,  65.00);

-- Recete (15 kayıt)
INSERT INTO Recete (MuayeneID, IlacID, Miktar, Doz, BirimFiyat) VALUES
(1,  1, 10, 'Günde 2 kez 1 tablet',    12.50),
(1,  6, 5,  'Günde 1 saşe',            9.50),
(2,  2, 7,  'Günde 1 kez 1 tablet',    15.00),
(2,  1, 10, 'Günde 2 kez 1 tablet',    12.50),
(4,  1, 14, 'Günde 2 kez 1 tablet',    12.50),
(5,  1, 10, 'Günde 2 kez 1 tablet',    12.50),
(5,  5, 2,  'Yara temizliğinde',       18.00),
(6,  7, 1,  'Günde 2 kez sürülecek',   65.00),
(7,  3, 3,  'Haftada 1 ampul',         22.00),
(9,  1, 10, 'Günde 2 kez 1 tablet',    12.50),
(10, 2, 5,  'Günde 1 kez 1 tablet',    15.00),
(11, 4, 1,  'Ense bölgesine tek doz',  85.00),
(12, 1, 10, 'Günde 2 kez 1 tablet',    12.50),
(12, 2, 5,  'Günde 1 kez 1 tablet',    15.00),
(13, 3, 2,  'Haftada 1 ampul',         22.00);

-- Odeme (14 kayıt; 5 ve 12 numaralı muayeneler iki parçada ödenmiş,
--        13 numaralı muayenenin ödemesi henüz yapılmamış)
INSERT INTO Odeme (OdemeID, MuayeneID, Tutar, OdemeTarihi, Yontem) VALUES
(1,  1,  572.50, '2026-09-07', 'Kredi Karti'),
(2,  2,  680.00, '2026-09-07', 'Nakit'),
(3,  3,  600.00, '2026-09-14', 'Kredi Karti'),
(4,  4,  575.00, '2026-09-21', 'Havale'),
(5,  5,  400.00, '2026-09-28', 'Nakit'),
(6,  5,  261.00, '2026-10-05', 'Nakit'),
(7,  6,  515.00, '2026-10-05', 'Kredi Karti'),
(8,  7,  416.00, '2026-10-12', 'Nakit'),
(9,  8,  300.00, '2026-10-19', 'Kredi Karti'),
(10, 9,  525.00, '2026-10-26', 'Havale'),
(11, 10, 525.00, '2026-11-02', 'Kredi Karti'),
(12, 11, 485.00, '2026-11-09', 'Nakit'),
(13, 12, 500.00, '2026-11-16', 'Kredi Karti'),
(14, 12, 200.00, '2026-11-20', 'Havale');
