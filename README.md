<p align="center">
  <img src="assets/screenshot.png" alt="Video Splitter GUI" width="680">
</p>

<h1 align="center">🎬 Video Splitter</h1>

<p align="center">
  <strong>Slice long videos into precise segments. Lightning-fast. Dead simple.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9+-blue.svg" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/ffmpeg-required-orange.svg" alt="FFmpeg Required">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Cross Platform">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
</p>

---

## ✨ Why Video Splitter?

Manually splitting videos sucks. You open a timeline editor, set in/out points, render, repeat. A 1-hour video takes forever.

**Video Splitter does it in under a second.** It uses FFmpeg's stream-copy mode — zero re-encoding, zero quality loss, pure bitstream surgery. A 10-minute 4K video? Split into 3-minute chunks before your coffee hits the desk.

## 🎯 Features

- ⚡ **Lightning Fast** — Stream copy mode. No re-encoding. A 1GB file splits in milliseconds.
- 🎨 **Clean GUI** — Point, click, done. Built with native tkinter. No Electron bloat, no browser tabs.
- 🌐 **Bilingual** — Toggle between English and Chinese with one button.
- 🎯 **Smart Segmenting** — Videos shorter than the segment duration are left untouched (renamed with `_01` suffix).
- 📂 **Batch-Ready** — Pick any input, any output folder. No project files, no configs.
- 🧩 **CLI + GUI** — Scriptable command-line for automation, polished GUI for daily use.
- 💯 **Zero Dependencies** — Just Python 3.9+ and FFmpeg. That's it.

## 🚀 Quick Start

### Prerequisites

- **Python 3.9+** — ships with tkinter out of the box
- **FFmpeg + FFprobe** — [Download here](https://ffmpeg.org/download.html)

```bash
# Verify your setup
python --version
ffmpeg -version
```

### GUI Mode

```bash
python scripts/split_video_gui.py
```

1. Click **Browse…** and pick your video
2. Set segment duration (default: 180s = 3 min)
3. Hit **Start Split**
4. Done — segments appear in the output directory

### CLI Mode

```bash
bash scripts/split_video.sh --input "my_video.mp4"

# Custom segment length (5 minutes)
bash scripts/split_video.sh --input "my_video.mp4" --segment 300

# Custom output directory
bash scripts/split_video.sh --input "my_video.mp4" --output-dir "./chunks/"
```

## 📝 Output Naming

Files are named predictably: `OriginalName_01.ext`, `OriginalName_02.ext`, …

| Original | Segments Produced |
|----------|-------------------|
| `lecture.mp4` (9:53) | `lecture_01.mp4` (3:00) · `lecture_02.mp4` (3:00) · `lecture_03.mp4` (3:00) · `lecture_04.mp4` (0:53) |
| `intro.mov` (1:20) | `intro_01.mov` (1:20) — untouched, no split |
| `demo.webm` (12:00) | `demo_01.webm` (3:00) · … · `demo_04.webm` (3:00) |

## ⚙️ How It Works

```
Input Video ──► ffprobe (get duration) ──► ffmpeg segment muxer ──► Chunks
                                          │
                                          └── duration ≤ segment? → pass-through
```

The segment muxer (`-f segment`) splits at keyframes while copying the bitstream. No pixel is re-encoded. The trade-off: segments may be off by a few seconds from the exact boundary — imperceptible in practice, and worth the 1000× speed gain.

## 🧰 Project Structure

```
video-splitter/
├── SKILL.md                          # Claude Code skill definition
├── README.md                         # You are here
├── scripts/
│   ├── split_video.sh                # CLI entry point (bash)
│   ├── split_video_gui.py            # GUI application (Python/tkinter)
│   └── capture_screenshot.py         # Dev helper — captures GUI screenshot
└── assets/
    └── screenshot.png                # GUI preview
```

## 🔧 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Engine** | FFmpeg `segment` muxer | Video splitting at keyframe boundaries |
| **Probe** | FFprobe | Duration detection |
| **GUI** | Python `tkinter` | Native cross-platform UI, zero extra deps |
| **CLI** | Bash | Lightweight scripting interface |
| **i18n** | Python dict | Inline bilingual strings (ZH ↔ EN) |

## 🤝 Contributing

Found a bug? Want a feature? PRs welcome.

```bash
git clone https://github.com/Dolphin2025127/video-splitter.git
cd video-splitter
```

Keep it simple. This project values minimalism — no frameworks, no build steps, no npm install.

## 📄 License

MIT — do whatever you want. Credit appreciated but not required.

---

<p align="center">
  <sub>Built with ❤️ and too much coffee. Powered by <a href="https://ffmpeg.org">FFmpeg</a>.</sub>
</p>
