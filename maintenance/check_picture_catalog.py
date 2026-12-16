"""Cross-check the picture menu, draft plan and released dictionaries."""

import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from check_picture_icons import main as check_icons


ROOT = Path(__file__).resolve().parents[1]
LOCALES = {"ru-RU", "vi-VN", "zh-CN", "hi-IN", "th-TH",
           "tr-TR", "pt-BR", "de-DE", "id-ID", "fr-FR"}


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


def check_illustrations(data, spec, images):
    key = spec["rUrl"]
    items = data["items"]
    require(len(items) == spec["actualCards"], f"{key}: unexpected published count")
    words = {w.casefold() for w in spec["addedWords"]}
    require(len(words) == len(spec["addedWords"]), f"{key}: duplicate planned word")
    answers = set()
    ids = set()
    for card in items:
        name = card["name"]
        require(card["id"] not in ids, f"{key}: duplicate id for {name}")
        ids.add(card["id"])
        for lang, label in labels(card).items():
            answer = lang, label.strip().casefold()
            require(answer not in answers, f"{key}: ambiguous {lang} answer {label}")
            answers.add(answer)
        ipa = card.get("transcription", "")
        require(ipa.startswith("[") and ipa.endswith("]") and ipa[1:-1].strip(),
                f"{key}: invalid transcription for {name}")
        path = Path(card["image"].removeprefix("/"))
        require(path.is_relative_to("img/dict") and ".." not in path.parts,
                f"{key}: invalid image path for {name}")
        image = (ROOT / path).read_bytes()
        require(image, f"{key}: empty image for {name}")
        if name.casefold() in words:
            words.remove(name.casefold())
            require(path.is_relative_to("img/dict/pictureCards") and path.suffix == ".webp",
                    f"{key}: expected a card illustration for {name}")
            require(image[:4] == b"RIFF" and image[8:12] == b"WEBP"
                    and int.from_bytes(image[4:8], "little") + 8 == len(image),
                    f"{key}: incomplete WebP for {name}")
            digest = sha256(image).digest()
            require(digest not in images, f"{path} duplicates {images.get(digest)}")
            images[digest] = path
    require(not words, f"{key}: missing illustrated words {words}")


def main():
    check_icons()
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
            if key in targets and targets[key].get("status") == "published":
                check_illustrations(data, targets[key], images)
            stats["published"] += 1
            stats["cards"] += size
    require(not targets.keys() - seen, "Plan refers to deleted menu items")
    stored = {p.relative_to(ROOT) for p in (ROOT / "img/dict/pictureCards").rglob("*.webp")}
    require(stored == set(images.values()), "Unreferenced picture card illustrations")
    print(f"{len(images)} unique card illustrations")
    print(f"{len(menu['cats'])} categories, {stats['published']} ready, "
          f"{stats['drafts']} drafts, {stats['cards']} published cards")


if __name__ == "__main__":
    main()
