"""Run with Python 3 before publishing a new MENGLISH story."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = set("ru-RU vi-VN zh-CN hi-IN th-TH tr-TR pt-BR de-DE id-ID fr-FR es-ES ar-SA".split())


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


LANGS = {code.split("-")[0] for code in REQUIRED}


def locale(tag):
    if not isinstance(tag, str):
        return None
    return tag.strip().replace("_", "-").split("-")[0].lower()


def check(obj, where, key="translates"):
    seen = set()
    for entry in obj.get(key) or []:
        if not isinstance(entry, dict):
            raise ValueError(f"{where}: expected a translation object")
        tag, name = locale(entry.get("lang")), entry.get("name")
        if not tag or tag in seen or not isinstance(name, str) or not name.strip():
            raise ValueError(f"{where}: duplicate or empty translation {tag!r}")
        seen.add(tag)
    missing = LANGS - seen
    if missing:
        raise ValueError(f"{where}: missing {', '.join(sorted(missing))}")


def check_labels(scene, path, inherited=None):
    labels = scene.get("storyTranslations", {})
    if not isinstance(labels, dict):
        raise ValueError(f"{path}: expected storyTranslations dictionary")
    for source, row in labels.items():
        if not source.strip() or not isinstance(row, dict):
            raise ValueError(f"{path}: invalid localized label {source!r}")
        check({"translates": [{"lang": k, "name": v} for k, v in row.items()]},
              f"{path} storyTranslations[{source!r}]")

    labels = {**(inherited or {}), **labels}

    def label(text, location):
        if isinstance(text, str) and text.strip() and text.strip() not in labels:
            raise ValueError(f"{location}: missing storyTranslations for {text!r}")

    def walk(node, where):
        if isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, f"{where}[{i}]")
        if not isinstance(node, dict):
            return
        if isinstance(node.get("story"), dict) and "journal" in node["story"]:
            notes = node["story"]["journal"]
            for i, note in enumerate(notes if isinstance(notes, list) else [notes]):
                if isinstance(note, dict) and "complete" not in note:
                    for key in ("name", "text"):
                        label(note.get(key), f"{where}.story.journal[{i}].{key}")
        if "hint" in node:
            label(node["hint"], where)
        for key in ("give", "item", "result"):
            obj = node.get(key)
            if isinstance(obj, dict) and "id" in obj:
                for field in ("name", "text"):
                    label(obj.get(field), f"{where}.{key}.{field}")
        if "text" in node and "name" in node and "id" not in node:
            label(node["name"], where)
            label(node["text"], where)
        for field in ("grammar", "secrets"):
            for value in node.get(field) or []:
                label(value, f"{where}.{field}")
        for key, ending in (node.get("endings") or {}).items():
            check(ending, f"{where}.endings.{key}", "translations")
        if isinstance(node.get("results"), dict):
            for word in node["results"].get("words") or []:
                if isinstance(word, dict):
                    check(word, f"{where}.results.words")
                else:
                    label(word, f"{where}.results.words")
        for field, value in node.items():
            if field not in ("storyTranslations", "translates", "translations", "endings"):
                walk(value, f"{where}.{field}")

    walk(scene, path)


def check_dialog(path, inherited=None):
    scene = read(path)
    check_labels(scene, path, inherited)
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
    chapters = game.get("storyChapters", game.get("cats"))
    if not isinstance(chapters, list) or not chapters:
        raise ValueError(f"{key}: no chapters")
    check_labels(game, key)
    for i, chapter in enumerate(chapters):
        check(chapter, f"{key} chapter {i}")
        if not chapter.get("activities"):
            raise ValueError(f"{key} chapter {i}: no activities")
        for j, activity in enumerate(chapter["activities"]):
            scene = activity.get("rUrl")
            check(activity, f"{key} chapter {i} activity {j} ({scene})")
            if activity["aType"] == "Dialog":
                if not scene:
                    raise ValueError(f"{key} chapter {i} activity {j}: missing rUrl")
                check_dialog(f"story/{game['dpath']}/dlg/{scene}.json", game.get('storyTranslations'))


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
