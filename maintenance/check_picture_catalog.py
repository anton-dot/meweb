"""Cross-check the picture menu, draft plan and released dictionaries."""

import json
from collections import Counter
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


def main():
    check_icons()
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
            stats["published"] += 1
            stats["cards"] += size
    require(not targets.keys() - seen, "Plan refers to deleted menu items")
    print(f"{len(menu['cats'])} categories, {stats['published']} ready, "
          f"{stats['drafts']} drafts, {stats['cards']} published cards")


if __name__ == "__main__":
    main()
