# slide-video — bộ slide 06/11/2026 thành video có lời bình

Dựng lại 24 slide của [`slide/index.html`](../slide/index.html) bằng React + Remotion, mỗi slide một scene có
animation vào, cộng lời bình tiếng Việt sinh bằng [VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS).

- Composition `Report`: **1280×720** @ 30 fps, xuất `--scale=1.5` → **1920×1080**.
- Độ dài mỗi slide = độ dài audio + 0,55 s nghỉ (sàn 5,5 s) ⇒ tổng ~3:05.

## Cấu trúc

```
src/
  Root.tsx              đăng ký composition Report
  Deck.tsx              <Series> 24 slide + audio + progress bar; tính độ dài từ audio.json
  scenes/01..24-*.tsx   nội dung từng slide, bám thứ tự narration.json
  design/theme.ts       màu + font (Be Vietnam Pro qua @remotion/google-fonts)
  design/parts.tsx      Slide (rail/foot), Reveal, Tbl, Big, Card…
  data/narration.json   nguồn duy nhất: lời bình + sec + dòng nguồn ở foot
  data/audio.json       độ dài audio thật (do scripts/tts.py sinh)
scripts/tts.py          sinh public/audio/NN.wav rồi ghi lại audio.json
```

## Lệnh

```bash
npm run dev                                   # Remotion Studio
npx remotion still Report out/f.png --frame=90
npx remotion render Report out/report-0611.mp4 --scale=1.5
```

Ba tệp xuất ra (`out/` bị gitignore): `report-0611.mp4` (H.264 + AAC-LC 192 kbps), `report-0611.webm`
(VP9 + Opus, dùng khi bản Chromium không có codec AAC nên chỉ nghe được tiếng ở WebM), và
`report-0611-audio.m4a` (chỉ track lời bình, để kiểm âm thanh tách khỏi hình).

## Sinh lại lời bình

`src/data/narration.json` là nguồn duy nhất — sửa lời ở đó rồi:

```bash
~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py          # chỉ sinh slide còn thiếu
~/coding/VieNeu-TTS/.venv/bin/python scripts/tts.py --force   # sinh lại tất cả
```

Script ghi `public/audio/NN.wav` (48 kHz mono, đã gitignore) và `src/data/audio.json`; `Deck.tsx` đọc file sau để
tính độ dài, nên **render lại là độ dài tự khớp lời**.

Cài VieNeu-TTS (một lần): `git clone https://github.com/pnnbao97/VieNeu-TTS.git ~/coding/VieNeu-TTS && cd
~/coding/VieNeu-TTS && uv sync --extra cuda`.
