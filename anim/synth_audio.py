import os, sys, math, wave
import numpy as np

SR = 48000
DUR = 6.0
N = int(SR * DUR)

def write_stereo_wav(path, left, right):
    left = np.clip(left, -0.98, 0.98)
    right = np.clip(right, -0.98, 0.98)
    inter = np.empty((len(left) * 2,), dtype=np.int16)
    inter[0::2] = (left * 32767.0).astype(np.int16)
    inter[1::2] = (right * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(inter.tobytes())

def smooth_env(t, t0, t1, attack=0.05, release=0.3):
    e = np.zeros_like(t)
    m1 = (t >= t0) & (t < t0 + attack)
    m2 = (t >= t0 + attack) & (t <= t1)
    m3 = (t > t1) & (t <= t1 + release)
    e[m1] = (t[m1] - t0) / max(attack, 1e-4)
    e[m2] = 1.0
    e[m3] = np.maximum(0.0, 1.0 - (t[m3] - t1) / max(release, 1e-4))
    return e

def make_track_a_audio(out_path):
    t = np.linspace(0.0, DUR, N, endpoint=False)
    rng = np.random.default_rng(101)

    # 1. Nocturnal bamboo forest wind bed (low-passed noise)
    noise = rng.normal(0, 1, N)
    wind = np.convolve(noise, np.ones(140) / 140.0, mode="same") * 0.22
    wind *= (0.65 + 0.35 * np.sin(2 * np.pi * 0.22 * t))

    # 2. Japanese Yo/In-sen pentatonic shakuhachi/koto drone (D3, A3, D4, Eb4, G4)
    drone = (
        0.10 * np.sin(2 * np.pi * 146.83 * t) +
        0.07 * np.sin(2 * np.pi * 220.00 * t + 0.4) +
        0.05 * np.sin(2 * np.pi * 293.66 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t))
    ) * smooth_env(t, 0.0, 5.4, attack=0.6, release=0.6)

    # 3. Katana metallic unsheathe/slash shimmer (t = 1.45s -> 3.1s)
    kat_env = smooth_env(t, 1.45, 2.95, attack=0.08, release=0.25)
    kat_freq = 2400.0 + 1800.0 * np.clip((t - 1.45) / 1.5, 0.0, 1.0)
    kat = (0.14 * np.sin(2 * np.pi * np.cumsum(kat_freq) / SR) +
           0.08 * np.sin(2 * np.pi * 5120.0 * t)) * kat_env

    # 4. Turbulent Hokusai Water Breathing wave roar (swells 1.8s -> 4.6s)
    water_noise = np.convolve(rng.normal(0, 1, N), np.ones(22) / 22.0, mode="same")
    water_env = smooth_env(t, 1.75, 4.4, attack=0.45, release=1.4)
    water = water_noise * water_env * 0.36

    # 5. Frame-72 (t = 3.00s) Sakuga Impact Sub-Bass Taiko Slam + High Crystal Burst!
    imp_t = np.maximum(0.0, t - 3.00)
    imp_mask = (t >= 3.00).astype(np.float32)
    taiko = imp_mask * 0.58 * np.sin(2 * np.pi * (95.0 * np.exp(-imp_t * 6.5) + 38.0) * imp_t) * np.exp(-imp_t * 3.8)
    splash = imp_mask * 0.25 * water_noise * np.exp(-imp_t * 2.4)

    # Stereo spread
    left = wind * 0.9 + drone + kat * 0.75 + water * 1.05 + taiko + splash * 1.1
    right = wind * 1.1 + drone + kat * 1.25 + water * 0.95 + taiko + splash * 0.9
    # Fade in/out
    fade = np.minimum(1.0, t / 0.15) * np.minimum(1.0, (DUR - t) / 0.35)
    write_stereo_wav(out_path, left * fade, right * fade)
    print("WROTE_AUDIO_A", out_path)

def make_track_b_audio(out_path):
    t = np.linspace(0.0, DUR, N, endpoint=False)
    rng = np.random.default_rng(202)

    # 1. Soft twilight valley breeze
    breeze = np.convolve(rng.normal(0, 1, N), np.ones(220) / 220.0, mode="same") * 0.12

    # 2. Warm Disney Renaissance D-major-9 orchestral string pad (D3, A3, F#4, E5, A4)
    chord_freqs = [146.83, 220.00, 293.66, 369.99, 440.00, 659.25]
    pad_l = np.zeros(N)
    pad_r = np.zeros(N)
    for idx, f in enumerate(chord_freqs):
        vib = 1.0 + 0.003 * np.sin(2 * np.pi * (4.2 + idx * 0.3) * t)
        sig = np.sin(2 * np.pi * f * vib * t) + 0.28 * np.sin(4 * np.pi * f * t)
        amp = 0.085 / (1.0 + 0.15 * idx)
        pan = 0.35 + 0.3 * (idx % 2)
        pad_l += sig * amp * pan
        pad_r += sig * amp * (1.0 - pan)
    pad_env = smooth_env(t, 0.0, 5.2, attack=0.9, release=0.8) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t))

    # 3. Delicate twinkling celesta / harp lantern arpeggio
    chime_l = np.zeros(N)
    chime_r = np.zeros(N)
    notes = [
        (0.45, 587.33, 0.3), (1.05, 739.99, 0.7), (1.65, 880.00, 0.4),
        (2.25, 1174.66, 0.65), (2.95, 1318.51, 0.35), (3.55, 1174.66, 0.72),
        (4.15, 880.00, 0.45), (4.75, 1479.98, 0.55)
    ]
    for nt, nf, pan in notes:
        dt = np.maximum(0.0, t - nt)
        m = (t >= nt).astype(np.float32)
        bell = m * 0.11 * (np.sin(2 * np.pi * nf * dt) + 0.35 * np.sin(2 * np.pi * nf * 2.0 * dt)) * np.exp(-dt * 2.8)
        chime_l += bell * (1.0 - pan)
        chime_r += bell * pan

    left = breeze + pad_l * pad_env + chime_l
    right = breeze + pad_r * pad_env + chime_r
    fade = np.minimum(1.0, t / 0.2) * np.minimum(1.0, (DUR - t) / 0.45)
    write_stereo_wav(out_path, left * fade, right * fade)
    print("WROTE_AUDIO_B", out_path)

if __name__ == "__main__":
    os.makedirs("out_audio", exist_ok=True)
    make_track_a_audio("out_audio/track_a.wav")
    make_track_b_audio("out_audio/track_b.wav")
