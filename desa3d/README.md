# Template Stok 3D Desa (25 Des 2026)

Satu adegan three.js (desa low-poly: gunung, kandang atap jerami, jalan tanah,
2 chibi, label kayu, subtitle kata-per-kata, pil dalil) dipakai ulang per episode.
Episode baru = folder baru, TANPA menulis ulang kode adegan.

## Struktur episode
```
episodes/<nama>/
  lines.txt      satu baris layar per baris (baris 1 = hook pertanyaan)
  episode.json   parameter visual (lihat bawah)
  vo/vo0.wav..   VO per baris (Supertonic F5 Indonesia / M2 Arab, speed 1.05)
```

## episode.json
- `judul`, `caption` (pendek, <=150 karakter)
- `skyTop`, `skyBottom`, `fog`, `sun`, `sunIntensity` — warna langit/cahaya
- `labels` — maks 3 label papan kayu
- `bees` — jumlah lebah (0 untuk sirah)
- `props` — `"kurban"` menambah altar api + gagak terbang; kosongkan untuk desa biasa
- `characters` — 2 tokoh: `robe`, `cap`, `x`, `z`, `ry` (chibi generik; wajah nabi tidak ditampilkan)
- `dalil` — pil dalil per baris, sejajar lines.txt

Contoh siap: `episodes/lebah` (Ayat Menjawab QS An-Nahl 69),
`episodes/sirah-ep7` (dua putra Adam QS Al-Ma'idah 27-32).

## Render lokal / Colab
```
npm install puppeteer-core three
npx @puppeteer/browsers install chrome-headless-shell@stable --path .browsers
CHROME_PATH=$(find .browsers -name chrome-headless-shell -type f | head -1) \
  node render.mjs episodes/sirah-ep7 hasil/sirah-ep7.mp4 ../assets/musik-night-reflection.mp3
```
Keluaran 1080x1920, 24 fps, AAC 48 kHz stereo, musik nasyid sendiri volume 0.12.

## Render GitHub Actions (stok batch)
Repo seribukata/ruang-kata-render, folder `desa3d/` (salinan template ini).
Tulis nama episode (satu per baris) ke `antrean-desa3d.txt`, push — workflow
`render-desa3d.yml` merender tiap episode sebagai job paralel, hasil artifact +
aset Release `hasil-desa3d-<run>-<episode>`. Unduh, verifikasi ffprobe/frame,
lalu hapus release+artifact (hapus-release.txt). Video hasil TIDAK di-commit.
Hanya skrip/bahan non-rahasia di repo publik; tidak ada token/kata sandi/data pribadi.

## Biaya render terukur
- Lokal (CPU terbatas, tanpa GPU): +-1,6 dtk/frame; episode 45 dtk = +-28 menit.
- Colab: frame three.js tetap CPU SwiftShader (Chrome tak dapat GPU WebGL),
  encode NVENC cepat; total mirip lokal.
- GitHub runner: lihat catatan uji di CAPTION-DAN-QC.md folder contoh.
