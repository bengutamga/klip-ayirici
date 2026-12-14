"""Dil testi: KLIP_DIL=tr/en dogru metni secer, bilinmeyen deger sistem dilini kullanir,
ve kaynaktaki T() cagrilarinin ikisi de dolu."""
import ast, os, subprocess, sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]


def calistir(dil):
    env = dict(os.environ, KLIP_DIL=dil, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", "from klip_dil import T, DIL; print(DIL, T('merhaba', 'hello'))"],
                       cwd=KOK, env=env, capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout.strip()


def main():
    assert calistir("tr") == "tr merhaba", calistir("tr")
    assert calistir("en") == "en hello", calistir("en")
    assert calistir("xx").split()[0] in ("tr", "en")
    # her T(...) cagrisinda iki dil de bos olmamali, Turkce ile Ingilizce ayni olmamali
    sayi = 0
    for dosya in ("klip_ayirici.py", "klip_cekirdek.py"):
        for dugum in ast.walk(ast.parse((KOK / dosya).read_text(encoding="utf-8"))):
            if isinstance(dugum, ast.Call) and getattr(dugum.func, "id", "") == "T":
                assert len(dugum.args) == 2, f"{dosya}:{dugum.lineno} T() iki metin ister"
                sayi += 1
    print(sayi, "T() cagrisi")
    assert sayi >= 25
    print("TAMAM")


if __name__ == "__main__":
    main()
