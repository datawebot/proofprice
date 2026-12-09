# Naskah video ProofPrice — internal

**Satu orang presentasi. Sebelas segmen. Sekitar 15 menit.**

Suaranya sudah dibikin, tidak perlu direkam. Voice-over id-ID-ArdiNeural lewat
edge-tts, file-nya di folder `suara/` — `01.mp3` sampai `11.mp3`.

Yang jadi suara cuma teks bertanda `>`. Baris `*Layar: ...*` itu catatan untuk
menyusun gambarnya, tidak ikut dibaca.

Versi panjang yang 28 menit disimpan di `naskah-panjang-28menit.md`, kalau
sewaktu-waktu perlu bahan yang lebih lengkap.

## Kalau ada kalimat yang mau diubah

    python bikin-suara.py --only=07

Ganti `07` dengan nomor segmennya, atau hapus `--only=` untuk membikin ulang
semuanya. Jeda antar paragraf diatur lewat `GAP` di `bikin-suara.py`, kecepatan
bicara lewat `RATE`.

Jeda di dalam satu segmen datang dari batas paragraf. Jadi kalau sebuah
pertanyaan perlu digantung sebentar sebelum dijawab, pisahkan jawabannya ke
paragraf baru — jangan disambung di kalimat yang sama.

## Isinya apa dan tidak apa

Ini soal **konsep, konteks, dan mau jualan ke siapa.** Titik. Tidak ada biaya
per baris, tidak ada model harga, tidak ada proyeksi pendapatan, tidak ada janji
hasil. Itu obrolan lain, nanti, waktu konsepnya sudah disetujui.

---

# Bagian satu — Masalahnya

## 01 — Kolom yang kosong · ±95 detik

> Oke. Sebelum aku cerita mau bangun apa, aku jelasin masalahnya dulu. Kalau bagian ini tidak kebayang, sisanya tidak akan nyambung.
>
> Di Amerika, tiap kali ada klaim asuransi untuk isi rumah — kebakaran, banjir, kemalingan — ujungnya selalu ada satu dokumen. Namanya Schedule of Loss. Isinya daftar barang, satu baris satu barang, panjang ke bawah.
>
> Di dokumen itu ada satu kolom. Replacement Cost Value. Artinya: berapa duit untuk beli gantinya, yang baru, hari ini. Dan kolom itu yang menentukan duitnya cair berapa.
>
> Terus yang mengisi kolom itu siapa? Asuransinya, kalau logikanya normal.
>
> Bukan. Yang mengisi justru yang mengajukan klaimnya. Jadi perusahaan restorasi, atau public adjuster, atau pemilik rumahnya sendiri — yang rumahnya baru saja kebakaran.
>
> Dan kolom itu datangnya kosong.
>
> Ini contoh nyatanya. Schedule of Loss punya Encircle, salah satu software yang paling ramai dipakai di industri ini. Lima belas baris. Yang kolom harganya terisi: satu. Satu dari lima belas.
>
> Terus sekarang diisinya bagaimana? Manusia. Satu baris, satu baris, dicarikan harganya di internet. Bahkan sudah ada perusahaan yang membayar orang khusus untuk pekerjaan ini saja.
>
> CoreLogic — perusahaan data properti besar — menulis sendiri di blognya bahwa mencari harga pengganti untuk barang pribadi itu bisa makan waktu berbulan-bulan riset internet.
>
> Dan klaim yang kami pakai untuk uji coba ini isinya tiga ribu tiga ratus baris. Satu rumah. Satu kebakaran. Tiga ribu tiga ratus baris yang kolom harganya kosong.

*Layar: Schedule of Loss, kolom RCV kosong disorot.*

---

## 02 — RCV dan ACV · ±65 detik

> Sebentar, ada dua istilah yang harus aku jelaskan dulu, karena dipakai terus sampai akhir.
>
> RCV, Replacement Cost Value. Itu harga barangnya kalau beli baru sekarang, yang setara dengan yang rusak.
>
> ACV, Actual Cash Value. Itu RCV tadi dikurangi penyusutan, karena barangnya sudah terpakai sekian tahun.
>
> Contohnya dari klaim yang kami pakai. Ada kasur merek Aireloom. Yang baru dan setara harganya sembilan ribu tiga ratus dolar — itu RCV-nya. Tapi kasurnya sudah dipakai lima tahun, sementara umur pakai kasur dihitung lima belas tahun. Jadi susutnya sepertiga. ACV-nya tinggal enam ribu dua ratus.
>
> Isi rumah defaultnya dibayar pakai ACV. Yang mau dibayar RCV harus beli endorsement tambahan, dan preminya lebih mahal.
>
> Tapi ini yang penting. Mau polisnya RCV atau ACV, angka harga penggantinya tetap harus dicari duluan — karena ACV tidak bisa dihitung kalau RCV-nya belum ketemu.
>
> Jadi yang kami kerjakan ini terpakai untuk dua-duanya.

*Layar: tiga kartu RCV → penyusutan → ACV.*

---

# Bagian dua — Konsepnya

## 03 — Idenya apa · ±80 detik

> Jadi yang mau kami bangun begini.
>
> Dia membaca daftar barangnya. Lalu menentukan baris mana yang bisa dihargai dengan bukti yang bisa dipertanggungjawabkan. Lalu mengisi kolom harganya.
>
> Dan yang tidak bisa dibuktikan, tidak diberi angka sama sekali. Ditandai, dan alasannya ditulis di situ juga.
>
> Ini biasanya langsung diprotes. Kenapa? Kan lebih bagus kalau terisi semua.
>
> Justru kebalikannya. Dan ini keputusan paling penting di seluruh konsepnya.
>
> Kalau kami mengisi angka yang tidak bisa dipertanggungjawabkan, lalu ketahuan sekali saja — selesai. Orangnya tidak akan pakai lagi. Dan yang lebih parah, dia bisa kena masalah dengan asuransinya gara-gara memakai angka dari kami.
>
> Jadi lebih aman bolong, daripada salah tapi terlihat yakin. Nanti aku tunjukkan kasusnya.
>
> Masuknya file Excel apa adanya, tidak perlu dirapikan dulu. Keluarnya dua: file mereka sendiri yang sudah terisi kolomnya, dan satu paket bukti berisi dari mana tiap angka itu datang.
>
> Kenapa harus file mereka sendiri, kenapa bukan laporan dari kami? Karena yang mereka kirim ke asuransi harus dokumen mereka. Bukan laporan dari vendor asing yang harus dijelaskan dulu ke adjuster-nya. Kami cuma mengisi bagian yang bolong.

*Layar: Home aplikasi, upload file, hasil muncul.*

---

## 04 — Tidak perlu template · ±95 detik

> Tadi aku bilang masuknya Excel apa adanya. Itu bagaimana caranya, kan tiap perusahaan formatnya beda-beda?
>
> Ini pertanyaan yang paling menentukan. Ini yang membedakan antara konsep ini bisa dipakai banyak perusahaan, atau cuma bisa dipakai pengguna satu software saja.
>
> Coba bayangkan. Ada yang pakai Encircle, ada yang pakai ContentsTrack, ada yang pakai formulir dari asuransinya. Dan banyak sekali yang pakai Excel buatan sendiri — yang kolomnya diberi nama seenaknya oleh orang kantornya sepuluh tahun lalu, dan sekarang orangnya sudah resign.
>
> Jadi solusinya apa, kami buatkan profil satu-satu?
>
> Itu yang pertama kali terpikir. Dan itu salah. Karena kalau jawaban kami "kirim file Anda, nanti kami buatkan profilnya" — itu bukan produk namanya. Itu proyek. Tiap pelanggan baru butuh pekerjaan manual dari kami dulu. Jadi tidak bisa besar.
>
> Makanya pendekatannya kami balik. Mesinnya tidak mengenali template sama sekali.
>
> Dia tidak mencari "ini file Encircle" atau "ini file ContentsTrack". Dia mencari sendiri baris header-nya di dalam sheet — bisa di baris lima, bisa di baris tujuh, di mana pun — lalu memetakan tiap kolom dari namanya sendiri.
>
> Sudah diuji dengan empat file. Tiga format asli dari industri, dan satu lagi sengaja dibikin seperti buatan perusahaan kecil, yang tidak pernah kami tuliskan profilnya sama sekali.
>
> Keempatnya terbaca. Yang terakhir itu nama kolomnya Article, Make, Model No, Yrs Old, Owner Est Value. Tidak ada satu pun yang ada di kamus kami. Tapi ketemu semua.
>
> Dan dia juga menemukan kolom mana yang kosong dan harus kami isi. Jadi dia tahu jawabannya ditulis ke mana.

*Layar: sample "Unknown template", kartu pemetaan kolom.*

---

## 05 — Menolak itu bagian dari produknya · ±75 detik

> Dari tiga ribu tiga ratus baris itu, apakah semuanya dicarikan harga? Tidak.
>
> Banyak baris yang memang tidak boleh dihargai. Dan itu ketahuan hanya dari membaca filenya, sebelum mencari harga sama sekali.
>
> Contohnya: lisensi software, karena itu bukan barang retail. Kabel dan katrid printer, karena itu aksesoris yang tidak diklaim sendirian. Baris yang sudah terhitung di baris lain.
>
> Dan yang paling penting: barang yang di kolom Disposition-nya ditulis "Restore". Artinya barangnya cuma dibersihkan, bukan diganti. Jadi tidak butuh harga pengganti sama sekali.
>
> Kalau tetap diberi harga, itu bukan cuma pekerjaan sia-sia. Itu namanya menggelembungkan klaim.
>
> Dan bagi perusahaan restorasi, dituduh menggelembungkan klaim itu hal yang paling mereka hindari. Karena itu yang menghancurkan hubungan mereka dengan adjuster asuransi — dan hubungan itu modal kerja mereka. Sekali dicurigai, kering.
>
> Jadi kemampuan menolak ini bukan fitur tambahan. Justru ini yang membuat mereka berani pakai.
>
> Dari klaim Hyde, delapan ratus sembilan puluh dua baris disingkirkan lebih dulu. Hampir sepertiga.

*Layar: strip "Refused — 892 rows".*

---

## 06 — Tiga aturan, dan pasar yang benar · ±105 detik

> Untuk baris yang memang dihargai, harga pasar saja tidak cukup. Ada tiga hal yang kami paksa mesinnya periksa.
>
> Yang paling penting: mereknya harus benar-benar muncul di hasil pencarian. Terdengar sepele, tapi sebentar lagi aku tunjukkan satu kasus di mana aturan ini menyelamatkan kami dari kesalahan besar. Kalau mereknya tidak ada di hasil, barisnya tidak boleh dihitung sebagai pembanding.
>
> Kedua, penempatan kelas. Kalau di deskripsinya pemiliknya menulis "top of line", atau "custom made", atau "hand carved" — itu sinyal barangnya ada di ujung atas. Jadi angkanya diambil dari persentil atas, bukan dari tengah. Dan berlaku kebalikannya: ada tulisan "economy", diambil dari bawah.
>
> Ketiga, dan ini yang paling sering dilanggar: pasarnya harus benar. Barang antik tidak bisa dibandingkan dengan barang baru di toko, karena memang tidak ada barunya.
>
> Contohnya ini. Ada lemari china antik, kaca lengkung, di klaim Hyde. Pemiliknya mengklaim dua puluh satu ribu dolar. Kami cari di toko barang baru, hasilnya tiga ratus dolar.
>
> Kesimpulannya apa? Orangnya mengarang. Tujuh puluh kali lipat. Itu tuduhan yang berat. Dan itu salah.
>
> Kami cari di tempat yang benar — Chairish dan 1stDibs, pasar barang antik yang dipakai dealer sungguhan. Ketemu tujuh belas lemari sejenis. Kaca lengkung asli, kaki cakar, oak, tahun seribu sembilan ratusan. Rentangnya sembilan ratus dolar sampai delapan belas ribu.
>
> Jadi klaim dua puluh satu ribu itu masih tinggi. Tapi sekarang ada di dalam rentang pasar yang nyata.
>
> Itu bedanya antara menuduh orang, dan mengajak orang bernegosiasi. Padahal barangnya sama. Bedanya cuma di mana mencarinya.

*Layar: tiga kartu aturan, lalu $305 versus $900–$18.000.*

---

# Bagian tiga — Buktinya

## 07 — Yang ketemu di klaim sungguhan · ±95 detik

> Sampai sini semuanya masih konsep. Jadi: sudah pernah dicoba ke data sungguhan?
>
> Sudah, ke klaim Hyde. Itu klaim kebakaran asli tahun dua ribu delapan, diisi sendiri oleh korbannya, lalu dipublikasikan oleh organisasi nirlaba bernama United Policyholders. Jadi kami punya angka pembandingnya — bisa mengadu angka mesin dengan angka buatan manusia.
>
> Mulai dari sofa. Sofa Taylor King, diklaim sepuluh ribu lima ratus dolar. Pencariannya mengembalikan sepuluh sofa. Betul-betul sofa semua, harganya masuk akal semua.
>
> Masalahnya, yang mereknya Taylor King: nol. Tidak ada satu pun. Dan tidak ada apa pun di datanya yang memberi tahu itu — dari luar terlihat normal.
>
> Kalau aturan merek tadi tidak ada, sofa sepuluh ribu dolar itu akan dihargai dua ribu sembilan ratus. Lengkap dengan link dan tanggalnya. Jadi terlihat sudah terverifikasi, padahal salah. Dan itu jauh lebih berbahaya daripada tidak memberi angka sama sekali, karena orang jadi percaya.
>
> Tapi mesinnya tahu Taylor King itu pembuat sofa custom kelas atas. Jadi dia tidak mengambil nilai tengah dari sepuluh sofa campur aduk itu. Dia menempatkannya di antara sesamanya — Room and Board, Maiden Home. Hasilnya empat ribu empat ratus lima puluh. Masih di bawah klaim, tapi itu angka yang bisa diperdebatkan.
>
> Dan ini yang paling menarik. Ada satu kasur Aireloom yang justru pemiliknya sendiri menilainya kerendahan. Dia tulis empat ribu dua ratus, padahal pasarnya enam ribu empat ratus.
>
> Bukan karena asuransinya pelit. Tapi karena yang punya rumah tidak tahu barangnya sendiri harganya berapa.

*Layar: meter band Taylor King, lalu baris Aireloom.*

---

## 08 — Yang mereka terima · ±70 detik

> Yang kembali ke orangnya bentuknya dua file.
>
> Pertama, file mereka sendiri. Schedule of Loss punya mereka disalin, lalu diisi ke tiga kolom: Replacement Cost Value, Depreciation, dan Actual Cash Value. Sisanya tidak disentuh sama sekali. Format, rumus, catatan, warna — semuanya utuh.
>
> Kenapa seketat itu? Karena yang mereka kirim ke asuransi jadinya dokumen mereka sendiri. Kalau kami ubah bentuknya, mereka harus menjelaskan dulu ke adjuster-nya ini file apa. Itu menambah pekerjaan, bukan mengurangi.
>
> Kedua, paket buktinya. Empat sheet: ringkasan, daftar barang dengan dasar tiap angkanya, lalu sheet sumber berisi semua listing yang dipakai — nama tokonya, link-nya, tanggal dibacanya.
>
> Dan yang keempat: listing yang kami buang, beserta alasannya.
>
> Kenapa itu diberikan, kan tidak terpakai? Justru itu yang membuat adjuster percaya. Dia bisa melihat sendiri bahwa kami tidak cuma mengambil yang paling mahal lalu sisanya dikubur.
>
> Jadi yang dibuang itu bagian dari buktinya.

*Layar: dua tombol unduh, lalu Excel dengan empat sheet.*

---

# Bagian empat — Konteks bisnisnya

## 09 — Jualannya ke siapa · ±90 detik

> Ini mau dijual ke siapa. Ada dua jenis pembeli, dan cara berpikirnya berbeda jauh. Ini penting, karena kalimat jualan yang sama tidak jalan di dua-duanya.
>
> Pertama, perusahaan restorasi. Mereka yang datang setelah kebakaran atau banjir — mengangkut barang, membersihkan, menyimpan.
>
> Schedule of Loss itu keluaran mereka. Tiap pekerjaan pack-out menghasilkan satu, dan kolom harganya kosong terus tiap kali. Jadi ini pekerjaan rutin, berulang, volumenya besar.
>
> Tapi cara mereka berpikir itu soal berapa cepat selesai, dan berapa banyak tenaga yang terpakai. Mereka tidak peduli nilai klaimnya naik — karena mereka dibayar per proyek, bukan persentase dari klaim.
>
> Kedua, public adjuster. Ini berbeda total. Mereka mewakili pemilik rumah, melawan asuransi. Jadi bukan orangnya asuransi — orangnya korban. Dan mereka dibayar persentase dari hasil klaim.
>
> Jadi kalau ada baris yang dinilai kerendahan lalu ketemu, itu berpengaruh langsung ke bayaran dia.
>
> Ingat kasur Aireloom yang dinilai kerendahan tadi? Cerita itu menarik sekali bagi public adjuster. Tapi bagi perusahaan restorasi, cerita yang sama itu tidak menarik sama sekali — karena mereka tidak kebagian.
>
> Jadi ke perusahaan restorasi, yang kami ceritakan kecepatan dan pekerjaan yang terpotong. Ke public adjuster, yang kami ceritakan barang yang terlewat.
>
> Dan itu jangan sampai terbalik. Itu kesalahan yang paling gampang terjadi.

*Layar: dua kolom, restoration company dan public adjuster.*

---

## 10 — Pasar, kompetitor, dan posisi kita · ±105 detik

> Pasarnya seberapa besar. Di Amerika ada sekitar enam puluh ribu perusahaan damage restoration. Industrinya tujuh koma tujuh miliar dolar. Dan tidak ada satu pemain pun yang menguasai lebih dari lima persen — jadi terpecah sekali, isinya perusahaan-perusahaan kecil.
>
> Kompetitornya sedikit. Dan ini yang paling penting ditangkap: semuanya berjualan ke sisi seberang meja. Mereka berjualan ke asuransinya, bukan ke yang mengajukan klaim.
>
> Ada Verisk, lewat produk bernama XactContents, yang dijual sebagai pendamping Xactimate. Dan Xactimate itu dipakai dua puluh dua dari dua puluh lima perusahaan asuransi properti terbesar di Amerika. Jadi praktis standar industri.
>
> Ada Enservio, yang menjual inventaris dan penilaian langsung ke perusahaan asuransinya.
>
> Dan ada Encircle. Encircle ini menarik karena dia bukan lawan. Dia berhenti di dokumentasi lapangan — foto, pack-out, tag barang — lalu mengekspor ke XactContents untuk dihargai. Jadi dia berhenti tepat sebelum bagian yang kami kerjakan. Dia pemasok, bukan lawan.
>
> Celah antara "daftarnya sudah ada" dan "harganya sudah terisi" — itu persis tempat kami berdiri.
>
> Tapi kalau kompetitornya sebesar itu, kenapa kami bisa masuk? Ini yang harus diakui jujur.
>
> Angka dari XactContents diterima adjuster tanpa debat. Bukan karena angkanya lebih benar — tapi karena siapa yang menerbitkan.
>
> Angka kami tidak punya nama itu. Jadi harus diterima karena alasan lain: karena apa yang menempel di angkanya. Link-nya, nama tokonya, tanggal dibacanya, listing yang dibuang beserta alasannya.
>
> Jadi kami menang di transparansi, bukan di nama. Itu jalan yang jauh lebih panjang. Tapi itu satu-satunya jalan yang terbuka untuk pendatang baru.

*Layar: tabel kompetitor.*

---

# Bagian lima — Penutup

## 11 — Posisi sekarang, setelah ini apa · ±85 detik

> Jadi sekarang posisinya di mana.
>
> Konsepnya sudah jalan, bukan cuma di slide. Ada empat file klaim sungguhan yang bisa langsung dibuka, termasuk satu yang formatnya tidak pernah kami tuliskan profilnya. Dan tiap angka yang muncul bisa ditelusuri balik ke listing-nya, lengkap dengan tanggal kapan dibacanya.
>
> Yang belum ada, aku sebutkan supaya jelas, bukan disembunyikan.
>
> Kalau ada kolom yang salah terpetakan, itu belum bisa diperbaiki dari antarmukanya. Arsip lelang untuk barang antik belum terjangkau, padahal di situ harga yang benar-benar terjual.
>
> Dan yang paling besar: kami belum punya satu klien pun. Nol. Jadi semua ini belum pernah diuji ke orang sungguhan, dan aku tidak mau membuatnya seolah-olah sudah.
>
> Jadi langkah berikutnya bukan menambah fitur. Itu jebakannya — menambah fitur itu gampang dan rasanya produktif, orang bisa betah berbulan-bulan lalu merasa maju padahal tidak ke mana-mana.
>
> Langkah berikutnya: kirim satu klaim yang sudah selesai ke satu perusahaan restorasi. Klaim yang mereka sudah tahu sendiri hasilnya berapa. Lalu bandingkan dengan angka yang benar-benar mereka dapat dari asuransinya.
>
> Dan aku tidak mau menebak hasilnya sekarang. Karena kalau aku menebak, nanti aku cari pembenarannya.
>
> Yang mau aku tahu cuma satu: ini terpakai atau tidak. Dan itu bisa ketahuan dalam seminggu.
>
> Sekian, terima kasih.

*Layar: kosong, satu kalimat terakhir.*
