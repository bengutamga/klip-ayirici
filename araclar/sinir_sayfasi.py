import sys, cv2, numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from klip_cekirdek import kucuk_kareler, benzerlik, calistir, arac
from scenedetect import open_video, SceneManager
from scenedetect.detectors import AdaptiveDetector
yol, out = sys.argv[1], sys.argv[2]
v = open_video(yol, backend="pyav"); sm = SceneManager(); sm.add_detector(AdaptiveDetector()); sm.detect_scenes(v)
kes = [a.get_seconds() for a, b in sm.get_scene_list()][1:]
r = calistir([arac("ffmpeg"), "-v", "error", "-i", yol, "-an", "-vf", "fps=10,scale=160:90", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], metin=False)
big = np.frombuffer(r.stdout, np.uint8); big = big[: big.size//(160*90*3)*160*90*3].reshape(-1, 90, 160, 3)
kk, fps = kucuk_kareler(yol)
rows = []
for n, t in enumerate(kes, 2):
    i, j = max(0, int((t-0.8)*10)), min(len(big)-1, int((t+0.8)*10))
    a, b = big[i].copy(), big[j].copy()
    cv2.putText(a, f"{n} {t:.1f}", (3, 15), 0, 0.45, (0,255,255), 1)
    cv2.putText(b, f"{benzerlik(kk, fps, t):.2f}", (3, 15), 0, 0.45, (0,255,255), 1)
    rows.append(np.hstack([a, b, np.full((90, 6, 3), 255, np.uint8)]))
while len(rows) % 4: rows.append(np.zeros_like(rows[0]))
grid = np.vstack([np.hstack(rows[k:k+4]) for k in range(0, len(rows), 4)])
cv2.imwrite(out, grid)
