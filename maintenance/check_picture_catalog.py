"""Cross-check the picture menu, draft plan and released dictionaries."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unicodedata import normalize

from check_picture_icons import main as check_icons


ROOT = Path(__file__).resolve().parents[1]
LOCALES = {"ru-RU", "vi-VN", "zh-CN", "hi-IN", "th-TH",
           "tr-TR", "pt-BR", "de-DE", "id-ID", "fr-FR", "es-ES", "ar-SA"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def labels(item):
    key = item["name"]
    translations = item["translates"]
    result = {t["lang"]: t["name"] for t in translations}
    require(result.keys() == LOCALES and len(translations) == len(LOCALES),
            f"{key}: missing, extra or duplicate language")
    result["en-US"] = key
    require(all(v.strip() for v in result.values()), f"{key}: empty label")
    return result


def check_cards(key, items):
    answers = {}
    ids = set()
    for card in items:
        name = card["name"]
        require(card["id"] not in ids, f"{key}: duplicate id for {name}")
        ids.add(card["id"])
        for lang, label in labels(card).items():
            answer = lang, normalize("NFC", label.strip()).casefold()
            if answer in answers:
                raise ValueError(f"{key}: ambiguous {lang} answer {label!r} "
                                 f"for {answers[answer]!r} and {name!r}")
            answers[answer] = name


def check_release(data, spec):
    key = spec["rUrl"]
    items = data["items"]
    require(len(items) == spec["actualCards"], f"{key}: unexpected published count")
    words = {w.casefold() for w in spec["addedWords"]}
    require(len(words) == len(spec["addedWords"]), f"{key}: duplicate planned word")
    for card in items:
        name = card["name"]
        ipa = card.get("transcription", "")
        require(ipa.startswith("[") and ipa.endswith("]") and ipa[1:-1].strip(),
                f"{key}: invalid transcription for {name}")
        if name.casefold() in words:
            words.remove(name.casefold())
            require(card["image"].startswith("/img/dict/pictureCards/"),
                    f"{key}: expected a card illustration for {name}")
    require(not words, f"{key}: missing illustrated words {words}")


def check_images(key, items, files, images):
    for card in items:
        url = card.get("image") or ""
        path = Path(url.removeprefix("/"))
        require(url.startswith("/img/dict/pictureCards/") and path.suffix == ".webp" and ".." not in path.parts and path in files,
                f"{key}: missing or invalid illustration for {card['name']}: {url!r}")
        if path.is_relative_to("img/dict/pictureCards"):
            image = (ROOT / path).read_bytes()
            require(path.suffix == ".webp" and image[:4] == b"RIFF" and image[8:12] == b"WEBP"
                    and int.from_bytes(image[4:8], "little") + 8 == len(image),
                    f"{key}: incomplete WebP for {card['name']}")
            digest = sha256(image).digest()
            require(digest not in images or images[digest] == path,
                    f"{path} duplicates {images.get(digest)}")
            images[digest] = path


def main(files=None):
    check_icons()
    if files is None:
        files = {p.relative_to(ROOT) for p in (ROOT / "img/dict").rglob("*")
                 if p.is_file() and p.stat().st_size}
    images = {}
    menu = json.loads(read("module/hello_module.json"))
    plan = json.loads(read("docs/picture-cards-expansion.json"))
    targets = {s["rUrl"]: s for s in plan["sets"]}
    require(len(targets) == len(plan["sets"]), "Duplicate planning key")
    require(set(plan["locales"]) == LOCALES, "Wrong planning locales")
    seen = set()
    categories = set()
    stats = Counter()
    for category in menu["cats"]:
        title = category["name"]
        for lang, value in labels(category).items():
            require((lang, value) not in categories, f"Duplicate category: {value}")
            categories.add((lang, value))
        require(category["activities"], f"Empty category: {title}")
        titles = set()
        for deck in category["activities"]:
            key = deck["rUrl"]
            require(key and key != "no" and key not in seen, f"Invalid or repeated key: {key}")
            seen.add(key)
            for lang, value in labels(deck).items():
                require((lang, value) not in titles, f"{title}: duplicate label {value}")
                titles.add((lang, value))
            if key in targets:
                spec = targets[key]
                require(spec["category"] == title and spec["name"] == deck["name"],
                        f"{key}: plan and menu disagree")
                require(spec["targetCards"] > 0, f"{key}: missing estimate")
                if spec.get("status") == "published":
                    require(not deck.get("fordev"), f"{key}: published set is hidden")
            if deck.get("fordev"):
                require(key in targets and deck.get("numAct") == 0,
                        f"{key}: a draft must have a plan and no published count")
                stats["drafts"] += 1
                continue
            require(not deck.get("inProgress"), f"{key}: unfinished activity exposed")
            data = json.loads(read(f"dict/{key}.json"))
            size = len(data["items"])
            require(size > 0 and size == deck["numAct"] == data["numWords"],
                    f"{key}: empty dictionary or wrong item count")
            check_cards(key, data["items"])
            if key in targets and targets[key].get("status") == "published":
                check_release(data, targets[key])
            check_images(key, data["items"], files, images)
            stats["published"] += 1
            stats["cards"] += size
    require(not targets.keys() - seen, "Plan refers to deleted menu items")
    stored = {p.relative_to(ROOT) for p in (ROOT / "img/dict/pictureCards").rglob("*.webp")}
    require(stored == set(images.values()), "Unreferenced picture card illustrations")
    print(f"{len(images)} distinct WebP illustrations")
    print(f"{len(menu['cats'])} categories, {stats['published']} ready, "
          f"{stats['drafts']} drafts, {stats['cards']} published cards")


if __name__ == "__main__":
    main()
