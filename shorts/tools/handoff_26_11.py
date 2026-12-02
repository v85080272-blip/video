"""Restore narration with ElevenLabs alignments, or render using recovered audio."""
import argparse
import ast
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request
import wave

SHORTS = Path(__file__).resolve().parents[1]
OUTPUTS = {
    "ziganshin-barge": "49-dnei-v-okeane",
    "chelyuskin-ice": "chelyuskin-104-na-ldine",
    "karina-taiga": "karina-12-dnei-v-taige",
    "maresyev-forest": "18-dnei-po-lesu",
    "voskhod-taiga": "iz-kosmosa-v-taigu",
}
RATE = 48000
SPEED = 1.12


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def run(directory, *args, **kwargs):
    return subprocess.run(args, cwd=directory, check=True, **kwargs)


def narrate(directory, script):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise ValueError("Set ELEVENLABS_API_KEY using the environment's secret settings")
    script_path = directory / "tools" / "el_takes.py"
    config = {
        node.targets[0].id: ast.literal_eval(node.value)
        for node in ast.parse(script_path.read_text(encoding="utf-8")).body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id in {"VOICE", "MODEL", "SETTINGS"}
    }
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{config['VOICE']}/with-timestamps"
    opener = urllib.request.build_opener(NoRedirect())
    cache = directory / "build" / "elevenlabs"
    cache.mkdir(exist_ok=True)
    spoken = [line.get("tts", line["text"]) for line in script["lines"]]
    audio = bytearray()
    placed = []
    previous_end = 0.0
    for i, line in enumerate(script["lines"]):
        text = spoken[i]
        body = {
            "text": text,
            "model_id": config["MODEL"],
            "voice_settings": config["SETTINGS"],
            "seed": 17,
        }
        if i:
            body["previous_text"] = spoken[i - 1]
        if i + 1 < len(spoken):
            body["next_text"] = spoken[i + 1]
        response_file = cache / f"{line['id']}.json"
        saved = json.loads(response_file.read_text(encoding="utf-8")) if response_file.exists() else {}
        if saved.get("request") != body or saved.get("voice") != config["VOICE"]:
            request = urllib.request.Request(url, json.dumps(body).encode(), {
                "xi-api-key": key, "Content-Type": "application/json",
            })
            try:
                with opener.open(request, timeout=90) as reply:
                    result = json.load(reply)
            except urllib.error.HTTPError as exc:
                from urllib.parse import urlsplit
                redirect = urlsplit(exc.headers.get("Location", "")).hostname
                detail = f", redirect to {redirect}" if redirect else ""
                raise ValueError(f"ElevenLabs {line['id']}: HTTP {exc.code}{detail}") from None
            saved = {"voice": config["VOICE"], "request": body, "result": result}
        result = saved["result"]
        alignment = result["alignment"]
        aligned_text = "".join(alignment["characters"])
        spans = list(re.finditer(r"\S+", aligned_text))
        words = line["text"].split()
        if len(spans) != len(words):
            raise ValueError(f"{line['id']}: display words and ElevenLabs alignment have different lengths")
        starts = alignment["character_start_times_seconds"]
        ends = alignment["character_end_times_seconds"]
        mp3 = base64.b64decode(result["audio_base64"], validate=True)
        (cache / f"{line['id']}.mp3").write_bytes(mp3)
        response_file.write_text(json.dumps(saved, ensure_ascii=False), encoding="utf-8")
        pcm = run(directory, "ffmpeg", "-v", "error", "-i", "pipe:0", "-af", f"atempo={SPEED}",
                  "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1",
                  input=mp3, stdout=subprocess.PIPE).stdout
        at = float(line["at"]) if "at" in line else previous_end + float(line["after"])
        if "anchor" in line:
            raise ValueError(f"{line['id']}: anchored speech must use the original voice.py workflow")
        offset = round(at * RATE) * 2
        if offset < len(audio):
            raise ValueError(f"{line['id']}: narration overlaps the previous line")
        audio.extend(bytes(offset - len(audio)))
        audio.extend(pcm)
        previous_end = len(audio) / (2 * RATE)
        placed.append({
            "id": line["id"], "text": line["text"], "at": at, "end": previous_end,
            "sub": line.get("sub", False),
            "words": [
                {"w": word, "s": round(at + starts[span.start()] / SPEED, 3),
                 "e": round(at + ends[span.end() - 1] / SPEED, 3)}
                for word, span in zip(words, spans)
            ],
        })
    audio.extend(bytes(round(float(script.get("tail", 0.35)) * RATE) * 2))
    with wave.open(str(directory / "build" / "voice.wav"), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        output.writeframes(audio)
    timing = {"dur": len(audio) / (2 * RATE), "lines": placed}
    (directory / "build" / "words.json").write_text(
        json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def render(directory, slug, script, effects, workers):
    build = directory / "build"
    voice = build / "voice.wav"
    timings = json.loads((build / "words.json").read_text(encoding="utf-8"))
    if timings.get("estimate") or [x["id"] for x in timings["lines"]] != [x["id"] for x in script["lines"]]:
        raise ValueError("Use actual word timings for the current voice/script.json")
    if not voice.is_file() or any(not line["words"] for line in timings["lines"]):
        raise ValueError("Missing voice.wav or word timings")
    if any(not (directory / "img" / f"{i:02d}.jpg").is_file() for i in range(1, 9)):
        raise ValueError("Missing a frame in img/01.jpg through img/08.jpg")
    run(directory, "node", "render.mjs", "cues", "build/cues.json")
    soundtrack = "build/voice.wav"
    if effects:
        cues = json.loads((build / "cues.json").read_text(encoding="utf-8"))["cues"]
        expected = {cue["name"][4:] for cue in cues if cue["name"].startswith("rec:")}
        missing = sorted(name for name in expected if not (effects / f"{name}.mp3").is_file())
        if missing:
            raise ValueError(f"Missing recorded effects: {', '.join(missing)}")
        run(directory, sys.executable, "-X", "utf8", "tools/music.py", "build/cues.json", "build/music.wav")
        run(directory, sys.executable, "-X", "utf8", "tools/mix.py",
            "build/cues.json", "build/music.wav", "build/mix.wav", soundtrack,
            env={**os.environ, "SHORTS_SFX_DIR": str(effects)})
        soundtrack = "build/mix.wav"
    else:
        print("Rendering with narration only; recorded effects and score are omitted.", flush=True)
    run(directory, "node", "render.mjs", "video", "build/picture.mp4", str(workers))
    (directory / "out").mkdir(exist_ok=True)
    run(directory, "ffmpeg", "-v", "error", "-y", "-i", "build/picture.mp4", "-i", soundtrack,
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", f"out/{slug}.mp4")
    run(directory, "ffmpeg", "-v", "error", "-y", "-ss", "0.033", "-i", f"out/{slug}.mp4",
        "-frames:v", "1", "-q:v", "2", f"out/{slug}-cover.jpg")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("voice", "render"))
    parser.add_argument("story", choices=OUTPUTS)
    parser.add_argument("--sfx-dir", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    directory = SHORTS / args.story
    script = json.loads((directory / "voice" / "script.json").read_text(encoding="utf-8"))
    (directory / "build").mkdir(exist_ok=True)
    try:
        if args.action == "voice":
            narrate(directory, script)
        else:
            render(directory, OUTPUTS[args.story], script,
                   args.sfx_dir.resolve() if args.sfx_dir else None, args.workers)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
