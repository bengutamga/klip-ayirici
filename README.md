<p align="center"><b>English</b> · <a href="README.tr.md">Türkçe</a></p>

# Clip Splitter (Klip Ayırıcı)

> ⬇️ **Download:** [Windows (zip)](https://github.com/bengutamga/klip-ayirici/releases/latest/download/KlipAyirici-windows.zip)

A simple **Windows app** that automatically splits **compilation videos** (crash compilations, "best moments" videos and similar) into their individual clips.

<p align="center"><img src="docs/screenshot-en.png" alt="Clip Splitter window" width="420"></p>

Drop a video on the window. The app finds the scene changes, creates a folder named after the video and saves each clip as `klip-001.mp4`, `klip-002.mp4` and so on.

- **Drag and drop:** drop videos on the window or on the `KlipAyirici.exe` icon, or click the drop area to choose files. If you drop several videos or a whole folder, they are processed one after another.
- **No quality loss:** when a cut falls on a keyframe, the clip is copied as it is, without re-encoding. The few clips that do not line up with a keyframe are re-encoded at high quality (H.264, CRF 20).
- **False cuts are filtered out:** quick changes such as a windshield wiper, a headlight flash or a flicker do not split a clip. If the scene looks the same before and after a cut, the pieces are merged back together.
- **Intro and outro logos are dropped:** pieces shorter than 3 seconds at the start and at the end are not saved. A short piece in the middle is not thrown away; it is added to the previous clip.
- **Where clips are saved:** next to the video, or in a folder you choose (the app remembers it). If the disk is full, the app tells you and asks for a new location.
- Works with Chinese and other special characters in file names. A 5-minute compilation is split in about 20-40 seconds.
- The interface is in English, or in Turkish if Windows is set to Turkish.

## Install

1. Download `KlipAyirici-windows.zip` from the [Releases](../../releases) page.
2. Extract the zip to a folder and open `KlipAyirici.exe`. No installation is needed.
3. The first time, Windows may say **"Windows protected your PC"**. Click **More info → Run anyway**. This happens because the app is not code-signed.

You can also right-click `KlipAyirici.exe`, choose **Send to → Desktop (create shortcut)** and drop videos on that shortcut.

## FAQ

**Where do my clips go?**
Into a new folder named after the video, next to the video by default. Click **Change** to pick another location.

**Does it change or delete my original video?**
No. The original is only read, never modified.

**A clip was cut in the wrong place, or two clips stayed joined. Why?**
Detection is automatic, so a few mistakes are possible, mostly with very fast edits or fades. Please open an [issue](../../issues) and, if you can, tell me roughly where it went wrong.

**Why does the app need ffmpeg?**
It is included in the zip (the `ffmpeg/` folder). You do not need to install anything.

**Can I change the language?**
The app follows the Windows display language: Turkish if it is Turkish, English otherwise.

## How it works

1. [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) `AdaptiveDetector` finds the scene changes.
2. For every change, small frames from 0.4-1.2 seconds before and after it are compared. If the layout and colors are very similar (≥ 0.68), the cut is treated as false and dropped.
3. The remaining cuts are snapped to keyframes and saved with ffmpeg.

To run from source: `pip install -r requirements.txt`, then `python klip_ayirici.py` (ffmpeg must be on your PATH or in an `ffmpeg/` folder). Tests: `python tests/test_cekirdek.py` and `python tests/test_dil.py`.

## License

MIT. The `ffmpeg/` folder inside the zip contains a [BtbN FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds) build (GPL); its source code is at [ffmpeg.org](https://ffmpeg.org/download.html).
