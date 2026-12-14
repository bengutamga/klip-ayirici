"""Klip ayirma cekirdegi: sahne bulma, yanlis kesimleri birlestirme, kesme."""
import os, shutil, subprocess, sys
from pathlib import Path

import numpy as np

from klip_dil import T

KF = 10            # benzerlik icin saniyede kare
GEN, YUK = 64, 36  # kucuk kare boyutu
GIZLI = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW


def arac(ad):
    """ffmpeg/ffprobe: once programin yanindaki, yoksa PATH'teki."""
    taban = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    exe_yani = Path(sys.executable).parent
    adaylar = [taban / f"{ad}.exe", exe_yani / f"{ad}.exe", exe_yani / "ffmpeg" / f"{ad}.exe",
               Path(__file__).parent / "ffmpeg" / f"{ad}.exe"]
    choco = Path(r"C:\ProgramData\chocolatey\lib")
    if choco.exists():  # chocolatey kisayolu konsol penceresi acabilir; gercek exe'yi kullan
        adaylar += sorted(choco.glob(f"ffmpeg*/tools/*/bin/{ad}.exe"))
    for aday in adaylar:
        if aday.exists():
            return str(aday)
    return shutil.which(ad) or ad


def calistir(komut, metin=True):
    return subprocess.run(komut, capture_output=True, creationflags=GIZLI,
                          **({"text": True, "encoding": "utf-8", "errors": "replace"} if metin else {}))


def sure(yol):
    r = calistir([arac("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                  "-of", "csv=p=0", str(yol)])
    return float(r.stdout.strip())


def video_bilgisi(yol):
    """(kare hizi, B-kare gecikmesi kare sayisi)"""
    r = calistir([arac("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                  "stream=avg_frame_rate,has_b_frames", "-of", "default=nw=1", str(yol)])
    bilgi = dict(s.split("=", 1) for s in r.stdout.split() if "=" in s)
    try:
        a, b = bilgi.get("avg_frame_rate", "30/1").split("/")
        fps = float(a) / float(b) if float(b) else 30.0
    except ValueError:
        fps = 30.0
    try:
        gecikme = int(bilgi.get("has_b_frames", "0"))
    except ValueError:
        gecikme = 0
    return fps or 30.0, gecikme


def anahtar_kareler(yol):
    r = calistir([arac("ffprobe"), "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey",
                  "-show_entries", "frame=pts_time", "-of", "csv=p=0", str(yol)])
    out = []
    for s in r.stdout.split():
        try:
            out.append(float(s.strip(",")))
        except ValueError:
            pass
    return sorted(out)


def kucuk_kareler(yol):
    r = calistir([arac("ffmpeg"), "-v", "error", "-i", str(yol), "-an", "-vf",
                  f"fps={KF},scale={GEN}:{YUK}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], metin=False)
    a = np.frombuffer(r.stdout, np.uint8)
    return a[: a.size // (GEN * YUK * 3) * GEN * YUK * 3].reshape(-1, YUK, GEN, 3), KF


def _hist(k):
    # kaba renk histogrami (4x4x4), alt %25'i (kaput) disarida birak
    k = k[: int(YUK * 0.75)] // 64
    idx = k[..., 0].astype(int) * 16 + k[..., 1] * 4 + k[..., 2]
    h = np.bincount(idx.ravel(), minlength=64).astype(float)
    return h / h.sum()


def benzerlik(kareler, fps, t):
    """Kesimden once ve sonra (0.4-1.2 sn) karelerin en yuksek benzerligi (0-1)."""
    en = 0.0
    for d1 in (0.4, 0.8, 1.2):
        i = int(round((t - d1) * fps))
        if i < 0:
            continue
        for d2 in (0.4, 0.8, 1.2):
            j = int(round((t + d2) * fps))
            if j >= len(kareler):
                continue
            a, b = kareler[i].astype(float), kareler[j].astype(float)
            # yerlesim benzerligi (gri, normalize) * renk benzerligi
            ga, gb = a.mean(2), b.mean(2)
            ga, gb = (ga - ga.mean()) / (ga.std() + 1e-6), (gb - gb.mean()) / (gb.std() + 1e-6)
            yer = max(0.0, float((ga * gb).mean()))
            renk = float(np.minimum(_hist(kareler[i]), _hist(kareler[j])).sum())
            en = max(en, yer * renk)
    return en


# ---------------------------------------------------------------- ayirma
BIRLESTIR_ESIK = 0.68   # kesim once/sonra bu kadar benzerse ayni klip sayilir
EN_KISA = 3.0           # bundan kisa parca: basta/sonda atilir, ortada oncekine eklenir
ANAHTAR_TOLERANS = 0.12


class Iptal(Exception):
    pass


def ayir(kaynak, hedef_kok, bildir=lambda yuzde, yazi: None, iptal=lambda: False):
    """kaynak videoyu kliplere ayirir; hedef_kok/<video adi>/klip-001.mp4 ...
    Donus: (klasor, parca_sayisi)."""
    from scenedetect import open_video, SceneManager
    from scenedetect.detectors import AdaptiveDetector

    kaynak = Path(kaynak)
    toplam = sure(kaynak)

    bildir(0, T("Sahne geçişleri aranıyor…", "Looking for scene changes…"))
    video = open_video(str(kaynak), backend="pyav")
    sm = SceneManager()
    sm.add_detector(AdaptiveDetector())
    kare_sayisi = max(1, int(toplam * video.frame_rate))

    import threading
    bitti = threading.Event()

    def izle():
        while not bitti.wait(0.3):
            if iptal():
                sm.stop()
            try:
                bildir(55 * video.frame_number / kare_sayisi, T("Sahne geçişleri aranıyor…", "Looking for scene changes…"))
            except Exception:
                pass
    threading.Thread(target=izle, daemon=True).start()
    try:
        sm.detect_scenes(video, show_progress=False)
    finally:
        bitti.set()
    if iptal():
        raise Iptal()
    kesimler = [a.seconds for a, _ in sm.get_scene_list()][1:]

    bildir(57, T("Yanlış kesimler ayıklanıyor…", "Removing false cuts…"))
    kk, fps = kucuk_kareler(kaynak)
    kesimler = [t for t in kesimler if benzerlik(kk, fps, t) < BIRLESTIR_ESIK]

    # anahtar kareye yapistir
    kareler = anahtar_kareler(kaynak)
    sinirlar = []
    for t in kesimler:
        yakin = min(kareler, key=lambda k: abs(k - t)) if kareler else t
        sinirlar.append(yakin if abs(yakin - t) <= ANAHTAR_TOLERANS else t)
    noktalar = [0.0] + sorted(set(sinirlar)) + [toplam]
    parcalar = [[noktalar[i], noktalar[i + 1]] for i in range(len(noktalar) - 1)]

    # kisa parcalar: basta/sonda at, ortada oncekine ekle
    while parcalar and parcalar[0][1] - parcalar[0][0] < EN_KISA:
        parcalar.pop(0)
    while parcalar and parcalar[-1][1] - parcalar[-1][0] < EN_KISA:
        parcalar.pop()
    temiz = []
    for p in parcalar:
        if temiz and p[1] - p[0] < EN_KISA:
            temiz[-1][1] = p[1]
        else:
            temiz.append(p)
    if not temiz:
        temiz = [[0.0, toplam]]

    # klasor
    klasor = Path(hedef_kok) / kaynak.stem
    n = 2
    while klasor.exists() and any(klasor.iterdir()):
        klasor = Path(hedef_kok) / f"{kaynak.stem} ({n})"
        n += 1
    klasor.mkdir(parents=True, exist_ok=True)

    kare_kumesi = set(round(k, 3) for k in kareler)
    kh, gecikme = video_bilgisi(kaynak)
    try:
        for i, (b, e) in enumerate(temiz, 1):
            if iptal():
                raise Iptal()
            bildir(60 + 40 * (i - 1) / len(temiz), T(f"Klip {i}/{len(temiz)} kaydediliyor…", f"Saving clip {i}/{len(temiz)}…"))
            kopya = b == 0.0 or round(b, 3) in kare_kumesi
            if kopya:
                # Kopya kesim anahtar kareden baslar. "6.033" gibi yuvarlanmis deger 6.0333.. anahtar
                # karesinin ONUNDE kalir ve ffmpeg bir onceki anahtar kareden baslardi (klipler
                # birbirine tasiyordu). Baslangici anahtar karenin biraz arkasina, sonu sonraki
                # anahtar karenin biraz onune yaz. Kopyada ffmpeg cozme sirasina gore durur; B-kareleri
                # yuzunden sonraki klibin ilk 'gecikme' karesi de girerdi, o kadar erken bitir.
                ss = b + 0.002 if b > 0 else 0.0
                t = e - b - 0.006 - (gecikme / kh if e < toplam - 0.05 else 0)
            else:
                ss, t = b, e - b
            komut = [arac("ffmpeg"), "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", str(kaynak),
                     "-t", f"{t:.3f}", "-map", "0:v:0", "-map", "0:a?"]
            if kopya:
                komut += ["-c", "copy", "-avoid_negative_ts", "make_zero"]
            else:
                komut += ["-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k"]
            komut += ["-movflags", "+faststart", str(klasor / f"klip-{i:03d}.mp4")]
            r = calistir(komut)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip()[-300:] or T("ffmpeg hatası", "ffmpeg error"))
    except BaseException:
        # durdurulan / hata veren iste yarim klasor kalmasin
        shutil.rmtree(klasor, ignore_errors=True)
        raise
    bildir(100, T("Bitti", "Done"))
    return klasor, len(temiz)
