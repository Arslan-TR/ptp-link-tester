# İkinci bilgisayar (test eden taraf) için talimat

**Türkçe** | [English](SECOND_PC.md)

Bu klasör, Tenda O9 PtP bağlantısının diğer ucundaki bilgisayara kopyalandı. Bu bilgisayar **testi başlatan taraftır**. Karşı uçtaki bilgisayar **Sunucu** modunda çalışır.

---

## 1. Gerekenler

- **En kolayı:** `offline-win64` paketini kullanın. Python içindedir; `BASLAT-START.bat` dosyasına çift tıklamanız yeterli. Buradaki Python adımlarını atlayabilirsiniz.
- Yalnızca program dosyalarını kopyaladıysanız **Python 3.8 veya üstü** kurulu olmalı. Kontrol etmek için PowerShell'de:

  ```powershell
  python --version
  ```

  Kurulu değilse internet varken python.org'dan kurun ve kurulumda **"Add python.exe to PATH"** kutusunu işaretleyin. Başka bir paket gerekmez.
- Klasördeki şu iki dosya aynı klasörde durmalı: `ptp_link_test.py` ve `ptp_gui.pyw`. İki bilgisayarda da aynı sürümü kullanın.

## 2. Bağlantıyı hazırlayın

1. Kabloyu **PoE adaptörünün LAN portuna** takın. **PoE portuna asla bilgisayar takmayın.**
2. **Wi-Fi'ı kapatın.** Açık kalırsa test PtP yerine Wi-Fi üzerinden gidebilir. Program bu durumda uyarı verir.
3. **Ethernet hızını kontrol edin.** **Ayarlar → Ağ ve İnternet → Ethernet** ekranında hız **1 Gbps** görünmeli. 100 Mbps görünüyorsa sonuç ~94 Mbps'i geçmez. Kabloyu, portu ya da PoE adaptörünü kontrol edin.
4. IP ayarı **zorunlu değildir.** Program karşı bilgisayarı sinyalle kendisi bulur. İsterseniz sabit IP verebilirsiniz; aşağıdaki "Sabit IP" bölümüne bakın.

## 3. Programı açın

1. **`BASLAT-START.bat`** dosyasına çift tıklayın (ortamı denetler, eksikse hazırlar). Python kuruluysa **`ptp_gui.pyw`** dosyasını da doğrudan açabilirsiniz.
2. "Bu dosyayı nasıl açmak istiyorsunuz?" sorulursa **Python** seçin ve **Her zaman** deyin.

Dil Windows'a göre seçilir (Türkçe ya da İngilizce). Sağ üstten değiştirebilirsiniz.

## 4. Güvenlik duvarı izni (bir kez)

Arayüzde **Güvenlik Duvarı İzni** butonuna basın ve çıkan yönetici iznine **Evet** deyin.

Windows ayrıca "Windows Güvenlik Uyarısı" penceresi açarsa **Özel** ve **Ortak** ağların ikisini de işaretleyip **İzin ver** deyin.

## 5. Testi başlatın

1. Önce karşı bilgisayarda arayüzün **Sunucu** modunda başlatıldığından emin olun.
2. Bu bilgisayarda **Hız Testi** seçeneğini işaretleyin. Program açılırken "Sunucu" seçili gelebilir; mutlaka değiştirin, iki tarafta da Sunucu açılırsa test başlamaz.
3. **"Sunucuyu otomatik bul (IP üzerinden sinyal)"** kutusu işaretli olsun.
4. **Testi Başlat**'a basın.

Ardından program şunları yapar:

- Karşı bilgisayarı bulur ve adresini **Hedef IP** kutusuna yazar.
- **Bağlantı yolu** satırında testin hangi bağdaştırıcıdan gittiğini gösterir. Burada **Ethernet · kablolu · 1 Gbps** görmelisiniz. Turuncu bir uyarı çıkarsa okuyun.
- Sırasıyla gecikme, upload ve download testlerini yapar. Toplam süre yaklaşık 30 saniyedir.
- Sonunda değerlendirmeyi gösterir. **JSON Kaydet** ile sonucu dosyaya kaydedebilirsiniz.

**Ara** butonu, test başlatmadan bulunan sunucuları ve tüm yolları log ekranında listeler. Bağlantıyı kontrol etmek için kullanışlıdır.

## 6. Anten hizalama (canlı izleme)

1. **Canlı İzleme** seçeneğini işaretleyip **İzlemeyi Başlat**'a basın.
2. Her saniye gecikme, jitter ve kayıp güncellenir. Durum etiketi MÜKEMMEL / İYİ / ORTA / KÖTÜ olarak gösterilir.
3. Anteni yavaşça çevirin: kayıp **%0**'a, gecikme en düşüğe indiğinde hizalama iyidir.

Bağlantı koparsa program 3 saniye içinde yeniden arar ve kendiliğinden devam eder.

## 7. Sorun çıkarsa

| Belirti | Ne yapmalı |
|---|---|
| Alt satırda "Sunucu aranıyor… N. deneme" sürekli artıyor | Program hata vermez, bulana kadar arar; bulunca testi kendisi başlatır. Vazgeçmek için **Durdur**. Uzun sürerse: karşı bilgisayarda Sunucu modu açık mı? Kablo, PoE adaptörü ve Tenda bağlantısı takılı mı ("kablo yok" uyarısı çıkıyorsa bu uçta fiziksel bağlantı yoktur)? İki bilgisayarda da Güvenlik Duvarı İzni verildi mi? |
| "Sinyal alındı ama TCP bağlantısı kurulamadı" | **Karşı (sunucu) bilgisayarda** Güvenlik Duvarı İzni butonuna basın. |
| Yol satırında **KABLOSUZ** yazıyor | Wi-Fi'ı kapatıp testi tekrarlayın. |
| Hız ~94 Mbps'te kalıyor | Bir uçta Ethernet 100 Mbps'te bağlı. Kabloyu (8 telli Cat5e/Cat6) veya PoE adaptörünü değiştirin. |
| Kayıp yüksek, hız düşük | Antenler masada yan yanaysa TX Power'ı düşürün. 150 m'de hizalamayı Canlı İzleme ile yapın. |

Bir sorun çıkarsa log ekranının (alttaki siyah alan) ekran görüntüsünü alın.

## Sabit IP (isteğe bağlı)

Otomatik bulma için gerekmez. Yine de vermek isterseniz Yönetici PowerShell'de çalıştırın. Bağdaştırıcının adı farklıysa `Get-NetAdapter` ile bakın.

```powershell
netsh interface ipv4 set address name="Ethernet" static 192.168.2.20 255.255.255.0
```

Test bitince otomatik IP'ye geri dönmek için:

```powershell
netsh interface ipv4 set address name="Ethernet" dhcp
```

## Komut satırıyla (isteğe bağlı)

Klasörde PowerShell açıp çalıştırın. Tam test:

```powershell
python ptp_link_test.py --mode client
```

Canlı izleme:

```powershell
python ptp_link_test.py --mode live
```

Bulunan sunucuları listelemek:

```powershell
python ptp_link_test.py --mode discover
```
