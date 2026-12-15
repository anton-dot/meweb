"""Check all visible atlases and build or verify their offline content pack."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = set("ru-RU vi-VN zh-CN hi-IN th-TH tr-TR pt-BR de-DE id-ID fr-FR".split())
CATALOG = "module/atlas_module.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def check_labels(item):
    translations = item["translates"]
    tags = {t["lang"] for t in translations if t["name"].strip()}
    require(tags == LANGUAGES and len(translations) == len(tags),
            f"Missing or duplicate translations for {item['name']}")


def collect():
    catalog = load(CATALOG)
    files = {CATALOG}
    seen = set()
    panels = points = 0
    for cat in catalog["cats"]:
        check_labels(cat)
        require(cat["activities"], f"Empty section {cat['name']}")
        for activity in cat["activities"]:
            check_labels(activity)
            key = activity["rUrl"]
            require(key not in seen and activity["aType"] == "Explore", key)
            seen.add(key)
            path = f"explore/{key}.json"
            files.add(path)
            atlas = load(path)
            require(atlas["items"], path)
            images = {activity["img"]}
            count = 0
            for panel in atlas["items"]:
                panels += 1
                images.add(panel["image"])
                names = set()
                centers = []
                for p in panel["points"]:
                    check_labels(p)
                    name = p["name"].strip().casefold()
                    require(name and name not in names, f"{path} duplicate {name}")
                    names.add(name)
                    x = p["pointX"] + p["pointW"] / 2
                    y = p["pointY"] + p["pointH"] / 2
                    require(0 <= x < panel["imageW"] and 0 <= y < panel["imageH"],
                            f"{path} misplaced {name}")
                    centers.append((x, y))
                    if key not in ("houseExplore", "bodyExplore"):
                        ipa = p["transcription"]
                        require(ipa.startswith("[") and ipa.endswith("]") and len(ipa)>2,
                                f"{path} IPA missing for {name}")
                require(names, f"Missing markers in {path}")
                require(len(set(centers)) == len(centers), f"Overlapping points in {path}")
                count += len(names)
            points += count
            require(activity.get("numAct", count) == count, f"Count mismatch {path}")
            for img in images:
                f = img.lstrip("/")
                require((ROOT / f).is_file(), f)
                # The body pictures ship in the base packs. Avoid duplicates.
                if key != "bodyExplore":
                    files.add(f)
    print(len(catalog["cats"]), "categories,", len(seen), "atlases,",
          panels, "panels,", points, "points")
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    files = collect()
    pack = ROOT / "atlases.zip"
    if args.build:
        with ZipFile(pack, "w") as z:
            for name in sorted(files):
                info = ZipInfo(name)
                info.external_attr = 0o100644 << 16
                z.writestr(info, (ROOT / name).read_bytes(),
                           compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(pack) as z:
        require(sorted(z.namelist()) == sorted(files), "Incorrect offline file list")
        for name in files:
            require(z.read(name) == (ROOT / name).read_bytes(), name)
    print(f"{pack.name} OK, {len(files)} files, {pack.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
