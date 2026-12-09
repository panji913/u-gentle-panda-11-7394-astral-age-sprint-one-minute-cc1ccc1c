# Astral Age — One Minute of Star Magic

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/panji913/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/panji913/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

Pilot serial fantasi 80s New Age space magic: satu video MP4 vertikal
(720×1280, 48 detik) untuk [Astral Age Sprint: One Minute of Star Magic](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) di make.fun.

## Cerita dalam 60 detik

Seorang hooded traveller berjubah ungu — mata emas, tongkat ber-orb cyan,
sigil kecil di dada — berdiri di punggung bukit di bawah langit nebula.
Ia menatap sigil raksasa di langit, melewati piramida chrome yang melayang,
membuka mandala, menyeberangi jembatan cahaya di antara torus chrome,
melangkah masuk ke pusaran portal, dan akhirnya berdiri di bawah bulan
sabit chrome dengan judul serialnya: **ASTRAL AGE — Episode I: The Hooded
Traveller**. Traveller yang sama, dengan desain yang sama, muncul di shot
pertama dan kembali di shot terakhir.

## Semua dibuat sendiri oleh program

- **Visual**: setiap frame digambar prosedural dengan PIL/numpy — nebula,
  bintang berkelip, geometri chrome (piramida, kubus, torus, bulan sabit),
  sigil mandala berputar, dan traveller. Tanpa foto, klip, atau artwork
  pinjaman; tanpa orang sungguhan; tanpa karakter/logo dari properti lain.
- **Audio**: synth pad orisinal (progresi Am9–Fmaj7–Cmaj7–Em7, drone A1,
  arpeggio pentatonik) yang disintesis dengan numpy.
- **8 shot × 6 detik**, crossfade 0,5 detik antar shot, 10 fps.

## Cara menjalankan

```bash
pip install pillow numpy   # dependensi umum standar
python3 generate.py        # menulis video.mp4 + audio.wav, mencetak path video
```

Lalu sheet penilai dibuat dari `video.mp4` dengan perintah persis dari
brief kompetisi (lihat `keyframes.jpg` yang sudah disertakan):

```bash
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 \
    -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

## Isi repo

| File | Keterangan |
| --- | --- |
| `main.ts` | Entrypoint make.fun (Node 22, stdlib only): menyalin `keyframes.jpg` ke `/output/entry.png` dan mencetak path-nya. |
| `generate.py` | Program pembuat video: gambar prosedural + synth audio + mux ffmpeg. |
| `video.mp4` | Video hasil (H.264 + AAC, vertikal, 48 detik). |
| `keyframes.jpg` | Sheet 8 stills (1004×886) — yang dilihat juri. |
| `audio.wav` | Perantara audio hasil sintesis (boleh dibuat ulang). |

Lisensi: MIT.
