"""Build normalized 15-second WAV listening clips and an offline interactive
HTML 'Ocean Soundboard' for the Dec 18 poster session booth.

Run: python -m scripts.build_poster_audio_demo
Outputs:
  - reports/poster_soundboard/clips/*.wav
  - reports/poster_soundboard/index.html
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
AUDIO_DEPS = ROOT / 'results' / 'october_investigation' / 'audio_deps'
if AUDIO_DEPS.exists() and str(AUDIO_DEPS) not in sys.path:
    sys.path.insert(0, str(AUDIO_DEPS))
import soundfile as sf  # noqa: E402

OCT_CLIPS = ROOT / 'results' / 'october_investigation' / 'source' / 'data' / 'audio_samples' / 'clips'
EXT_DIR = ROOT / 'results' / 'wow_discoveries' / 'external_proof'
OUT_DIR = ROOT / 'reports' / 'poster_soundboard'
CLIP_DIR = OUT_DIR / 'clips'


def write_wav_pcm16(path: Path, samples: np.ndarray, sr: int, peak_target: float = 0.80) -> None:
    x = samples.astype(np.float64)
    x = x - np.mean(x)
    # Apply gentle 50 ms fade-in/out to avoid click
    fade = min(len(x) // 10, int(0.05 * sr))
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade)
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
    max_abs = np.max(np.abs(x))
    if max_abs > 0:
        x = (x / max_abs) * peak_target
    pcm = np.clip(x * 32767.0, -32767.0, 32767.0).astype('<i2')
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def extract_segment(path: Path, offset_sec: float, duration_sec: float) -> tuple[np.ndarray, int]:
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        start = int(max(0, min(len(f) - int(duration_sec * sr), offset_sec * sr)))
        f.seek(start)
        x = f.read(int(duration_sec * sr), dtype='float64')
    if x.ndim > 1:
        x = x[:, 0]
    return x, sr


def main() -> None:
    CLIP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verified Good 2019-02-04 22UTC steady 1,678 Hz harmonic roar (15s at peak minute)
    f02 = EXT_DIR / 'SanctSound_SB01_02_671404073_20190204T172931Z.flac'
    if f02.exists():
        x02, sr02 = extract_segment(f02, 17309.0, 15.0)
        write_wav_pcm16(CLIP_DIR / '01_verified_2019_02_04_1678hz_roar.wav', x02, sr02)

    # 2. Verified Good 2021-03-10 09UTC multi-site 402 Hz tone (15s at peak minute)
    f14 = EXT_DIR / 'SanctSound_SB01_14_67678214_210310064202.flac'
    if f14.exists():
        x14, sr14 = extract_segment(f14, 9478.0, 15.0)
        write_wav_pcm16(CLIP_DIR / '02_verified_2021_03_10_402hz_multisite.wav', x14, sr14)

    # 3. Oct 2 08:09Z last 15s (contains the sharp 3.85s 387 Hz burst near end!)
    f_late = OCT_CLIPS / 'U1-late_SB01_12_20201002T080915Z_60s.flac'
    if f_late.exists():
        x_l, sr_l = extract_segment(f_late, 45.0, 15.0)
        write_wav_pcm16(CLIP_DIR / '03_unverified_oct02_0809z_387hz_burst.wav', x_l, sr_l)

    # 4. Oct 2 01:31Z full 60s sped up 8x (6 Hz strum -> ~48 Hz audible rumble in 7.5s!)
    f_early = OCT_CLIPS / 'U1-early_SB01_12_20201002T013115Z_60s.flac'
    if f_early.exists():
        x_e, sr_e = extract_segment(f_early, 0.0, 60.0)
        # Play 8x faster by declaring playback rate = 48000 (skip every 8th sample -> 7.5s at 48 kHz)
        x_e_8x = x_e[::8]
        write_wav_pcm16(CLIP_DIR / '04_unverified_oct02_0131z_6hz_strum_8x_speed.wav', x_e_8x, sr_e)

    # 5. Oct 2 04:07Z quiet baseline (15s)
    f_q = OCT_CLIPS / 'U1-early_SB01_12_20201002T040715Z_60s.flac'
    if f_q.exists():
        x_q, sr_q = extract_segment(f_q, 0.0, 15.0)
        write_wav_pcm16(CLIP_DIR / '05_quiet_baseline_oct02_0407z.wav', x_q, sr_q)

    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Secret Rhythm of the Ocean — Interactive Audio Booth</title>
<style>
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: #071426; color: #f1f5f9; padding: 28px; }
  .wrap { max-width: 1080px; margin: 0 auto; }
  h1 { margin: 0 0 6px 0; font-size: 28px; color: #ffffff; }
  .sub { color: #93c5fd; margin-bottom: 22px; font-size: 15px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 18px; }
  .card { background: #0f233f; border: 1.5px solid #1e3a5f; border-radius: 14px; padding: 18px; }
  .tag { display: inline-block; font-size: 11px; font-weight: 700; padding: 3px 9px;
         border-radius: 99px; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.4px; }
  .good { background: #064e3b; color: #6ee7b7; border: 1px solid #10b981; }
  .unv  { background: #7f1d1d; color: #fca5a5; border: 1px solid #ef4444; }
  .base { background: #1e293b; color: #cbd5e1; border: 1px solid #64748b; }
  h2 { margin: 4px 0 8px 0; font-size: 18px; color: #fbbf24; }
  p { margin: 0 0 12px 0; font-size: 14px; line-height: 1.45; color: #cbd5e1; }
  audio { width: 100%; margin-top: 6px; }
  .fig { margin-top: 26px; background: #0f233f; border: 1.5px solid #1e3a5f; border-radius: 14px; padding: 18px; }
  .fig img { width: 100%; border-radius: 8px; }
</style>
</head>
<body>
<div class="wrap">
  <h1>The Secret Rhythm of the Ocean — Listen to Our Top Anomalies</h1>
  <div class="sub">Real NOAA SanctSound hydrophone audio from Stellwagen Bank (SB01) • Pair with headphones at our poster booth</div>
  <div class="grid">
    <div class="card">
      <span class="tag good">Verified Good • SB01_14</span>
      <h2>1. 2021-03-10 09:00 UTC — 402 Hz Multi-Site Tone</h2>
      <p><strong>What you hear:</strong> Clear, steady ~402 Hz low-mid tone (+19.0 dB above neighbors) during 60 min/hr of ship traffic. Hit both SB01 and nearby SB02 simultaneously.</p>
      <audio controls src="clips/02_verified_2021_03_10_402hz_multisite.wav"></audio>
    </div>
    <div class="card">
      <span class="tag good">Verified Good • SB01_02</span>
      <h2>2. 2019-02-04 22:00 UTC — 1,678 Hz Steady Harmonic Roar</h2>
      <p><strong>What you hear:</strong> Continuous machinery/vessel-like harmonic comb peaking at 1,678 Hz in calm wind (4.8 m/s), zero DC offset, and quiet sub-10 Hz bass.</p>
      <audio controls src="clips/01_verified_2019_02_04_1678hz_roar.wav"></audio>
    </div>
    <div class="card">
      <span class="tag unv">Unverified • SB01_12</span>
      <h2>3. Oct 2, 2020 08:09 UTC — Sudden 387 Hz Burst (558×)</h2>
      <p><strong>What you hear:</strong> Quiet ambient ocean for the first ~10 seconds, followed by a sudden 3.85-second narrowband 387 Hz burst near the end of the clip.</p>
      <audio controls src="clips/03_unverified_oct02_0809z_387hz_burst.wav"></audio>
    </div>
    <div class="card">
      <span class="tag unv">Unverified • SB01_12 (8× Sped Up)</span>
      <h2>4. Oct 2, 2020 01:31 UTC — 6 Hz Mooring / Flow Surge</h2>
      <p><strong>What you hear:</strong> Real 6 Hz energy is sub-audible to human ears, so this 60s clip is played <strong>8× faster</strong> (~48 Hz rumble) so you can hear the irregular mooring/flow surges.</p>
      <audio controls src="clips/04_unverified_oct02_0131z_6hz_strum_8x_speed.wav"></audio>
    </div>
    <div class="card">
      <span class="tag base">Control • Oct 2 04:07 UTC</span>
      <h2>5. Calm Ocean Baseline Control (No Burst)</h2>
      <p><strong>What you hear:</strong> Just 2.5 hours after the 01:31 AM surge on the very same calm night, the ocean settles to a gentle 60 Hz hum baseline.</p>
      <audio controls src="clips/05_quiet_baseline_oct02_0407z.wav"></audio>
    </div>
  </div>
  <div class="fig">
    <h2 style="margin-top:0;">Acoustic Spectra Behind What You Are Hearing</h2>
    <img src="../final_figures/cross_site_and_verified_flac.png" alt="Cross-site and raw FLAC Welch PSD verification">
  </div>
</div>
</body>
</html>
"""
    (OUT_DIR / 'index.html').write_text(html, encoding='utf-8')
    print('Created offline booth soundboard:', OUT_DIR / 'index.html')
    print('Clips:', [p.name for p in sorted(CLIP_DIR.glob('*.wav'))])


if __name__ == '__main__':
    main()
