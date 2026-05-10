# Mythology Shorts — AI Video Pipeline

Automated pipeline for generating and publishing short-form mythological videos (YouTube Shorts / Instagram Reels). Given a story script, it produces a fully edited video with AI-generated voiceover, images, word-synced captions, and cinematic effects — then uploads it.

---

## Pipeline

```
1. Story Script    →  STORY text defined in each main script
2. Audio           →  Gemini TTS (gemini-2.5-flash-preview-tts) → .wav
3. Transcription   →  OpenAI Whisper → word-level timestamps
4. Images          →  Gemini image generation → per-sentence frames
5. Video           →  MoviePy + OpenCV → zoom/pan effects, text overlays, MP4
6. Post-process    →  Speed.py → speed adjustment + background music (FFmpeg)
7. Metadata        →  Gemini → title, description, hashtags
8. Upload          →  Final_Videos/Insta_upload.py (Instagram)
                       Final_Videos/YouTube_Upload.py (YouTube)
```

---

## Script Versions

| Script | Description |
|---|---|
| `main3.py` / `main3_1.py` | Basic audio + image + video generation |
| `main3_2.py` | + WebRTC VAD for speech detection |
| `main3_3.py` / `main3_4.py` | + Whisper word timestamps, enhanced effects |
| `main3.7.py` | Multi-episode batch runner, full zoom/pan, most complete |
| `main3.7 Anime.py` | Anime art style variant |
| `News.py` | News story variant with custom font overlay |
| `Speed.py` | Post-processing: speed, trim, music mix via FFmpeg |

---

## Setup

### 1. Clone & configure

```bash
git clone <repo-url>
cd Story
cp .env.example .env
# Fill in your GOOGLE_API_KEY (and Instagram/YouTube credentials if uploading)
```

### 2. Install dependencies

```bash
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
```

Whisper also requires `ffmpeg` installed on your system PATH.

### 3. Run

```bash
# Generate a single story video
python main3.7.py

# Post-process (add music, adjust speed)
python Speed.py

# Upload to Instagram
python Final_Videos/Insta_upload.py

# Upload to YouTube
python Final_Videos/YouTube_Upload.py
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Used by |
|---|---|---|
| `GOOGLE_API_KEY` | Yes | All generation scripts |
| `INSTAGRAM_USERNAME` | Upload only | `Insta_upload.py` |
| `INSTAGRAM_PASSWORD` | Upload only | `Insta_upload.py` (first login only) |
| `CLIENT_SECRETS_FILE` | Upload only | `YouTube_Upload.py` |
| `MUSIC_PATH` | Optional | `Speed.py` |
| `FONT_PATH` | Optional | `News.py` |
| `REELS_FOLDER_PATH` | Optional | `Insta_upload.py` |

---

## Output Structure

Each run creates an episode folder with:
```
Episode — <Story Name>/
├── Audio/          ← Gemini TTS .wav files
└── generated_images/  ← AI-generated frames
```

Final videos are saved to `Final_Videos/`.

---

## Stack

- **AI:** Google Gemini 2.5 Flash (TTS + image generation + metadata)
- **Transcription:** OpenAI Whisper (local, word-level timestamps)
- **Video:** MoviePy, OpenCV
- **Publishing:** instagrapi, YouTube Data API v3
- **Post-processing:** FFmpeg (via subprocess)
