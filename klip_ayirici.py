"""Klip Ayırıcı: derleme videosunu sürükle-bırak ile kliplere ayıran sade pencere."""
import json, os, queue, shutil, subprocess, sys, threading, traceback
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from tkinterdnd2 import DND_FILES, TkinterDnD

import klip_cekirdek as kc

VIDEO_UZANTI = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv", ".m4v", ".ts"}
UYGULAMA_KLASORU = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
AYAR = UYGULAMA_KLASORU / "ayarlar.json"

ARKA, KART, VURGU, YAZI, SOLUK = "#1e1f24", "#2a2c33", "#4f8cff", "#f1f2f4", "#9aa0aa"


def ayar_oku():
    try:
        return json.loads(AYAR.read_text(encoding="utf-8"))
    except Exception:
        return {"yer": "yanina", "klasor": ""}


def ayar_yaz(a):
    try:
        AYAR.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


class Uygulama:
    def __init__(self, kok):
        self.kok = kok
        self.ayar = ayar_oku()
        self.is_kuyrugu = queue.Queue()
        self.olaylar = queue.Queue()
        self.iptal_istendi = False
        self.bekleyen = 0

        kok.title("Klip Ayırıcı")
        kok.configure(bg=ARKA)
        kok.geometry("560x520")
        kok.minsize(460, 440)
        stil = ttk.Style()
        stil.theme_use("clam")
        stil.configure("Mavi.Horizontal.TProgressbar", troughcolor=KART, background=VURGU,
                       bordercolor=KART, lightcolor=VURGU, darkcolor=VURGU)

        # bırakma alanı
        self.alan = tk.Label(kok, text="Videoyu buraya sürükle\n\nya da tıklayıp seç",
                             bg=KART, fg=YAZI, font=("Segoe UI", 15), cursor="hand2",
                             relief="flat", highlightthickness=2, highlightbackground="#3a3d46")
        self.alan.pack(fill="x", padx=18, pady=(18, 10), ipady=46)
        self.alan.bind("<Button-1>", lambda e: self.dosya_sec())
        for w in (self.alan, kok):
            w.drop_target_register(DND_FILES)
            w.dnd_bind("<<DropEnter>>", lambda e: (self.alan.config(highlightbackground=VURGU), e.action)[1])
            w.dnd_bind("<<DropLeave>>", lambda e: (self.alan.config(highlightbackground="#3a3d46"), e.action)[1])
            w.dnd_bind("<<Drop>>", self.birakildi)

        # kayıt yeri
        yer = tk.Frame(kok, bg=ARKA)
        yer.pack(fill="x", padx=18)
        tk.Label(yer, text="Kayıt yeri:", bg=ARKA, fg=SOLUK, font=("Segoe UI", 10)).pack(side="left")
        self.yer_yazi = tk.Label(yer, bg=ARKA, fg=YAZI, font=("Segoe UI", 10), anchor="w")
        self.yer_yazi.pack(side="left", fill="x", expand=True, padx=6)
        tk.Button(yer, text="Değiştir", command=self.yer_degistir, bg=KART, fg=YAZI, relief="flat",
                  activebackground="#3a3d46", activeforeground=YAZI, font=("Segoe UI", 9), padx=10).pack(side="right")
        self.yer_goster()

        # durum
        self.durum = tk.Label(kok, text="Hazır", bg=ARKA, fg=SOLUK, font=("Segoe UI", 10), anchor="w")
        self.durum.pack(fill="x", padx=18, pady=(16, 4))
        self.cubuk = ttk.Progressbar(kok, style="Mavi.Horizontal.TProgressbar", maximum=100)
        self.cubuk.pack(fill="x", padx=18)
        self.iptal_dugme = tk.Button(kok, text="Durdur", command=self.iptal, bg=KART, fg=YAZI, relief="flat",
                                     activebackground="#3a3d46", activeforeground=YAZI, font=("Segoe UI", 9),
                                     padx=10, state="disabled")
        self.iptal_dugme.pack(anchor="e", padx=18, pady=6)

        # bitenler
        tk.Label(kok, text="Bitenler (çift tıkla: klasörü aç)", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=18)
        self.liste = tk.Listbox(kok, bg=KART, fg=YAZI, selectbackground=VURGU, relief="flat",
                                font=("Segoe UI", 10), highlightthickness=0, activestyle="none")
        self.liste.pack(fill="both", expand=True, padx=18, pady=(4, 18))
        self.liste.bind("<Double-Button-1>", self.klasor_ac)
        self.klasorler = []

        threading.Thread(target=self.isci, daemon=True).start()
        kok.after(150, self.olay_dongusu)
        for a in sys.argv[1:]:  # exe simgesinin üstüne bırakılan dosyalar
            self.ekle(a)

    # ---------------------------------------------------------- kayıt yeri
    def yer_goster(self):
        if self.ayar.get("yer") == "klasor" and self.ayar.get("klasor"):
            self.yer_yazi.config(text=self.ayar["klasor"])
        else:
            self.yer_yazi.config(text="Videonun yanına (video adıyla klasör)")

    def yer_degistir(self):
        pencere = tk.Toplevel(self.kok, bg=ARKA)
        pencere.title("Kayıt yeri")
        pencere.transient(self.kok)
        pencere.resizable(False, False)
        self.kok.update_idletasks()
        pencere.geometry(f"+{self.kok.winfo_rootx() + 120}+{self.kok.winfo_rooty() + 120}")
        pencere.grab_set()
        tk.Label(pencere, text="Klipler nereye kaydedilsin?", bg=ARKA, fg=YAZI,
                 font=("Segoe UI", 11)).pack(padx=20, pady=(16, 10))

        def yanina():
            self.ayar["yer"] = "yanina"; ayar_yaz(self.ayar); self.yer_goster(); pencere.destroy()

        def klasore():
            k = filedialog.askdirectory(parent=pencere, title="Kliplerin kaydedileceği klasör")
            if k:
                self.ayar.update(yer="klasor", klasor=k); ayar_yaz(self.ayar); self.yer_goster()
                pencere.destroy()

        for metin, fn in (("Videonun yanına", yanina), ("Bir klasör seç…", klasore)):
            tk.Button(pencere, text=metin, command=fn, bg=KART, fg=YAZI, relief="flat", width=24,
                      activebackground=VURGU, activeforeground=YAZI, font=("Segoe UI", 10)).pack(padx=20, pady=4)
        tk.Label(pencere, text="Her video için kendi adıyla bir klasör açılır.", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9)).pack(padx=20, pady=(8, 16))

    def hedef_kok(self, video):
        if self.ayar.get("yer") == "klasor" and self.ayar.get("klasor"):
            return Path(self.ayar["klasor"])
        return Path(video).parent

    # ---------------------------------------------------------- dosya alma
    def dosya_sec(self):
        for d in filedialog.askopenfilenames(title="Video seç",
                                             filetypes=[("Video", " ".join("*" + u for u in VIDEO_UZANTI)),
                                                        ("Hepsi", "*.*")]):
            self.ekle(d)

    def birakildi(self, olay):
        self.alan.config(highlightbackground="#3a3d46")
        for d in self.kok.tk.splitlist(olay.data):
            self.ekle(d)
        return olay.action

    def ekle(self, yol):
        p = Path(yol)
        if p.is_dir():
            for alt in sorted(p.iterdir()):
                if alt.suffix.lower() in VIDEO_UZANTI:
                    self.ekle(alt)
            return
        if p.suffix.lower() not in VIDEO_UZANTI or not p.exists():
            self.durum.config(text=f"Video değil, atlandı: {p.name}")
            return
        self.bekleyen += 1
        self.is_kuyrugu.put(p)
        self.durum_bekleyen()

    def durum_bekleyen(self):
        if self.bekleyen > 1:
            self.alan.config(text=f"Videoyu buraya sürükle\n\nsırada {self.bekleyen} video")
        else:
            self.alan.config(text="Videoyu buraya sürükle\n\nya da tıklayıp seç")

    # ---------------------------------------------------------- iş
    def iptal(self):
        self.iptal_istendi = True
        self.durum.config(text="Durduruluyor…")

    def isci(self):
        while True:
            video = self.is_kuyrugu.get()
            self.iptal_istendi = False
            self.olaylar.put(("basla", video.name))
            try:
                hedef = self.hedef_kok(video)
                hedef.mkdir(parents=True, exist_ok=True)
                gerekli = video.stat().st_size * 1.2 + 200e6
                if shutil.disk_usage(hedef).free < gerekli:
                    self.olaylar.put(("yer_sor",))
                    raise RuntimeError(
                        f"{hedef.drive or hedef} diskinde yer yok. \"Değiştir\" ile başka bir klasör seç.")
                klasor, sayi = kc.ayir(
                    video, hedef,
                    bildir=lambda y, t: self.olaylar.put(("ilerle", y, t)),
                    iptal=lambda: self.iptal_istendi)
                self.olaylar.put(("bitti", video.name, klasor, sayi))
            except kc.Iptal:
                self.olaylar.put(("hata", video.name, "Durduruldu"))
            except Exception as ex:
                kayit = UYGULAMA_KLASORU / "hata-kaydi.txt"
                try:
                    with open(kayit, "a", encoding="utf-8") as f:
                        f.write(f"\n--- {video}\n{traceback.format_exc()}")
                except Exception:
                    pass
                self.olaylar.put(("hata", video.name, str(ex)))

    def olay_dongusu(self):
        try:
            while True:
                o = self.olaylar.get_nowait()
                if o[0] == "basla":
                    self.iptal_dugme.config(state="normal")
                    self.cubuk["value"] = 0
                    self.durum.config(text=f"{o[1]}")
                elif o[0] == "ilerle":
                    self.cubuk["value"] = o[1]
                    self.durum.config(text=o[2])
                elif o[0] == "yer_sor":
                    self.yer_degistir()
                elif o[0] in ("bitti", "hata"):
                    self.bekleyen = max(0, self.bekleyen - 1)
                    self.durum_bekleyen()
                    if o[0] == "bitti":
                        _, ad, klasor, sayi = o
                        self.liste.insert(0, f"✔  {sayi} klip  ·  {ad}")
                        self.klasorler.insert(0, klasor)
                        self.durum.config(text=f"Bitti: {sayi} klip → {klasor}")
                        self.cubuk["value"] = 100
                    else:
                        _, ad, mesaj = o
                        self.liste.insert(0, f"✖  {ad}  ·  {mesaj[:120]}")
                        self.klasorler.insert(0, None)
                        self.durum.config(text=f"Olmadı: {mesaj[:150]}")
                        self.cubuk["value"] = 0
                    if self.bekleyen == 0:
                        self.iptal_dugme.config(state="disabled")
        except queue.Empty:
            pass
        self.kok.after(150, self.olay_dongusu)

    def klasor_ac(self, _e=None):
        sec = self.liste.curselection()
        if sec and self.klasorler[sec[0]]:
            os.startfile(self.klasorler[sec[0]])


def oz_deneme(video, hedef, sonuc):
    """CI icin: pencere acmadan ayir, sonucu dosyaya yaz."""
    try:
        klasor, sayi = kc.ayir(video, hedef)
        metin = f"OK {sayi} | {klasor}"
    except Exception:
        metin = "HATA " + traceback.format_exc()
    Path(sonuc).write_text(metin, encoding="utf-8")


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "--self-test":
        oz_deneme(*sys.argv[2:5])
        return
    kok = TkinterDnD.Tk()
    try:
        kok.iconbitmap(default=str(Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "simge.ico"))
    except Exception:
        pass
    Uygulama(kok)
    kok.mainloop()


if __name__ == "__main__":
    main()
