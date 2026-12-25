"""Run with Python 3 before publishing a new MENGLISH story."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = set("ru-RU vi-VN zh-CN hi-IN th-TH tr-TR pt-BR de-DE id-ID fr-FR es-ES ar-SA".split())


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def check(obj, where, key="translates"):
    seen = set()
    for entry in obj.get(key) or []:
        tag, name = entry.get("lang"), entry.get("name")
        if not tag or tag in seen or not isinstance(name, str) or not name.strip():
            raise ValueError(f"{where}: duplicate or empty translation {tag!r}")
        seen.add(tag)
    missing = REQUIRED - seen
    if missing:
        raise ValueError(f"{where}: missing {', '.join(sorted(missing))}")


def check_dialog(path):
    scene = read(path)
    check(scene, path, "Translations" if "Translations" in scene else "translations")
    if not scene.get("items"):
        raise ValueError(f"{path}: empty dialogue")
    for i, item in enumerate(scene["items"]):
        line = f"{path} items[{i}]"
        check(item, line)
        for j, option in enumerate(item.get("actions") or []):
            check(option, f"{line} actions[{j}]")


def check_story(key):
    game = read(f"module/{key}.json")
    for i, point in enumerate((game.get("startMap") or {}).get("points") or []):
        if point.get("name") or point.get("translates"):
            check(point, f"{key} map point {i}")
    if not game.get("cats"):
        raise ValueError(f"{key}: no chapters")
    for i, chapter in enumerate(game["cats"]):
        check(chapter, f"{key} chapter {i}")
        for activity in chapter["activities"]:
            scene = activity["rUrl"]
            check(activity, f"{key} activity {scene}")
            if activity["aType"] == "Dialog":
                check_dialog(f"story/{game['dpath']}/dlg/{scene}.json")


def main():
    titles = released = 0
    for group in read("module/stories.json")["cats"]:
        for card in group["activities"]:
            key = card["rUrl"]
            check(card, f"catalog {key}")
            # Old catalogs can omit the synopsis entirely. Once present,
            # the English source and each title translation need a synopsis.
            if "description" in card or any("description" in t for t in card["translates"]):
                for entry in [card, *card["translates"]]:
                    description = entry.get("description")
                    if not isinstance(description, str) or not description.strip():
                        raise ValueError(f"catalog {key}: missing description for {entry.get('lang', 'en-US')}")
            titles += 1
            if not card.get("inProgress"):
                check_story(key)
                released += 1
    print(f"OK: {titles} titles, {released} released stories, {len(REQUIRED)} required locales")


if __name__ == "__main__":
    main()
