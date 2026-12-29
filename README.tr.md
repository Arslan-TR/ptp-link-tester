<p align="center"><img src="assets/banner.png" alt="PtP Link Tester: iki çanak anten arasında kablosuz hat" width="100%"></p>

<p align="center"><b>İki bilgisayar arasındaki hattın gerçek hızını, gecikmesini ve kaybını internetsiz ölçer.</b></p>

<p align="center"><img src="assets/flag-tr.svg" alt="🇹🇷" height="14"> <b>Türkçe</b> · <a href="README.md">English</a></p>

<p align="center">
  <a href="https://github.com/Arslan-TR/ptp-link-tester/releases/latest"><img src="https://img.shields.io/github/v/release/Arslan-TR/ptp-link-tester?label=son%20s%C3%BCr%C3%BCm&color=2568f0" alt="Son sürüm"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-16296b" alt="Windows 10 | 11">
  <img src="https://img.shields.io/badge/Python-3.8%2B-16296b" alt="Python 3.8+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisans-MIT-16296b" alt="MIT"></a>
</p>

> **English:** Offline speed / latency / jitter / packet-loss tester for a local point-to-point link between two Windows PCs. **[Read the English README](README.md)**.

<p align="center"><img src="assets/screenshot-tr.png" alt="Program penceresi: hız, gecikme, jitter ve paket kaybı kartları" width="820"><br><sub>Ekrandaki değerler örnektir.</sub></p>

## Ne ölçer?

| Ölçüm | Neyi gösterir |
|---|---|
| **Download / Upload** (Mbps) | Hattın iki yönde taşıdığı gerçek hız |
| **Gecikme / RTT** (ms) | Bir paketin gidip dönme süresi (min / ort / max) |
| **Jitter** (ms) | Gecikmenin ne kadar oynadığı |
| **Paket kaybı** (%) | Yolda kaybolan yoklamaların oranı |

- **Karşı bilgisayarı kendisi bulur**, IP girmeniz gerekmez.
- **Canlı izleme** ile anteni çevirirken hattı saniye saniye görürsünüz.
- **İnternet, DNS ya da Speedtest sunucusu kullanmaz**; yalnızca yerel ağda çalışır.
- **Ek paket istemez**: yalnızca Python standart kütüphanesi. Taşınabilir pakette Python da hazır gelir.
- **Türkçe ve İngilizce**: dil Windows'a göre seçilir, programdan değiştirilebilir.

<p align="center"><img src="assets/topology-tr.png" alt="Masaüstü PC, Ethernet, köprü 1, 5 GHz kablosuz hat, köprü 2, Ethernet, laptop" width="100%"></p>

Tenda O9 5 GHz köprü için yazıldı ve onunla denendi; aynı yerel ağdaki her kablolu / kablosuz bağlantıda kullanılabilir.

### PtP mi, PTP mi?

İsimler benziyor ama konular ayrı. Bu program **hattın performansını** ölçer, saat eşitlemez.

<p align="center"><img src="assets/ptp-tr.png" alt="PtP noktadan noktaya bağlantıdır ve bu program onu ölçer. PTP saat eşitleme protokolüdür ve bu programın konusu değildir." width="100%"></p>

> **Güvenlik:** Sunucu modunda kimlik doğrulama ve şifreleme yoktur; porta ulaşabilen herkes test başlatabilir. Yalnızca güvendiğiniz yerel ağda çalıştırın, portu internete açmayın ve iş bitince kapatın.

> **İki bilgisayarda da aynı sürümü kullanın.** v1.2 ve sonrası bir sunucuya v1.1 istemcisiyle bağlanınca gecikme testi %100 kayıp gösterir.

---

## İndir ve kullan (kurulum yok)

**[Son sürümü indirin](https://github.com/Arslan-TR/ptp-link-tester/releases/latest)**, ZIP dosyasını bir klasöre çıkarın ve **`BASLAT-START.bat`** dosyasına çift tıklayın.

| Dosya | Kime uygun |
|---|---|
| `PtP-Link-Tester-…-offline-win64.zip` (~14 MB) | **Önerilen.** Python içinde gelir; internet ve kurulum gerekmez. 64 bit Windows 10/11 |
| `PtP-Link-Tester-….zip` (~1 MB) | Python'u olanlar için. Python yoksa betik onu indirmeyi önerir |

`BASLAT-START.bat` program dosyalarını, Python 3.8+ ve tkinter'ı, 52010 portunu ve güvenlik duvarı iznini denetler. Uygun Python yoksa size sorup python.org'daki resmî paketi (~35 MB) indirir, SHA-256 ile doğrular ve yalnızca bu klasördeki `runtime` içine açar. Sisteme kurulum yapmaz, yönetici izni istemez. Kaldırmak için klasörü silin (arayüzden güvenlik duvarı izni verdiyseniz önce **İzni Kaldır**'a basın).

- Yalnızca denetlemek için: `BASLAT-START.bat --check`
- Komut satırı aracı için: `BASLAT-START.bat --mode client`
- Windows "bilgisayarınızı korudu" uyarısı gösterebilir, çünkü dosyalar imzalı değildir. Bu sayfadan indirdiyseniz **Ek bilgi → Yine de çalıştır** deyin. İsterseniz dosyayı sürüm sayfasındaki `SHA256SUMS.txt` ile karşılaştırın.

### Üç adımda test

1. Paketi **iki bilgisayarda da** açın, `BASLAT-START.bat` dosyasına çift tıklayın ve bir kez **Güvenlik Duvarı İzni**'ne basın.
2. Birinde **Sunucu (karşı uç)** seçip **Sunucuyu Başlat**'a basın.
3. Diğerinde **Hız Testi** seçiliyken **Testi Başlat**'a basın.

İkinci bilgisayar için kısa talimat: [IKINCI_BILGISAYAR.md](IKINCI_BILGISAYAR.md)

### Üstteki sahne ne anlatıyor?

İki çanak arasındaki demet süs değildir, ölçümü gösterir:

| Görüntü | Anlamı |
|---|---|
| Kesik çizgi | Bağlantı yok ya da test başlamadı |
| Çanaktan yayılan dalgalar | Karşı uç aranıyor ya da sunucu sinyal yayıyor |
| Akan demet | Hız testi sürüyor; akış yönü veri yönüdür |
| Dikey çubuklar | Her çubuk bir gecikme yoklaması (canlı izlemede bir saniye); uzun çubuk yüksek gecikme |
| Kalın kırmızı çubuk | Kayıp yoklama |

Gecikme ölçülürken sahne bilerek hareketsiz kalır, çizim ölçümü etkilemesin.

---

## 1. Mimari özet

Dosyalar: `ptp_link_test.py` ölçüm motoru ve komut satırı aracı, `ptp_gui.pyw` masaüstü arayüzüdür.

| Bileşen | Protokol | Ne ölçer |
|---|---|---|
| **TCP veri akışı** (port 52010) | Varsayılan 4 paralel TCP bağlantısı, 4 MB soket tamponu, 256 KB bloklar | Upload (client→server) ve Download (server→client) Mbps |
| **UDP echo** (aynı port 52010) | Sıra numaralı, zaman damgalı 64 baytlık yoklamalar | RTT, jitter, paket kaybı |
| **Kontrol** | Her TCP bağlantısının ilk satırı JSON başlık (`hello` / `upload` / `download`) | Sunucu sürümü, TCP bağlantı süresi |

Ölçüm detayları:
- **Throughput:** İlk 1 saniye (`--omit`) TCP slow-start nedeniyle *ısınma* olarak sayılmaz. Hız, ısınma sonrası penceredeki byte farkından hesaplanır. Saniyelik değerler canlı yazdırılır ve min/max raporlanır. Loopback testinde araç ~95 Gbps ölçtü, yani 450–600+ Mbps'lik bir hatta Python darboğaz oluşturmaz.
- **Jitter:** Ardışık başarılı RTT'lerin mutlak farklarının ortalaması (RFC 3550 yaklaşımı). Ayrıca standart sapma da raporlanır.
- **Paket kaybı:** Zaman aşımı içinde (`--timeout`, varsayılan 1 sn) dönmeyen yoklamaların oranı.
- **Erişilebilirlik:** Sistem `ping` komutu (bilgi amaçlı; ICMP engelliyse test yine devam eder) + TCP `hello` el sıkışması (zorunlu).

---

### 1.1 Otomatik bulma

IP adresi girmeniz gerekmez. Sunucu açıkken istemci şunları yapar:

1. **Sinyal gönderir:** Bilgisayardaki *tüm* ağ bağdaştırıcılarından `PTPQ` sorusu yollar (IPv4 yayın `255.255.255.255` + alt ağ yayını, IPv6 link-local çoklu yayın `ff02::7074:7031`). Sunucu ayrıca her saniye `PTPB` işareti yayar (port + 1 = 52011).
2. **Yanıtları toplar:** Sunucu kendi rastgele kimliğiyle (`id`) yanıt verir. Her yanıtın hangi bağdaştırıcıdan geldiği (ad, kablolu / kablosuz / sanal, bağlantı hızı) kaydedilir.
3. **En iyi yolu seçer:** Kablolu Ethernet → bilinmeyen → Wi-Fi → sanal (WSL/Hyper-V/Tailscale) → bu makine sırasıyla; aynı bağdaştırıcıda IPv4 önce, IPv6 link-local sonra.
4. **Doğrular:** Seçilen adrese TCP `hello` gönderir; dönen `id` sinyaldeki `id` ile eşleşmezse o adres kullanılmaz (yanlış adrese kilitlenmez).

**IP ayarı hiç yapılmamış olsa bile çalışır:** İki makine farklı alt ağda (ör. biri `192.168.1.x`, diğeri `169.254.x.x`) kalsa da IPv6 link-local adresi (`fe80::…%N`) aynı kabloya / Tenda köprüsüne bağlı iki Windows makinesini her zaman birbirine bağlar.

**Hep yeni bağlantı arar:**
- Hız testinde her adımdan (gecikme, upload, download) önce sunucu kimliği yeniden doğrulanır; cevap yoksa ağ yeniden taranır.
- Canlı izlemede 3 saniye yanıt gelmezse bağlantı yeniden aranır. Arka planda her 5 saniyede bir keşif yapılır; daha iyi bir yol çıkarsa (ör. Wi-Fi yerine kablolu) ona geçilir.

**Uyarılar:** Seçilen yol Wi-Fi, sanal bağdaştırıcı ya da 1 Gbps altı Ethernet ise (ör. 100 Mbps'te takılı kablo) rapora ve arayüzdeki "Bağlantı yolu" satırına uyarı düşer.

### 1.2 Dil

- **Otomatik:** Windows Türkçe ise Türkçe, değilse İngilizce açılır.
- **Arayüz:** Sağ üstteki listeden *Otomatik / Auto*, *Türkçe* ya da *English* seçin. Seçim hatırlanır. Test ya da sunucu çalışırken değiştirilemez.
- **Komut satırı:** `--lang tr`, `--lang en` ya da `--lang auto`.

## 2. Hazırlık (bir kez yapılır)

### 2.1 IP adresleri
Otomatik bulma sayesinde zorunlu değildir; ama sabit IP en hızlı ve en sorunsuz yoldur. İnternet/DHCP yoksa iki makineye de **aynı alt ağda statik IP** verin. Örnek (Tenda O9'un yönetim IP'si genelde `192.168.2.1` olduğu için aynı alt ağ seçilmiştir; cihazınızınkiyle çakışmayan adresler kullanın):

| Makine | IP | Maske | Ağ geçidi |
|---|---|---|---|
| Masaüstü PC | `192.168.2.10` | `255.255.255.0` | boş |
| Laptop | `192.168.2.20` | `255.255.255.0` | boş |

> Ağda DHCP veren bir modem varsa statik IP şart değildir, `ipconfig` ile IP'leri öğrenmeniz yeterli.
> Sunucu ekranında `169.254.x.x` görüyorsanız adaptöre IP atanmamış demektir.

### 2.2 Laptop'ta Wi-Fi
Test sırasında **laptop Wi-Fi'ını kapatın** (veya farklı bir alt ağda olduğundan emin olun). Aksi halde trafik PtP yerine Wi-Fi'dan gidebilir. Client çıktısındaki **"Kaynak arayüz"** satırı, trafiğin hangi yerel IP'den çıktığını gösterir. Bu, Ethernet IP'niz olmalı.

### 2.3 Windows Güvenlik Duvarı (iki makinede de)
**En kolay yol:** arayüzde **Güvenlik Duvarı İzni** butonuna basın ve yönetici iznini onaylayın. TCP 52010, UDP 52010 ve UDP 52011 (işaret) için, yalnızca **yerel ağdan** gelen bağlantılara izin eklenir. İşiniz bitince **İzni Kaldır** butonu bu izinleri siler.

Sunucu ilk açıldığında Windows izin penceresi çıkar. **Hem "Özel" hem "Ortak" ağlar** için izin verin.
İnterneti olmayan ağlar Windows'ta genelde *"Tanımlanamayan ağ" → Ortak (Public)* profiline düşer. Sadece "Özel" seçerseniz bağlantı engellenir.

<details>
<summary><b>Kuralları elle eklemek ya da silmek</b> (Yönetici PowerShell)</summary>

Eklemek için:

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester TCP" dir=in action=allow protocol=TCP localport=52010 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester UDP" dir=in action=allow protocol=UDP localport=52010 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

İstemcinin sunucu işaretini de dinleyebilmesi için (isteğe bağlı):

```powershell
netsh advfirewall firewall add rule name="PtP Link Tester Isaret" dir=in action=allow protocol=UDP localport=52011 remoteip=localsubnet,169.254.0.0/16,fe80::/10
```

Elle eklediğiniz kuralları test bitince silmek için:

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester TCP"
```

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester UDP"
```

```powershell
netsh advfirewall firewall delete rule name="PtP Link Tester Isaret"
```

</details>

Client tarafında giden bağlantılar için kural gerekmez. Araç standart kullanıcı yetkisiyle çalışır, 1024 üstü port kullanır.

---

## 3A. Arayüzle kullanım (en kolay yol)

Paketi ZIP'ten çıkardıysanız `BASLAT-START.bat` yeterlidir. Kaynak koddan çalıştırıyorsanız klasörün tamamını **iki makineye de** kopyalayın ve **`ptp_gui.pyw` dosyasına çift tıklayın.** Konsol penceresi açılmaz. Komut satırından açmak isterseniz:

```powershell
python ptp_gui.pyw
```

0. **İki makinede de** bir kez **Güvenlik Duvarı İzni** butonuna basın.
1. **Sunucu makine:** "Sunucu (karşı uç)" seçeneğini işaretleyip **Sunucuyu Başlat**'a basın. Sunucu kimlik sinyalini yaymaya başlar; log'da bağlı bağdaştırıcılar ve hızları listelenir.
2. **Diğer makine:** "Hız Testi" seçili ve **"Sunucuyu otomatik bul"** işaretliyken **Testi Başlat**'a basın. Sunucu bulunur, bulunan adres Hedef IP kutusuna yazılır ve "Bağlantı yolu" satırında hangi bağdaştırıcıdan gidildiği görünür. **Ara** butonu test başlatmadan bulunan tüm sunucuları ve yolları listeler. Kutunun işaretini kaldırırsanız yazdığınız IP önce denenir, ulaşılamazsa yine ağ taranır.
3. Testler: gecikme, upload ve download testleri sırayla çalışır. Kartlar renklenir (yeşil = iyi, turuncu = sınırda, kırmızı = sorunlu) ve alt satırda değerlendirme görünür. **JSON Kaydet** ile sonucu kaydedebilirsiniz.
4. **Hizalama / TX Power:** "Canlı İzleme" seçeneğini işaretleyip **İzlemeyi Başlat**'a basın. Her saniye RTT, jitter ve kayıp güncellenir. Durum etiketi MÜKEMMEL / İYİ / ORTA / KÖTÜ olarak gösterilir. Grafikte RTT mavi çizgiyle, kayıp yoklamalar kırmızı çizgiyle görünür; üstteki demet de aynı veriyi gösterir.

Son girilen IP, port, süre ve akış değerleri `ptp_gui_settings.json` dosyasında saklanır. Arayüz de yalnızca Python standart kütüphanesini (tkinter) kullanır, ek kurulum gerekmez.

## 3B. Komut satırıyla kullanım

<details>
<summary><b>Adımları ve seçenekleri göster</b></summary>

`ptp_link_test.py` dosyasını **iki makineye de** kopyalayın ve dosyanın bulunduğu klasörde PowerShell açın.

### Adım 1: Masaüstü PC (sunucu)

```powershell
python ptp_link_test.py --mode server
```

Ekranda bağlı bağdaştırıcılar ve hızları listelenir, kimlik sinyali yayılmaya başlar. Pencereyi açık bırakın.

### Adım 2: Laptop (tam test + özet rapor)

IP girmeden (otomatik bulma):

```powershell
python ptp_link_test.py --mode client
```

Hangi sunucuların ve yolların görüldüğünü sadece listelemek için:

```powershell
python ptp_link_test.py --mode discover
```

`--target` verirseniz önce o adres denenir, ulaşılamazsa ağ yine taranır:

```powershell
python ptp_link_test.py --mode client --target 192.168.2.10
```

Sırasıyla: erişilebilirlik → 50 yoklamalık gecikme/jitter/kayıp → 10 sn upload → 10 sn download → **Özet Rapor + Değerlendirme**.

Sonucu JSON olarak kaydetmek için:

```powershell
python ptp_link_test.py --mode client --target 192.168.2.10 --save-json sonuc_2026-11-28.json
```

### Adım 3: Canlı hizalama / TX Power ayarı

```powershell
python ptp_link_test.py --mode live --target 192.168.2.10
```

Her saniye bir satır yazar: `RTT ort (min/max) | Jitter | Kayıp | Toplam kayıp | Durum (MÜKEMMEL/İYİ/ORTA/KÖTÜ/YANIT YOK)`. Anteni çevirirken veya Tenda arayüzünde TX Power değiştirirken izleyin. `CTRL + C` ile çıkılır ve özet yazılır (`--save-json` verilmişse saniyelik veriler de kaydedilir).

### Tek komutla test + canlı izleme

```powershell
python ptp_link_test.py --mode client --target 192.168.2.10 --live-after
```

> Roller tersine çevrilebilir: sunucuyu laptopta, client'ı PC'de çalıştırabilirsiniz. "Upload" her zaman client→server yönüdür.

### Faydalı seçenekler

| Seçenek | Varsayılan | Açıklama |
|---|---|---|
| `--lang` | `auto` | `tr`, `en` ya da `auto` (Windows dili) |
| `--port` | 52010 | TCP+UDP port (iki tarafta aynı olmalı) |
| `--duration` | 10 | Her hız testinin ölçüm süresi (sn, en fazla 599) |
| `--omit` | 1 | Sayılmayan ısınma süresi (sn) |
| `--streams` | 4 | Paralel TCP akışı (en fazla 32). Hat kapasitesine ulaşılamıyorsa 8 deneyin, tek akış davranışı için 1 |
| `--count` / `--interval` | 50 / 0.1 | Gecikme testi yoklama sayısı / aralığı (sn) |
| `--timeout` | 1.0 | Yoklama zaman aşımı (sn) |
| `--tests` | `latency,upload,download` | Örn. sadece hız: `--tests upload,download` |
| `--live-probes` | 5 | Canlı modda saniyedeki yoklama sayısı |
| `--no-ping` | – | Sistem ping adımını atla |
| `--save-json DOSYA` | – | Sonuçları tarih-saatle JSON'a kaydet |

Uzun dayanıklılık testi örneği (60 sn, 8 akış):

```powershell
python ptp_link_test.py --mode client --target 192.168.2.10 --duration 60 --streams 8 --save-json uzun_test.json
```

</details>

---

## 4. Sonuçları yorumlama (150 m, 11ac, 23 dBi PtP için kaba referans)

| Metrik | İyi | Kabul edilebilir | Sorunlu |
|---|---|---|---|
| Throughput (80 MHz, 2x2) | 450–600+ Mbps | 300–450 Mbps | < 300 Mbps veya ~94 Mbps'te sabit |
| RTT ortalama | 1–3 ms | 3–6 ms | > 6 ms veya sık ani sıçramalar |
| Jitter | < 1 ms | 1–2 ms | > 2 ms |
| Paket kaybı | %0 | < %0.5 | > %1 |

---

## 5. Düşük hız / yüksek jitter hızlı kontrol listesi

**Kablo ve Ethernet tarafı**
- [ ] Sonuç **~90–95 Mbps'te takılıyorsa** bir Ethernet bağlantısı 100 Mbps'e düşmüş demektir. *Ağ Bağlantıları → Adaptör → Durum → Hız* değeri **1.0 Gbps** olmalı. Kablo (Cat5e/Cat6, 8 telin tamamı bağlı), RJ45 sıkımı, PoE adaptörünün LAN portu ve Tenda'nın LAN portu kontrol edilmeli. Kısa ve sağlam bir kabloyla tek tek deneyin.
- [ ] Dış mekân kablosunda nem, oksitlenmiş konnektör veya ezilme olup olmadığına bakın.
- [ ] PoE adaptörünün **PoE** ve **LAN** portlarının ters takılmadığından emin olun.

**Kablosuz (Tenda O9 arayüzü)**
- [ ] **Sinyal seviyesi**: hedef yaklaşık **-50 ile -65 dBm**. 150 m'de 23 dBi çanaklarla **-40 dBm'den güçlü** sinyal, alıcı doygunluğu (saturation) yapar ve hızı düşürüp jitter'ı artırır. **TX Power'ı düşürün.**
- [ ] **SNR / gürültü**: Gürültü tabanı yüksekse (örn. -85 dBm yerine -75 dBm) **kanal değiştirin** (149/153/157/161/165 arasında deneyin) ve site survey/spektrum özelliğiyle boş kanal arayın.
- [ ] **Kanal genişliği 80 MHz** mi? 20/40 MHz'te 450+ Mbps beklenmez. Parazit çoksa 40 MHz daha *kararlı* olabilir; jitter'a bakarak karar verin.
- [ ] **Hizalama**: canlı modda kayıp %0 ve RTT en düşük/sabit olana kadar yatay, sonra dikey ince ayar yapın. Tenda arayüzündeki sinyal göstergesiyle birlikte kullanın.
- [ ] **Fresnel bölgesi**: hat üzerinde ağaç, çatı veya bina kenarı olmamalı. 150 m'de 5.8 GHz için Fresnel yarıçapı orta noktada ~1.4 m'dir, antenleri gerekirse yükseltin.
- [ ] Her iki uçta **firmware güncel** ve modlar doğru (AP ↔ Client/Station) olmalı. Tenda'nın varsa TDMA/PtP optimizasyon seçeneğini deneyin.
- [ ] **Upload/Download asimetrisi** varsa iki uçtaki TX Power ve sinyal değerlerini karşılaştırın. Bir taraf doygunlukta, diğeri zayıf olabilir.

**Bilgisayar tarafı**
- [ ] Laptop **prizde** ve güç planı "Yüksek performans" olmalı. Ethernet adaptöründe *Enerji Tasarruflu Ethernet (EEE)* / *Green Ethernet* kapatılmalı.
- [ ] Laptop **Wi-Fi kapalı** olmalı ("Kaynak arayüz" satırı Ethernet IP'sini göstermeli).
- [ ] VPN, antivirüs ağ filtresi ve yoğun arka plan indirmeleri test sırasında kapalı olmalı.
- [ ] Önce iki bilgisayarı **doğrudan tek kabloyla** bağlayıp test edin. Bu, PC/NIC'in kendi tavanını gösterir (≈940 Mbps beklenir). Böylece sorunun köprüde mi bilgisayarda mı olduğunu ayırabilirsiniz.
- [ ] Hız tavanda değilse `--streams 8` deneyin. Tek akışla (`--streams 1`) düşük, çok akışla yüksekse sorun gecikme/pencere kaynaklıdır, hat kapasitesi değildir.

**Bağlanamıyorsa**
- [ ] Sunucu "port açılamadı" (WinError 10013) diyorsa Windows portu Hyper-V / WSL / Docker için ayırmış olabilir. `netsh int ipv4 show excludedportrange protocol=udp` ile bakın ve **iki makinede de aynı** başka portu seçin.
- [ ] Sunucu çalışıyor mu, IP doğru mu, iki makine aynı alt ağda mı?
- [ ] Sunucu makinede güvenlik duvarı izni **Ortak (Public)** profil için de verildi mi? (Bkz. 2.3)
- [ ] Gecikme testinde %100 kayıp var ama hız testi çalışıyorsa UDP 52010 engellenmiştir ya da iki bilgisayarda farklı sürümler vardır. UDP kuralını ekleyin, sürümleri eşitleyin.
- [ ] Sistem ping'i 0 yanıt veriyor ama TCP `hello` başarılıysa ICMP engellenmiştir. Bu durum test için sorun değildir.

---

## Lisans

[MIT](LICENSE)
