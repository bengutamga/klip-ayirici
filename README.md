# Klip Ayırıcı

> ⬇️ **İndir:** [Windows (zip)](https://github.com/bengutamga/klip-ayirici/releases/latest/download/KlipAyirici-windows.zip)

Birçok kısa klipten oluşan **derleme videolarını** (kaza derlemeleri, "en iyi anlar" videoları vb.) otomatik olarak kliplerine ayıran sade bir **Windows programı**.

Videoyu pencereye sürükle; program sahne geçişlerini bulur, video adıyla bir klasör açar ve her klibi `klip-001.mp4`, `klip-002.mp4` … diye kaydeder.

- **Sürükle-bırak:** pencereye ya da `KlipAyirici.exe` simgesinin üstüne bırak; alana tıklayıp seçmek de olur. Birden çok video ya da bütün bir klasör bırakılırsa sırayla işler.
- **Kalite kaybı yok:** kesim noktası videonun anahtar karesine denk geliyorsa klip yeniden kodlanmadan, birebir kopyalanır. Denk gelmeyen nadir klipler yüksek kalitede (H.264 CRF 20) yeniden kodlanır.
- **Yanlış kesim ayıklama:** silecek geçişi, far parlaması gibi anlık değişimler klibi bölmez; kesimin öncesi ve sonrası aynı sahneyse parçalar birleşir.
- **Giriş ve kapanış logosu atılır:** baştaki ve sondaki 3 saniyeden kısa parçalar kaydedilmez. Ortada kalan kısa parça atılmaz, önceki klibe eklenir.
- **Kayıt yeri:** videonun yanı ya da seçtiğin bir klasör (hatırlanır). Diskte yer yoksa program söyler ve yeni yer sorar.
- Çince ve özel karakterli dosya adlarıyla çalışır. 5 dakikalık bir derleme yaklaşık 20-40 saniyede ayrılır.

## Kurulum

1. [Releases](../../releases) sayfasından `KlipAyirici-windows.zip` dosyasını indir.
2. Zip'i bir klasöre çıkar, içindeki `KlipAyirici.exe`'yi aç. Kurulum gerekmez.
3. İlk açılışta Windows **"Bilgisayarınız korundu"** diyebilir: **Ek bilgi → Yine de çalıştır** (program imzalı olmadığı için).

İstersen `KlipAyirici.exe`'ye sağ tıklayıp **Gönder → Masaüstü (kısayol oluştur)** ile masaüstüne kısayol koy; videoyu kısayolun üstüne bırakmak da çalışır.

## Nasıl çalışır

1. [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) `AdaptiveDetector` ile sahne geçişleri bulunur.
2. Her geçişin 0,4-1,2 saniye öncesi ve sonrası küçük karelerle karşılaştırılır; görüntü yerleşimi ve renkler çok benzerse (≥ 0,68) bu kesim yanlış sayılır ve atılır.
3. Kesimler anahtar karelere oturtulur, ffmpeg ile kaydedilir.

Kaynaktan çalıştırmak için: `pip install -r requirements.txt` ve `python klip_ayirici.py` (ffmpeg PATH'te ya da `ffmpeg/` klasöründe olmalı). Test: `python tests/test_cekirdek.py`.

## Lisans

MIT. Zip içindeki `ffmpeg/` klasöründe [BtbN FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds) derlemesi (GPL) gelir; kaynak kodu [ffmpeg.org](https://ffmpeg.org/download.html)'dadır.

---

**English:** Klip Ayırıcı ("clip splitter") is a simple Windows app that splits compilation videos into their individual clips. Drop a video on the window; it detects scene cuts (PySceneDetect), drops false cuts caused by flashes or wipers, skips short intro/outro logos and saves each clip losslessly (stream copy at keyframes) into a folder named after the video. Download the zip from Releases, extract and run `KlipAyirici.exe`.
