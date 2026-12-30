# Horror Reel Generator

Hindi horror / story script se 9:16 vertical reel (MP4) banane ka
open-source tool — script ki har line ek scene, har scene par ek image
slow smooth zoom ke saath, voiceover aur burned-in captions ke saath.
YouTube Shorts, Instagram Reels aur TikTok ke liye.

> Ye project ek asal creator workflow se nikla hai: script likho,
> images banao, voice record karo, reel render karo, frame-check karo,
> phir post karo. Wahi steps, ek command me.

## Features

- **Script → scenes**: plain text file, har line = ek scene.
  `# title: ...` se title.
- **Voice-matched timing**: voiceover file do to subtitle timing uski
  asal duration ke hisaab se scale ho jati hai.
- **9:16 render**: 1080×1920, 30 FPS, slow smooth zoom (camera shake
  bilkul nahi), captions burned-in.
- **Audio safety**: 48 kHz stereo normalise + limiter ceiling
  (`alimiter=level=0`), taaki peaks 0 dB se upar na jayen.
- **Check command**: duration, size, resolution, measured max volume,
  aur start/middle/end frames frame-check ke liye.
- **Compress command**: upload ke liye target size (default 45 MB)
  tak bitrate-cap re-encode.
- **Pack command**: video type ke hisaab se title options + hashtags
  (horror / story / islamic / funny — galat type ke hashtags nahi).

## Requirements

- Python 3.10+
- FFmpeg (`ffmpeg` aur `ffprobe` PATH par)

Koi Python dependency nahi — sirf standard library + FFmpeg.

## Install

```bash
git clone https://github.com/<your-username>/horror-reel-generator.git
cd horror-reel-generator
pip install .
```

Bina install kiye bhi chalta hai:

```bash
PYTHONPATH=src python3 -m horror_reel --help
```

## Quick start

Pehle bina kisi asset ke demo reel banao:

```bash
horror-reel demo -o demo-reel.mp4
```

Apni reel:

```bash
# 1. script ke scenes aur timing dekho
horror-reel scenes examples/script-hindi.txt

# 2. reel banao (images folder + voiceover)
horror-reel build examples/script-hindi.txt \
  --images ./images --audio ./voice.mp3 -o reel.mp4

# 3. post karne se pehle check karo (frames bhi niklenge)
horror-reel check reel.mp4 --frames ./check-frames

# 4. bada file hai to upload size tak compress karo
horror-reel compress reel.mp4 -o reel-upload.mp4 --target-mb 45

# 5. title + hashtags pack
horror-reel pack "Teesri Dastak" --kind horror -o pack.md
```

## Script format

```text
# title: Teesri Dastak
Raat ke do baje darwaze par dastak hui.
Usne pucha, kaun hai? Koi jawab nahi aaya.
Teesri dastak par darwaza khud khul gaya.
```

Images folder ki images scene order me lagti hain (naam ke hisaab se
sorted); images scenes se kam hon to cycle ho jati hain. Voiceover
optional hai — bina voice ke timing line ki lambai se estimate hoti hai.

## Commands

| Command | Kaam |
|---|---|
| `scenes script.txt [--audio voice.mp3]` | Scenes + timing print |
| `srt script.txt -o out.srt [--audio ...]` | Subtitle file |
| `build script.txt --images DIR [--audio ...] -o reel.mp4` | Reel render |
| `check reel.mp4 [--frames DIR]` | Size/volume/frame check |
| `compress reel.mp4 -o out.mp4 [--target-mb 45]` | Upload size |
| `pack "Topic" --kind horror\|story\|islamic\|funny` | Title + hashtags |
| `demo -o demo-reel.mp4` | Sample reel, bina assets |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- [ ] Word-by-word caption highlighting
- [ ] Per-scene image mapping (`scene1.jpg`, `scene2.jpg`, ...)
- [ ] Background music mix with ducking
- [ ] Thumbnail frame picker

## License

MIT — dekho [LICENSE](LICENSE). Copyright (c) 2026 Mohammad Meraj.

## Contributing

Issues aur pull requests welcome hain. [CONTRIBUTING.md](CONTRIBUTING.md)
padho. Generated media (MP4/MP3) commit mat karo.
