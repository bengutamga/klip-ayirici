"""Arayüz dili: Windows dili Türkçeyse Türkçe, değilse İngilizce.
Elle zorlamak için KLIP_DIL=tr ya da KLIP_DIL=en ortam değişkeni.
UI language: Turkish if Windows is set to Turkish, English otherwise (override: KLIP_DIL=tr|en)."""
import locale, os


def _sistem_dili():
    try:
        import ctypes
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "tr" if (lid & 0xFF) == 0x1F else "en"   # 0x1F = LANG_TURKISH
    except Exception:
        pass
    try:
        ad = (locale.getlocale()[0] or os.environ.get("LANG", "")).lower()
    except Exception:
        ad = ""
    return "tr" if ad.startswith("tr") else "en"


def dil_bul():
    z = os.environ.get("KLIP_DIL", "").strip().lower()
    return z if z in ("tr", "en") else _sistem_dili()


DIL = dil_bul()


def T(tr, en):
    """Türkçe ve İngilizce metinden aktif dile uygun olanı verir."""
    return tr if DIL == "tr" else en
