"""Her kesim icin kesimden once/sonra karelerin benzerligini yazar (ayar icin)."""
import subprocess, sys
import numpy as np
from scenedetect import open_video, SceneManager
from scenedetect.detectors import AdaptiveDetector

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from klip_cekirdek import kucuk_kareler, benzerlik  # noqa

yol = sys.argv[1]
v = open_video(yol, backend="pyav")
sm = SceneManager(); sm.add_detector(AdaptiveDetector())
sm.detect_scenes(v)
kes = [a.get_seconds() for a, b in sm.get_scene_list()][1:]
kareler, fps = kucuk_kareler(yol)
for i, t in enumerate(kes, 2):
    print(f"parca {i:2d} basi {t:7.2f}  benzerlik {benzerlik(kareler, fps, t):.3f}")
