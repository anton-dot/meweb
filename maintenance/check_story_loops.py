"""Measure music in every story, including drafts. Requires NumPy and FFmpeg."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import subprocess

import numpy as np

from check_story_translations import ROOT, read


def tracks():
    for group in read("module/stories.json")["cats"]:
        for card in group["activities"]:
            game = read(f"module/{card['rUrl']}.json")
            yield ROOT / game["apath"].lstrip("/")


def measure(pcm, rate):
    """Use decoded samples, excluding codec delay and padding."""
    if pcm.shape[1] != 2 or not len(pcm) or not np.isfinite(pcm).all():
        raise ValueError("expected finite, nonempty stereo samples")
    left, right = pcm.T
    l2 = np.mean(left * left, dtype=np.float64)
    r2 = np.mean(right * right, dtype=np.float64)
    if min(l2, r2) <= 0:
        raise ValueError("silent channel")
    correlation = np.mean(left * right, dtype=np.float64) / math.sqrt(l2 * r2)
    jump = float(np.max(abs(pcm[-1] - pcm[0])))
    # Count whole quiet 10 ms windows starting at each end independently.
    size = rate // 100
    count = len(pcm) // size
    if not count:
        raise ValueError("less than 10 ms of audio")

    def quiet(samples):
        blocks = samples[:count * size].reshape(count, -1)
        active = np.max(abs(blocks), axis=1) >= 10 ** (-48 / 20)
        if not active.any():
            raise ValueError("no signal above -48 dBFS")
        return int(np.argmax(active))

    return {
        "seconds": len(pcm) / rate,
        "balance_db": 10 * math.log10(l2 / r2),
        "correlation": float(correlation),
        "gap_seconds": (quiet(pcm) + quiet(pcm[::-1])) * size / rate,
        "jump_dbfs": 20 * math.log10(max(jump, 1e-10)),
    }


def inspect(path):
    args = ["ffprobe", "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=sample_rate,channels", "-of", "json", str(path)]
    streams = json.loads(subprocess.check_output(args))["streams"]
    if not streams or streams[0]["channels"] != 2:
        raise ValueError("expected a stereo stream")
    rate = int(streams[0]["sample_rate"])
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
        "-map", "0:a:0", "-f", "f32le", "-",
    ])
    return measure(np.frombuffer(raw, dtype="<f4").reshape(-1, 2), rate)


def check(path):
    try:
        values = inspect(path)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        return str(exc)
    issues = []
    if values["seconds"] < 90:
        issues.append("short")
    if abs(values["balance_db"]) > 3 or not 0 < values["correlation"] <= .985:
        issues.append("check stereo")
    if values["gap_seconds"] > .4 or values["jump_dbfs"] > -45:
        issues.append("listen to seam")
    if issues:
        return f"{', '.join(issues)} {values}"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", help="Optional paths relative to the repository")
    args = parser.parse_args()
    paths = [ROOT / p for p in args.files] or list(tracks())
    flagged = 0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for path, error in zip(paths, pool.map(check, paths)):
            if error:
                flagged += 1
                print(path, error)
    print(f"Checked {len(paths)} music files, {flagged} need review")
    return int(bool(flagged) or not paths)


if __name__ == "__main__":
    raise SystemExit(main())
