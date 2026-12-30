"""Find stories with only one choice, one sentence build and one free reply.

Walk the catalog in display order, including drafts. Count authored actions
across all dialogue files, not plays, users or paths through a branching story.
"""

import check_story_translations as audit


def action(row):
    script = row.get("story", {})
    choices = row.get("actions", [])
    if row.get("dialogType") == "Write":
        return "write" if row.get("meta") in ("sentenceCheck", "tenseCheck") else "short"
    if row.get("dialogType") == "Talk":
        return "talk"
    if script.get("words"):
        return "words"
    if script.get("letters"):
        return "letters"
    if script.get("puzzle"):
        return script["puzzle"]["kind"]
    if script.get("search"):
        return "search"
    if row.get("meta") == "practiceMenu":
        return "menu"
    if not choices:
        return None
    if any("use" in a.get("story", {}) for a in choices):
        return "use"
    if all(a.get("countsAsAnswer") is False for a in choices):
        return "decision" if all(a["isCorrect"] for a in choices) else "game"
    return "choice"


def sequence(key):
    module = audit.read(f"module/{key}.json")
    for chapter in module.get("storyChapters") or module["cats"]:
        for activity in chapter["activities"]:
            if activity["aType"] != "Dialog":
                yield activity["aType"]
                continue
            scene = audit.read(f"story/{module['dpath']}/dlg/{activity['rUrl']}.json")
            for row in scene["items"]:
                kind = action(row)
                if kind:
                    yield kind


def pending():
    cards = (a for group in audit.read("module/stories.json")["cats"] for a in group["activities"])
    for index, card in enumerate(cards, 1):
        if list(sequence(card["rUrl"])) == ["choice", "words", "write"]:
            yield index, card


if __name__ == "__main__":
    queue = list(pending())
    print(f"Choice → words → write ({len(queue)})")
    for i in range(0, len(queue), 5):
        print(" · ".join(f"{n} {c['name']}" for n, c in queue[i:i + 5]))
