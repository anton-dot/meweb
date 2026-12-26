"""Check all visible atlases and build or verify their offline content pack."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = set("ru-RU vi-VN zh-CN hi-IN th-TH tr-TR pt-BR de-DE id-ID fr-FR es-ES ar-SA".split())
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
    files = set()
    seen = set()
    panels = points = quests = steps = 0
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
            require(activity["img"].startswith("/explore/covers/"), key)
            images = {activity["img"]}
            count = 0
            stories = {}
            scenes = {}

            for panel in atlas["items"]:
                panels += 1
                require(panel["image"].startswith("/explore/scenes/"), path)
                images.add(panel["image"])
                geometry = tuple(panel[k] for k in ("imageX", "imageY", "imageW", "imageH"))
                bounds, labels = scenes.setdefault(panel["image"], (geometry, set()))
                require(bounds == geometry, f"Misaligned layers in {path}")
                names = set()
                centers = []
                for p in panel["points"]:
                    check_labels(p)
                    require("image" not in p, f"Unused point image in {path}: {p['name']}")
                    name = p["name"].strip().casefold()
                    require(name and name not in names, f"{path} duplicate {name}")
                    require(name not in labels, f"Repeated scene word {name} in {path}")
                    labels.add(name)
                    names.add(name)
                    for clue in p.get("clues", []):
                        title = clue["story"].strip()
                        require(title and clue["text"].strip(), f"Empty clue in {path}")
                        image, route = stories.setdefault(title, (panel["image"], {}))
                        require(panel["image"] == image, f"Mixed scenes in {title}")
                        order = clue["order"]
                        require(type(order) is int and order not in route and name not in route.values(),
                                f"Duplicate or invalid step in {title}")
                        route[order] = name
                    x = p["pointX"] + p["pointW"] / 2
                    y = p["pointY"] + p["pointH"] / 2
                    require(0 <= x < panel["imageW"] and 0 <= y < panel["imageH"],
                            f"{path} misplaced {name}")
                    centers.append((x, y))
                    ipa = p.get("transcription", "")
                    require(ipa.startswith("[") and ipa.endswith("]") and ipa[1:-1].strip(),
                            f"{path} IPA missing for {name}")
                require(names, f"Missing markers in {path}")
                require(len(set(centers)) == len(centers), f"Overlapping points in {path}")
                count += len(names)
            require(count >= 20 and stories, f"Incomplete atlas {path}")
            for title, (_, route) in stories.items():
                require(len(route) >= 3 and sorted(route) == list(range(len(route))),
                        f"Incomplete quest {title}")
                quests += 1
                steps += len(route)
            points += count
            require(activity.get("numAct") == count, f"Count mismatch {path}")
            for img in images:
                f = img.lstrip("/")
                require(".." not in Path(f).parts and (ROOT / f).is_file(), f)
                files.add(f)
    stored = {p.relative_to(ROOT).as_posix() for p in (ROOT / "explore").rglob("*") if p.is_file()}
    require(stored == files, f"Unexpected or missing atlas files: {sorted(stored ^ files)}")
    print(len(catalog["cats"]), "categories,", len(seen), "atlases,",
          panels, "panels,", points, "points,", quests, "quests,", steps, "steps")
    return files | {CATALOG}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--catalog-only", action="store_true",
                      help="Validate source JSON and artwork without checking release archives")
    args = parser.parse_args()
    files = collect()
    if args.catalog_only:
        return
    # Install the artwork before the catalog that refers to it.
    art = {f for f in files if f.startswith("explore/scenes/")}
    extra = {f for f in art if f.startswith("explore/scenes/extra/")}
    packs = {
        "atlas-scenes.zip": art - extra,
        "atlas-extra.zip": extra,
        "atlases.zip": files - art,
    }
    links = [link.rsplit("/", 1)[-1] for link in load("info/info.json")["DownloadLinks"]]
    separate = [link for link in links if link in packs]
    require(not separate or separate == list(packs), "Check atlas download links")
    for name, paths in packs.items():
        check_pack(ROOT / name, paths, args.build)


def check_pack(pack, files, build):
    if build:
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
