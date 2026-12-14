"""Klip ayirma testi: sahte bir derleme videosu uretir ve dogru bolunuyor mu bakar.

Kontrol edilenler (her biri gercekte goruldu):
  - 5 farkli sahne -> 5 klip
  - sahnenin ortasindaki anlik beyaz parlama (silecek / far gibi) klibi BOLMEMELI
  - sondaki 1.5 sn'lik logo atilmali
  - Cince / bosluklu dosya adi sorun cikarmamali
  - kesimler kayik olmamali (her klip ~6 sn)

Calistirma:  python tests/test_cekirdek.py          (cekirdegi dener)
             python tests/test_cekirdek.py EXE      (derlenmis programi --self-test ile dener)
"""
import subprocess, sys, tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))
import klip_cekirdek as kc  # noqa: E402

SAHNE = 6.0
KAYNAKLAR = [
    "testsrc2=s=640x360:r=30",
    "smptebars=s=640x360:r=30",          # bu sahnenin ortasinda parlama var
    "mandelbrot=s=640x360:r=30",
    "rgbtestsrc=s=640x360:r=30",
    "testsrc=s=640x360:r=30,hue=h=120",
]


def sahte_derleme(klasor: Path) -> Path:
    ff = kc.arac("ffmpeg")
    parcalar = []
    for i, src in enumerate(KAYNAKLAR):
        p = klasor / f"p{i}.mp4"
        vf = "format=yuv420p"
        if i == 1:  # 3. saniyede 3 karelik beyaz parlama
            vf = "drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill:enable='between(t,3,3.1)'," + vf
        subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", src,
                        "-f", "lavfi", "-i", f"sine=f={300 + 100 * i}:d={SAHNE}",
                        "-t", str(SAHNE), "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac",
                        "-shortest", str(p)], check=True)
        parcalar.append(p)
    logo = klasor / "logo.mp4"
    subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x202020:s=640x360:r=30:d=1.5",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "1.5",
                    "-vf", "drawbox=x=220:y=140:w=200:h=80:color=red:t=fill,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(logo)], check=True)
    parcalar.append(logo)
    liste = klasor / "liste.txt"
    liste.write_text("".join(f"file '{p.as_posix()}'\n" for p in parcalar), encoding="utf-8")
    cikti = klasor / "2022交通事故合集 (第33期) test.mp4"
    subprocess.run([ff, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(liste),
                    "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", str(cikti)], check=True)
    return cikti


def denetle(klasor: Path):
    klipler = sorted(klasor.glob("klip-*.mp4"))
    sureler = [round(kc.sure(k), 2) for k in klipler]
    print("klipler:", sureler)
    assert len(klipler) == len(KAYNAKLAR), f"{len(KAYNAKLAR)} klip bekleniyordu, {len(klipler)} cikti: {sureler}"
    for s in sureler:
        assert abs(s - SAHNE) < 0.6, f"klip suresi {s} sn, ~{SAHNE} bekleniyordu: {sureler}"
    # kare sayisi: klip baska sahneden kare tasimamali (B-kare gecikmesi hatasi, 2026-12-14)
    beklenen = int(SAHNE * 30)
    for k in klipler:
        r = kc.calistir([kc.arac("ffprobe"), "-v", "error", "-count_frames", "-select_streams", "v:0",
                         "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(k)])
        n = int(r.stdout.strip())
        print(k.name, n, "kare")
        assert beklenen - 2 <= n <= beklenen + 1, f"{k.name}: {n} kare, {beklenen} bekleniyordu (fazlasi komsu sahneden)"


def main():
    exe = str(Path(sys.argv[1]).resolve()) if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        video = sahte_derleme(t)
        hedef = t / "cikti"
        if exe:
            sonuc = t / "sonuc.txt"
            r = subprocess.run([exe, "--self-test", str(video), str(hedef), str(sonuc)], timeout=600)
            metin = sonuc.read_text(encoding="utf-8") if sonuc.exists() else f"sonuc yok (cikis {r.returncode})"
            print("EXE:", metin)
            assert metin.startswith("OK"), metin
            klasor = Path(metin.split("|", 1)[1].strip())
        else:
            # Durdur: kesim sirasinda durdurulan is yarim klasor birakmamali (2026-12-14)
            durum = {"dur": False}

            def bildir(_y, yazi):
                if yazi.startswith(("Klip 2/", "Saving clip 2/")):
                    durum["dur"] = True
            try:
                kc.ayir(video, t / "durdur", bildir=bildir, iptal=lambda: durum["dur"])
                raise AssertionError("durdurma calismadi")
            except kc.Iptal:
                pass
            kalan = list((t / "durdur").glob("*/klip-*.mp4"))
            assert not kalan, f"durdurulan isten dosya kaldi: {kalan}"
            print("durdurma: yarim klasor kalmadi")
            klasor, n = kc.ayir(video, hedef)
        assert klasor.name.startswith("2022交通事故合集"), klasor
        denetle(klasor)
    print("TAMAM")


if __name__ == "__main__":
    main()
