-- NusaTrip: skema PostgreSQL / Supabase. Jalankan sekali di database KOSONG.
BEGIN;

-- ========== TABEL ==========
CREATE TABLE destinasi (
  nama      varchar(80) PRIMARY KEY,
  provinsi  varchar(60) NOT NULL
);

CREATE TABLE trip_packages (
  id            serial PRIMARY KEY,
  nama          varchar(120) NOT NULL UNIQUE,
  destinasi     varchar(80)  NOT NULL REFERENCES destinasi(nama) ON UPDATE CASCADE,
  provinsi      varchar(60)  NOT NULL,
  kategori      varchar(30)  NOT NULL CHECK (kategori IN ('bahari','pegunungan','budaya','petualangan','alam','relaksasi')),
  harga         integer      NOT NULL CHECK (harga > 0),
  durasi_hari   integer      NOT NULL CHECK (durasi_hari BETWEEN 1 AND 14),
  titik_kumpul  varchar(80)  NOT NULL,
  kuota         integer      NOT NULL CHECK (kuota > 0),
  deskripsi     text         NOT NULL,
  itinerary     json         NOT NULL,
  fasilitas     json         NOT NULL,
  foto_url      varchar(300)
);

CREATE TABLE bookings (
  id                serial PRIMARY KEY,
  kode              varchar(16) NOT NULL UNIQUE,
  package_id        integer     NOT NULL REFERENCES trip_packages(id) ON DELETE RESTRICT,
  nama              varchar(80) NOT NULL CHECK (length(trim(nama)) >= 2),
  tempat_lahir      varchar(60) NOT NULL CHECK (length(trim(tempat_lahir)) >= 2),
  tanggal_lahir     varchar(10) NOT NULL CHECK (tanggal_lahir ~ '^\d{4}-\d{2}-\d{2}$'),
  jenis_kelamin     varchar(12) NOT NULL CHECK (jenis_kelamin IN ('Laki-laki','Perempuan')),
  jumlah_tiket      integer     NOT NULL CHECK (jumlah_tiket BETWEEN 1 AND 10),
  tanggal_berangkat varchar(10) NOT NULL CHECK (tanggal_berangkat ~ '^\d{4}-\d{2}-\d{2}$'),
  total_harga       integer     NOT NULL CHECK (total_harga > 0),
  status            varchar(16) NOT NULL DEFAULT 'menunggu' CHECK (status IN ('menunggu','dikonfirmasi','dibatalkan')),
  created_at        timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE scraped_articles (
  id           serial PRIMARY KEY,
  judul        varchar(300) NOT NULL,
  tanggal      varchar(40)  NOT NULL DEFAULT '',
  kategori     varchar(40)  NOT NULL DEFAULT 'wisata',
  ringkasan    text         NOT NULL DEFAULT '',
  url          varchar(500) NOT NULL UNIQUE CHECK (url ~ '^https?://'),
  sumber       varchar(60)  NOT NULL,
  diambil_pada timestamptz  NOT NULL DEFAULT now(),
  destinasi    varchar(80)  REFERENCES destinasi(nama) ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE users (
  id             serial PRIMARY KEY,
  name           varchar(60) NOT NULL CHECK (length(trim(name)) >= 1),
  face_embedding json,
  face_token     varchar(64) UNIQUE,
  created_at     timestamptz NOT NULL DEFAULT now(),
  CHECK (face_token IS NULL OR face_embedding IS NOT NULL)
);

CREATE INDEX ix_paket_kategori  ON trip_packages (kategori);
CREATE INDEX ix_paket_destinasi ON trip_packages (destinasi);
CREATE INDEX ix_booking_kursi   ON bookings (package_id, tanggal_berangkat);
CREATE INDEX ix_artikel_dest    ON scraped_articles (destinasi);

-- ========== ATURAN OTOMATIS ==========
-- 1. Destinasi baru otomatis terdaftar saat paket ditambahkan
CREATE FUNCTION daftar_destinasi() RETURNS trigger LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  INSERT INTO destinasi (nama, provinsi) VALUES (NEW.destinasi, NEW.provinsi)
  ON CONFLICT (nama) DO NOTHING;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_destinasi BEFORE INSERT OR UPDATE OF destinasi ON trip_packages
  FOR EACH ROW EXECUTE FUNCTION daftar_destinasi();

-- 2. Artikel otomatis dihubungkan ke destinasinya
CREATE FUNCTION tautkan_artikel() RETURNS trigger LANGUAGE plpgsql SET search_path = public AS $$
BEGIN
  IF NEW.kategori LIKE 'info:%' THEN
    SELECT nama INTO NEW.destinasi FROM destinasi WHERE nama = substr(NEW.kategori, 6);
  ELSE
    SELECT nama INTO NEW.destinasi FROM destinasi
    WHERE position(lower(nama) IN lower(NEW.judul)) > 0
    ORDER BY length(nama) DESC LIMIT 1;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_artikel BEFORE INSERT OR UPDATE OF judul, kategori ON scraped_articles
  FOR EACH ROW EXECUTE FUNCTION tautkan_artikel();

-- 3. Total harga dihitung database, dan kursi tidak boleh melebihi kuota
CREATE FUNCTION cek_booking() RETURNS trigger LANGUAGE plpgsql SET search_path = public AS $$
DECLARE
  p trip_packages%ROWTYPE;
  terisi integer;
BEGIN
  SELECT * INTO p FROM trip_packages WHERE id = NEW.package_id FOR UPDATE;
  IF TG_OP = 'INSERT' OR NEW.jumlah_tiket <> OLD.jumlah_tiket OR NEW.package_id <> OLD.package_id THEN
    NEW.total_harga := p.harga * NEW.jumlah_tiket;
  END IF;
  IF NEW.status <> 'dibatalkan' THEN
    SELECT coalesce(sum(jumlah_tiket), 0) INTO terisi FROM bookings
    WHERE package_id = NEW.package_id AND tanggal_berangkat = NEW.tanggal_berangkat
      AND status <> 'dibatalkan' AND id <> NEW.id;
    IF terisi + NEW.jumlah_tiket > p.kuota THEN
      RAISE EXCEPTION 'Kuota penuh: sisa % kursi', greatest(p.kuota - terisi, 0);
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_booking BEFORE INSERT OR UPDATE ON bookings
  FOR EACH ROW EXECUTE FUNCTION cek_booking();

-- ========== VIEW ==========
CREATE VIEW v_sisa_kursi WITH (security_invoker = true) AS
SELECT p.id AS package_id, p.nama AS paket, b.tanggal_berangkat,
       sum(b.jumlah_tiket) AS terisi, p.kuota - sum(b.jumlah_tiket) AS sisa
FROM trip_packages p JOIN bookings b ON b.package_id = p.id AND b.status <> 'dibatalkan'
GROUP BY p.id, b.tanggal_berangkat;

CREATE VIEW v_pesanan WITH (security_invoker = true) AS
SELECT b.kode, b.nama, p.nama AS paket, d.nama AS destinasi, d.provinsi,
       b.tanggal_berangkat, b.jumlah_tiket, b.total_harga, b.status, b.created_at
FROM bookings b
JOIN trip_packages p ON p.id = b.package_id
JOIN destinasi d ON d.nama = p.destinasi;

-- ========== KEAMANAN ==========
-- RLS aktif tanpa policy: akses lewat API publik Supabase ditolak.
-- Backend FastAPI memakai user pemilik tabel (postgres), jadi tetap bisa.
ALTER TABLE destinasi        ENABLE ROW LEVEL SECURITY;
ALTER TABLE trip_packages    ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings         ENABLE ROW LEVEL SECURITY;
ALTER TABLE scraped_articles ENABLE ROW LEVEL SECURITY;
ALTER TABLE users            ENABLE ROW LEVEL SECURITY;

-- ========== DATA DEMO: 30 PAKET ==========
INSERT INTO trip_packages (id, nama, destinasi, provinsi, kategori, harga, durasi_hari, titik_kumpul, kuota, deskripsi, itinerary, fasilitas, foto_url) VALUES
(1, 'Labuan Bajo Phinisi', 'Labuan Bajo', 'Nusa Tenggara Timur', 'bahari', 3850000, 3, 'Bandara Komodo', 16, 'Menginap di kapal phinisi, menyusuri Pulau Padar dan Taman Nasional Komodo.', '["Naik kapal, Pulau Kelor, sunset Kalong", "Trekking Padar, Pink Beach, Pulau Komodo", "Manta Point, Pulau Kanawa, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(2, 'Raja Ampat Piaynemo', 'Raja Ampat', 'Papua Barat Daya', 'bahari', 7900000, 4, 'Pelabuhan Waisai', 12, 'Gugusan karst Piaynemo dan snorkeling di salah satu perairan terkaya di dunia.', '["Tiba di Waisai, desa Arborek", "Piaynemo dan Telaga Bintang", "Pasir Timbul, Friwen, snorkeling", "Pasar Waisai, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(3, 'Karimunjawa Santai', 'Karimunjawa', 'Jawa Tengah', 'bahari', 1250000, 3, 'Pelabuhan Kartini Jepara', 20, 'Island hopping, snorkeling, dan ikan bakar di tepi pantai.', '["Menyeberang, sunset Bukit Love", "Island hopping dan snorkeling", "Mangrove, oleh-oleh, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(4, 'Derawan Ubur-Ubur', 'Kepulauan Derawan', 'Kalimantan Timur', 'bahari', 3400000, 4, 'Bandara Kalimarau Berau', 14, 'Berenang bersama ubur-ubur tanpa sengat di Kakaban dan melihat penyu.', '["Perjalanan ke Derawan", "Maratua dan Kakaban", "Sangalaki dan penyu", "Kembali ke Berau"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(5, 'Pahawang Sehari', 'Pulau Pahawang', 'Lampung', 'bahari', 375000, 1, 'Dermaga Ketapang', 30, 'Trip sehari snorkeling di spot Nemo, cocok untuk pemula.', '["Menyeberang, snorkeling tiga spot, makan siang, kembali"]', '["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]', NULL),
(6, 'Bromo Sunrise', 'Gunung Bromo', 'Jawa Timur', 'pegunungan', 485000, 2, 'Stasiun Malang', 24, 'Naik jeep mengejar matahari terbit di Penanjakan lalu ke kawah.', '["Berangkat tengah malam dari Malang", "Penanjakan, lautan pasir, kawah, Bukit Teletubbies"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(7, 'Rinjani Sembalun', 'Gunung Rinjani', 'Nusa Tenggara Barat', 'pegunungan', 2750000, 3, 'Desa Sembalun', 12, 'Pendakian dengan porter menuju puncak 3.726 mdpl dan Danau Segara Anak.', '["Sembalun ke Plawangan", "Summit lalu turun ke danau", "Turun via Senaru"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(8, 'Prau Dieng', 'Dataran Tinggi Dieng', 'Jawa Tengah', 'pegunungan', 550000, 2, 'Terminal Wonosobo', 25, 'Pendakian ringan dengan panorama Sindoro dan Sumbing saat fajar.', '["Kawah Sikidang, mendaki Prau, berkemah", "Sunrise, Telaga Warna, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(9, 'Kerinci Atap Sumatra', 'Gunung Kerinci', 'Jambi', 'pegunungan', 2950000, 4, 'Bandara Depati Parbo', 10, 'Gunung api tertinggi di Indonesia untuk pendaki berpengalaman.', '["Menuju Kersik Tuo", "Pendakian ke Shelter 2", "Summit dan turun", "Kebun teh, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(10, 'Papandayan Camping', 'Gunung Papandayan', 'Jawa Barat', 'pegunungan', 425000, 2, 'Terminal Guntur Garut', 25, 'Jalur ramah pemula melewati kawah dan Hutan Mati.', '["Kawah, trekking ke Pondok Saladah, berkemah", "Hutan Mati, Tegal Alun, turun"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(11, 'Borobudur Prambanan', 'Yogyakarta', 'DI Yogyakarta', 'budaya', 890000, 2, 'Stasiun Tugu', 25, 'Dua candi warisan dunia dengan pemandu sejarah.', '["Borobudur, Mendut, Malioboro", "Prambanan, Keraton, Taman Sari"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(12, 'Toraja Leluhur', 'Tana Toraja', 'Sulawesi Selatan', 'budaya', 2650000, 4, 'Bandara Sultan Hasanuddin', 16, 'Rumah Tongkonan, makam tebing, dan tradisi masyarakat Toraja.', '["Perjalanan Makassar ke Toraja", "Kete Kesu dan Londa", "Batutumonga dan pasar lokal", "Kembali ke Makassar"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(13, 'Baduy Dalam', 'Desa Kanekes', 'Banten', 'budaya', 350000, 2, 'Stasiun Rangkasbitung', 20, 'Berjalan kaki dan menginap bersama warga, mengikuti aturan adat.', '["Trekking dari Ciboleger, menginap di rumah warga", "Jembatan akar, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(14, 'Ubud Warisan Bali', 'Ubud', 'Bali', 'budaya', 1650000, 3, 'Bandara Ngurah Rai', 18, 'Pura, sawah Jatiluwih, tari tradisional, dan kelas memasak.', '["Tirta Empul dan Tegallalang", "Jatiluwih dan Taman Ayun", "Kelas memasak, pertunjukan tari"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(15, 'Trowulan Majapahit', 'Trowulan', 'Jawa Timur', 'budaya', 325000, 1, 'Stasiun Mojokerto', 30, 'Menelusuri jejak ibu kota Majapahit dalam sehari.', '["Museum Trowulan, Candi Tikus, Bajang Ratu, Maha Vihara"]', '["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]', NULL),
(16, 'Green Canyon Body Rafting', 'Pangandaran', 'Jawa Barat', 'petualangan', 575000, 2, 'Terminal Pangandaran', 20, 'Mengarungi sungai berair toska di antara tebing dengan pelampung.', '["Cagar alam Pananjung", "Body rafting Green Canyon, Batu Karas"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(17, 'Arung Jeram Citatih', 'Sukabumi', 'Jawa Barat', 'petualangan', 395000, 1, 'Stasiun Cibadak', 32, 'Rafting kelas III dengan pemandu dan perlengkapan keselamatan.', '["Briefing, arung jeram 12 km, makan siang"]', '["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]', NULL),
(18, 'Gua Pindul Jomblang', 'Gunungkidul', 'DI Yogyakarta', 'petualangan', 950000, 2, 'Stasiun Tugu', 16, 'Cave tubing Pindul dan turun tali menuju cahaya surga Jomblang.', '["Cave tubing Pindul dan Sungai Oyo", "Vertical caving Jomblang"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(19, 'Ijen Blue Fire', 'Kawah Ijen', 'Jawa Timur', 'petualangan', 465000, 2, 'Stasiun Ketapang', 24, 'Pendakian dini hari melihat api biru dan danau kawah.', '["Tiba di Banyuwangi, istirahat", "Pendakian Ijen, blue fire, sunrise"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(20, 'Loksado Bamboo Rafting', 'Loksado', 'Kalimantan Selatan', 'petualangan', 1450000, 3, 'Bandara Syamsudin Noor', 14, 'Menyusuri sungai Amandit dengan rakit bambu di Pegunungan Meratus.', '["Perjalanan ke Loksado", "Bamboo rafting dan air terjun Haratai", "Pasar terapung, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(21, 'Sumba Savana', 'Pulau Sumba', 'Nusa Tenggara Timur', 'alam', 4250000, 4, 'Bandara Tambolaka', 14, 'Bukit savana, air terjun, dan kampung adat di Sumba.', '["Danau Weekuri dan Mandorak", "Kampung Ratenggaro, Lapopu", "Bukit Wairinding, Tanggedu", "Pantai Walakiri, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(22, 'Danau Toba Samosir', 'Danau Toba', 'Sumatera Utara', 'alam', 1850000, 3, 'Bandara Silangit', 20, 'Menyeberang ke Samosir dan menikmati kaldera dari perbukitan.', '["Parapat ke Tuktuk", "Tomok, Huta Siallagan, Bukit Holbung", "Air terjun Sipiso-piso, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(23, 'Tanjung Puting Klotok', 'Tanjung Puting', 'Kalimantan Tengah', 'alam', 3950000, 3, 'Bandara Iskandar', 10, 'Hidup di perahu klotok dan bertemu orangutan di habitat aslinya.', '["Naik klotok, Tanjung Harapan", "Pondok Tanggui dan Camp Leakey", "Susur sungai, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(24, 'Wakatobi Hijau Biru', 'Wakatobi', 'Sulawesi Tenggara', 'alam', 4600000, 4, 'Bandara Matahora', 12, 'Kehidupan laut, desa Bajo, dan hutan pesisir Wangi-Wangi.', '["Tiba, pantai Waha", "Snorkeling Hoga", "Desa Bajo Mola", "Kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(25, 'Belitung Granit', 'Belitung', 'Bangka Belitung', 'alam', 1750000, 3, 'Bandara Hanandjoeddin', 22, 'Batu granit raksasa, mercusuar Lengkuas, dan danau kaolin.', '["Danau Kaolin, Tanjung Tinggi", "Island hopping Lengkuas", "Museum Kata, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(26, 'Nusa Penida Slow', 'Nusa Penida', 'Bali', 'relaksasi', 1450000, 3, 'Pelabuhan Sanur', 16, 'Tebing Kelingking dan sore santai tanpa jadwal padat.', '["Menyeberang, Crystal Bay", "Kelingking dan Broken Beach", "Pagi bebas, kembali"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(27, 'Gili Trawangan Tenang', 'Gili Trawangan', 'Nusa Tenggara Barat', 'relaksasi', 1950000, 3, 'Bandara Lombok', 16, 'Pulau tanpa kendaraan bermotor, bersepeda dan yoga pagi.', '["Menyeberang, sunset", "Yoga, snorkeling santai", "Bersepeda, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(28, 'Ciwidey Air Panas', 'Ciwidey', 'Jawa Barat', 'relaksasi', 450000, 1, 'Stasiun Bandung', 30, 'Kawah Putih, kebun teh, dan berendam air panas.', '["Kawah Putih, Rancabali, pemandian air panas"]', '["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]', NULL),
(29, 'Lembah Harau Retreat', 'Lembah Harau', 'Sumatera Barat', 'relaksasi', 1550000, 3, 'Bandara Minangkabau', 15, 'Menginap di homestay di bawah tebing dan sawah.', '["Perjalanan ke Harau", "Jalan sawah dan air terjun", "Bukittinggi, kepulangan"]', '["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]', NULL),
(30, 'Parangtritis Senja', 'Pantai Selatan Yogyakarta', 'DI Yogyakarta', 'relaksasi', 275000, 1, 'Stasiun Tugu', 30, 'Gumuk pasir, sandboarding, dan matahari terbenam.', '["Gumuk Pasir, Parangtritis, makan malam seafood"]', '["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]', NULL);
SELECT setval(pg_get_serial_sequence('trip_packages','id'), (SELECT max(id) FROM trip_packages));

COMMIT;
