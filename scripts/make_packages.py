"""Membuat data/packages.json (30 paket DEMO). Ubah di sini lalu jalankan ulang."""
import json
from pathlib import Path

# nama | destinasi | provinsi | harga | hari | titik kumpul | kuota | deskripsi | agenda per hari (;)
RAW = {
"bahari": """
Labuan Bajo Phinisi|Labuan Bajo|Nusa Tenggara Timur|3850000|3|Bandara Komodo|16|Menginap di kapal phinisi, menyusuri Pulau Padar dan Taman Nasional Komodo.|Naik kapal, Pulau Kelor, sunset Kalong;Trekking Padar, Pink Beach, Pulau Komodo;Manta Point, Pulau Kanawa, kembali
Raja Ampat Piaynemo|Raja Ampat|Papua Barat Daya|7900000|4|Pelabuhan Waisai|12|Gugusan karst Piaynemo dan snorkeling di salah satu perairan terkaya di dunia.|Tiba di Waisai, desa Arborek;Piaynemo dan Telaga Bintang;Pasir Timbul, Friwen, snorkeling;Pasar Waisai, kepulangan
Karimunjawa Santai|Karimunjawa|Jawa Tengah|1250000|3|Pelabuhan Kartini Jepara|20|Island hopping, snorkeling, dan ikan bakar di tepi pantai.|Menyeberang, sunset Bukit Love;Island hopping dan snorkeling;Mangrove, oleh-oleh, kembali
Derawan Ubur-Ubur|Kepulauan Derawan|Kalimantan Timur|3400000|4|Bandara Kalimarau Berau|14|Berenang bersama ubur-ubur tanpa sengat di Kakaban dan melihat penyu.|Perjalanan ke Derawan;Maratua dan Kakaban;Sangalaki dan penyu;Kembali ke Berau
Pahawang Sehari|Pulau Pahawang|Lampung|375000|1|Dermaga Ketapang|30|Trip sehari snorkeling di spot Nemo, cocok untuk pemula.|Menyeberang, snorkeling tiga spot, makan siang, kembali
""",
"pegunungan": """
Bromo Sunrise|Gunung Bromo|Jawa Timur|485000|2|Stasiun Malang|24|Naik jeep mengejar matahari terbit di Penanjakan lalu ke kawah.|Berangkat tengah malam dari Malang;Penanjakan, lautan pasir, kawah, Bukit Teletubbies
Rinjani Sembalun|Gunung Rinjani|Nusa Tenggara Barat|2750000|3|Desa Sembalun|12|Pendakian dengan porter menuju puncak 3.726 mdpl dan Danau Segara Anak.|Sembalun ke Plawangan;Summit lalu turun ke danau;Turun via Senaru
Prau Dieng|Dataran Tinggi Dieng|Jawa Tengah|550000|2|Terminal Wonosobo|25|Pendakian ringan dengan panorama Sindoro dan Sumbing saat fajar.|Kawah Sikidang, mendaki Prau, berkemah;Sunrise, Telaga Warna, kembali
Kerinci Atap Sumatra|Gunung Kerinci|Jambi|2950000|4|Bandara Depati Parbo|10|Gunung api tertinggi di Indonesia untuk pendaki berpengalaman.|Menuju Kersik Tuo;Pendakian ke Shelter 2;Summit dan turun;Kebun teh, kepulangan
Papandayan Camping|Gunung Papandayan|Jawa Barat|425000|2|Terminal Guntur Garut|25|Jalur ramah pemula melewati kawah dan Hutan Mati.|Kawah, trekking ke Pondok Saladah, berkemah;Hutan Mati, Tegal Alun, turun
""",
"budaya": """
Borobudur Prambanan|Yogyakarta|DI Yogyakarta|890000|2|Stasiun Tugu|25|Dua candi warisan dunia dengan pemandu sejarah.|Borobudur, Mendut, Malioboro;Prambanan, Keraton, Taman Sari
Toraja Leluhur|Tana Toraja|Sulawesi Selatan|2650000|4|Bandara Sultan Hasanuddin|16|Rumah Tongkonan, makam tebing, dan tradisi masyarakat Toraja.|Perjalanan Makassar ke Toraja;Kete Kesu dan Londa;Batutumonga dan pasar lokal;Kembali ke Makassar
Baduy Dalam|Desa Kanekes|Banten|350000|2|Stasiun Rangkasbitung|20|Berjalan kaki dan menginap bersama warga, mengikuti aturan adat.|Trekking dari Ciboleger, menginap di rumah warga;Jembatan akar, kembali
Ubud Warisan Bali|Ubud|Bali|1650000|3|Bandara Ngurah Rai|18|Pura, sawah Jatiluwih, tari tradisional, dan kelas memasak.|Tirta Empul dan Tegallalang;Jatiluwih dan Taman Ayun;Kelas memasak, pertunjukan tari
Trowulan Majapahit|Trowulan|Jawa Timur|325000|1|Stasiun Mojokerto|30|Menelusuri jejak ibu kota Majapahit dalam sehari.|Museum Trowulan, Candi Tikus, Bajang Ratu, Maha Vihara
""",
"petualangan": """
Green Canyon Body Rafting|Pangandaran|Jawa Barat|575000|2|Terminal Pangandaran|20|Mengarungi sungai berair toska di antara tebing dengan pelampung.|Cagar alam Pananjung;Body rafting Green Canyon, Batu Karas
Arung Jeram Citatih|Sukabumi|Jawa Barat|395000|1|Stasiun Cibadak|32|Rafting kelas III dengan pemandu dan perlengkapan keselamatan.|Briefing, arung jeram 12 km, makan siang
Gua Pindul Jomblang|Gunungkidul|DI Yogyakarta|950000|2|Stasiun Tugu|16|Cave tubing Pindul dan turun tali menuju cahaya surga Jomblang.|Cave tubing Pindul dan Sungai Oyo;Vertical caving Jomblang
Ijen Blue Fire|Kawah Ijen|Jawa Timur|465000|2|Stasiun Ketapang|24|Pendakian dini hari melihat api biru dan danau kawah.|Tiba di Banyuwangi, istirahat;Pendakian Ijen, blue fire, sunrise
Loksado Bamboo Rafting|Loksado|Kalimantan Selatan|1450000|3|Bandara Syamsudin Noor|14|Menyusuri sungai Amandit dengan rakit bambu di Pegunungan Meratus.|Perjalanan ke Loksado;Bamboo rafting dan air terjun Haratai;Pasar terapung, kepulangan
""",
"alam": """
Sumba Savana|Pulau Sumba|Nusa Tenggara Timur|4250000|4|Bandara Tambolaka|14|Bukit savana, air terjun, dan kampung adat di Sumba.|Danau Weekuri dan Mandorak;Kampung Ratenggaro, Lapopu;Bukit Wairinding, Tanggedu;Pantai Walakiri, kepulangan
Danau Toba Samosir|Danau Toba|Sumatera Utara|1850000|3|Bandara Silangit|20|Menyeberang ke Samosir dan menikmati kaldera dari perbukitan.|Parapat ke Tuktuk;Tomok, Huta Siallagan, Bukit Holbung;Air terjun Sipiso-piso, kembali
Tanjung Puting Klotok|Tanjung Puting|Kalimantan Tengah|3950000|3|Bandara Iskandar|10|Hidup di perahu klotok dan bertemu orangutan di habitat aslinya.|Naik klotok, Tanjung Harapan;Pondok Tanggui dan Camp Leakey;Susur sungai, kepulangan
Wakatobi Hijau Biru|Wakatobi|Sulawesi Tenggara|4600000|4|Bandara Matahora|12|Kehidupan laut, desa Bajo, dan hutan pesisir Wangi-Wangi.|Tiba, pantai Waha;Snorkeling Hoga;Desa Bajo Mola;Kepulangan
Belitung Granit|Belitung|Bangka Belitung|1750000|3|Bandara Hanandjoeddin|22|Batu granit raksasa, mercusuar Lengkuas, dan danau kaolin.|Danau Kaolin, Tanjung Tinggi;Island hopping Lengkuas;Museum Kata, kepulangan
""",
"relaksasi": """
Nusa Penida Slow|Nusa Penida|Bali|1450000|3|Pelabuhan Sanur|16|Tebing Kelingking dan sore santai tanpa jadwal padat.|Menyeberang, Crystal Bay;Kelingking dan Broken Beach;Pagi bebas, kembali
Gili Trawangan Tenang|Gili Trawangan|Nusa Tenggara Barat|1950000|3|Bandara Lombok|16|Pulau tanpa kendaraan bermotor, bersepeda dan yoga pagi.|Menyeberang, sunset;Yoga, snorkeling santai;Bersepeda, kepulangan
Ciwidey Air Panas|Ciwidey|Jawa Barat|450000|1|Stasiun Bandung|30|Kawah Putih, kebun teh, dan berendam air panas.|Kawah Putih, Rancabali, pemandian air panas
Lembah Harau Retreat|Lembah Harau|Sumatera Barat|1550000|3|Bandara Minangkabau|15|Menginap di homestay di bawah tebing dan sawah.|Perjalanan ke Harau;Jalan sawah dan air terjun;Bukittinggi, kepulangan
Parangtritis Senja|Pantai Selatan Yogyakarta|DI Yogyakarta|275000|1|Stasiun Tugu|30|Gumuk pasir, sandboarding, dan matahari terbenam.|Gumuk Pasir, Parangtritis, makan malam seafood
""",
}
FAS = {1: ["Transportasi lokal", "Pemandu", "Tiket masuk", "Makan siang", "Dokumentasi"]}
out = []
for kategori, block in RAW.items():
    for line in block.strip().splitlines():
        n, d, pr, h, hr, tk, q, desc, agenda = line.split("|")
        hr = int(hr)
        fas = FAS[1] if hr == 1 else ["Transportasi lokal", "Penginapan", "Makan sesuai jadwal", "Pemandu", "Tiket masuk", "Dokumentasi"]
        out.append(dict(id=len(out) + 1, nama=n, destinasi=d, provinsi=pr, kategori=kategori, harga=int(h),
                        durasi_hari=hr, titik_kumpul=tk, kuota=int(q), deskripsi=desc,
                        itinerary=agenda.split(";"), fasilitas=fas, foto_url=None))
assert len(out) == 30 and all(len(p["itinerary"]) == p["durasi_hari"] for p in out if p["durasi_hari"] > 1)
Path(__file__).resolve().parent.parent.joinpath("data/packages.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print(len(out), "paket")
