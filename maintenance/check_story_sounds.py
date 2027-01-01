"""Check story effects against dialogue timing, including drafts and old scenes."""
import argparse
from array import array
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import subprocess
import sys
import wave

from check_story_translations import ROOT, read


def routes():
    for group in read("module/stories.json")["cats"]:
        for card in group["activities"]:
            story = read(f"module/{card['rUrl']}.json")
            folder = story["dpath"]
            yield folder, [
                f"story/{folder}/dlg/{activity['rUrl']}.json"
                for chapter in story.get("storyChapters") or story["cats"]
                for activity in chapter["activities"] if activity["aType"] == "Dialog"
            ]


def decode(path):
    """Return interleaved signed PCM, omitting the encoder delay and padding."""
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1",
        "-i", str(path), "-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "wav", "-",
    ])
    with wave.open(BytesIO(raw), "rb") as stream:
        pcm = array("h", stream.readframes(stream.getnframes()))
        if sys.byteorder != "little":
            pcm.byteswap()
        return pcm, stream.getframerate(), stream.getnchannels()


def timing(pcm, rate, channels):
    """Measure both file duration and the last significant sample, in ms."""
    peak = max(max(pcm, default=0), -min(pcm, default=0))
    if peak < 100:
        raise ValueError("empty or silent effect")
    threshold = max(100, round(peak * .012))
    trailing = next(i for i, sample in enumerate(reversed(pcm)) if abs(sample) >= threshold)
    frames = len(pcm) // channels
    return frames * 1000 / rate, (frames - trailing // channels) * 1000 / rate


def measure(path):
    try:
        return timing(*decode(path))
    except (OSError, ValueError, EOFError, wave.Error, subprocess.CalledProcessError) as exc:
        return f"{path.relative_to(ROOT)} cannot decode ({exc})"


def cues(scene):
    """The player pauses for a line, but can speak a correct choice immediately."""
    for index, row in enumerate(scene["items"], 1):
        audio = row.get("story", {}).get("audio", {})
        if audio.get("effect"):
            yield index, "line", audio["effect"], audio.get("pauseMs", 0)
        for event in ("onHit", "onMiss", "onSuccess"):
            if audio.get(event):
                yield index, event, audio[event], None
        for choice in row.get("actions", []):
            file = choice.get("story", {}).get("audio", {}).get("effect")
            if file:
                # _answer waits a second after a mistake. A practice link skips that wait.
                wait = 0 if choice["isCorrect"] or row.get("meta") == "practiceMenu" else 1000
                yield index, "answer", file, wait


def check(jobs, margin):
    catalog = dict(routes())
    active = {path for paths in catalog.values() for path in paths}
    paths = set((ROOT / "story").glob("*/dlg/**/*.json")) | {ROOT / p for p in active}
    files = sorted((ROOT / "story").glob("*/audio/*.mp3"))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        times = dict(zip(files, pool.map(measure, files)))
    errors = [result for result in times.values() if isinstance(result, str)]
    counts = Counter()
    used, heard = set(), set()
    for path in sorted(paths):
        relative = path.relative_to(ROOT)
        current = relative.as_posix() in active
        folder = relative.parts[1]
        if not path.is_file():
            errors.append(f"{relative} missing scene")
            continue
        for index, kind, file, pause in cues(read(relative)):
            counts[current, kind] += 1
            if current:
                heard.add(folder)
            ref = (ROOT / file.lstrip("/") if file.startswith("/") else
                   ROOT / "story" / folder / "audio" / file)
            label = f"{relative} line {index} ({kind}, {file})"
            if ref not in times:
                errors.append(f"{label} missing effect")
                continue
            used.add(ref)
            if isinstance(times[ref], str) or pause is None:
                continue
            length, end = times[ref]
            if length > pause or end + margin > pause:
                errors.append(f"{label} {length:.1f} ms, last signal {end:.1f} ms, "
                              f"budget {pause} ms, requested margin {margin} ms")
    for current, group in [(True, "Catalog"), (False, "Other scenes")]:
        sub = {kind: count for (flag, kind), count in counts.items() if current == flag}
        print(group, sub)
    print(f"{len(heard)}/{len(catalog)} stories with effects, {len(active)} catalog scenes, "
          f"{len(files)} MP3 files, {len(errors)} errors")
    for folder in sorted(set(catalog) - heard):
        print("No effect on route", folder)
    for path in sorted(set(files) - used):
        print("Unreferenced", path.relative_to(ROOT))
    for error in errors:
        print(error)
    return int(bool(errors) or not active or not files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--margin-ms", type=int, default=80,
                        help="Desired time after the last audible sample (default 80)")
    args = parser.parse_args()
    if args.jobs < 1 or args.margin_ms < 0:
        parser.error("jobs must be positive and margin cannot be negative")
    raise SystemExit(check(args.jobs, args.margin_ms))
