#!/usr/bin/env python3
"""Final audio mix for the edit: the voice leads, sound effects sit well under it.

usage: python3 mix_audio.py <video_in.mp4> <video_out.mp4>

- voice: high-pass, presence lift, compression, normalized on its own
- each effect: peak-normalized to the same level, then weighted by its data-volume in index.html
- the effects bus is ducked (sidechain) by the voice, so an effect never covers a word
- final: loudness -14 LUFS for TikTok, true peak under -1 dB
"""
import json, re, subprocess, sys, tempfile, os

HERE = os.path.dirname(os.path.abspath(__file__))
FX_PEAK_DB = -7.0      # every effect's peak before weighting (voice peaks around -3 dB)
FX_BUS_GAIN_DB = 0.0   # extra trim of the whole effects bus

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, check=True)

def peak_db(path):
    out = run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"]).stderr
    return float(re.search(r"max_volume: ([-0-9.]+) dB", out).group(1))

def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout)

def loudnorm(src, dst, target, extra=""):
    j = run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"{extra}loudnorm=I={target}:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"]).stderr
    d = json.loads(j[j.rindex("{"):j.rindex("}") + 1])
    m = f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}"
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-af", f"{extra}loudnorm=I={target}:TP=-1.5:LRA=9:{m}:linear=true,aresample=48000", dst])

def main(vin, vout):
    total = duration(vin)
    html = open(f"{HERE}/index.html").read()
    tags = [dict(re.findall(r'([\w-]+)="([^"]*)"', t)) for t in re.findall(r"<audio ([^>]*)>", html)]
    voice = next(t for t in tags if t["id"] == "voice")
    fx = [t for t in tags if t["id"] != "voice"]
    tmp = tempfile.mkdtemp()

    # 1. voice alone
    v_raw = f"{tmp}/v_raw.wav"
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{HERE}/{voice['src']}", "-af",
         f"apad=whole_dur={total},atrim=0:{total},aformat=sample_rates=48000:channel_layouts=stereo,"
         "highpass=f=85,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=3,"
         "acompressor=threshold=-24dB:ratio=3.5:attack=6:release=140:makeup=6", v_raw])
    v = f"{tmp}/voice.wav"
    loudnorm(v_raw, v, -15)

    # 2. effects bus, each effect levelled to the same peak then weighted
    inputs, filt, labels = [], [], []
    vmax = max(float(t.get("data-volume", 1)) for t in fx)
    for k, t in enumerate(fx):
        path = f"{HERE}/{t['src']}"
        w = float(t.get("data-volume", 1)) / vmax          # 0..1 relative weight from the project
        gain = FX_PEAK_DB - peak_db(path) + 20 * __import__("math").log10(max(w, 0.05))
        st, d = float(t["data-start"]), float(t["data-duration"])
        fo = t.get("data-fade-out")
        f = f"[{k}:a]atrim=0:{d},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,volume={gain:.2f}dB"
        if fo:
            f += f",afade=t=out:st={d - float(fo):.2f}:d={fo}"
        ms = int(round(st * 1000))
        f += f",adelay={ms}|{ms}[f{k}]"
        inputs += ["-i", path]; filt.append(f); labels.append(f"[f{k}]")
    filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad=whole_dur={total},atrim=0:{total},volume={FX_BUS_GAIN_DB}dB[fx]")
    fxbus = f"{tmp}/fx.wav"
    run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[fx]", fxbus])

    # 3. duck the effects under the voice, sum, master
    mix = f"{tmp}/mix.wav"
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", fxbus, "-i", v, "-filter_complex",
         "[1:a]asplit=2[vk][vm];"
         "[0:a][vk]sidechaincompress=threshold=0.08:ratio=2.2:attack=15:release=180:makeup=1[fxd];"
         "[fxd]asplit=2[fxa][fxs];[vm][fxa]amix=inputs=2:normalize=0:duration=first[m]",
         "-map", "[m]", mix, "-map", "[fxs]", f"{tmp}/fxd.wav"])
    master = f"{tmp}/master.wav"
    loudnorm(mix, f"{tmp}/mix_n.wav", -14)
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{tmp}/mix_n.wav", "-af",
         "aresample=192000,alimiter=limit=0.82:attack=1:release=50:level=false,aresample=48000", master])
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", vin, "-i", master, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{total}", "-movflags", "+faststart", vout])
    # keep stems for checking
    for n in ("voice", "fx", "fxd", "mix"):
        os.replace(f"{tmp}/{n}.wav", f"/tmp/th/stem_{n}.wav")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
