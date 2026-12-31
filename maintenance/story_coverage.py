"""Compare authored actions and effects across active dialogues, including drafts.

Run from the repository root with Python 3. Use --json for a machine-readable
index. Counts are stories, never player activity. A hidden alternative and the
main route in the same story contribute at most one to any feature.
"""
import argparse
import json
from collections import defaultdict

import check_story_translations as audit
from story_actions import action


# StoryEffectKind, StoryCardKind and PuzzleKind, respectively, in menglish
# cd86a1e, WEB_FL/menglish/lib/app/data/models/dialog. Refresh with the engine.
KINDS = {
    "scene": """snow rain fog lightning flash darken shake zoom highlight memory
        night day fireflies embers leaves sunbeams shockwave""".split(),
    "card": """flip fade slide sway shake pulse glow dissolve pageTurn iris shine
        sparkles frost lightning shockwave float orbit aurora ripple scan petals
        confetti curtain ink flyToBag newNote""".split(),
    "puzzle": """contradiction report archive identities voices sort identify
        overlay partner create rule frames lock combine recipe place letter
        differences negotiate liar logicGrid questions deduction sequence
        elimination pipes circuit switches mirrors lighting unblock bridges
        untangle weigh pour budget pack schedule ferry supplies ladder subwords
        crossword common odd guess groups compounds proofread rebus changes
        missing silhouettes jigsaw slide nonogram blackBox""".split(),
}


def cues(obj, tag):
    for effects in (as_list(obj.get("effects")), as_list(obj.get("optionalEffects"))):
        for effect in effects:
            yield "scene", kind(effect)
    for key in ("cardEffects", "optionalCardEffects"):
        for effect in (obj.get(key) or {}).values():
            if effect:
                yield "card", kind(effect)
    for key in ("stage", "give", "use", "journal", "listen", "condition", "set"):
        if obj.get(key):
            yield "other", key
    for key in ("effect", "music"):
        if (obj.get("audio") or {}).get(key):
            yield "other", f"{tag}.{key}"


def as_list(value):
    if not value:
        return []
    return value if isinstance(value, list) else [value]


def kind(effect):
    return effect if isinstance(effect, str) else effect["type"]


def inspect(module, read=audit.read):
    features = set()
    steps = []

    def collect(obj, tag):
        features.update(cues(obj, tag))
        if obj.get("story"):
            features.update(cues(obj["story"], tag))

    collect(module, "module")
    if module.get("apath"):
        features.add(("other", "soundtrack"))
    for chapter in module.get("storyChapters") or module["cats"]:
        for activity in chapter["activities"]:
            if activity["aType"] != "Dialog":
                steps.append(activity["aType"])
                continue
            scene = read(f"story/{module['dpath']}/dlg/{activity['rUrl']}.json")
            collect(scene, "dialog")
            for row in scene["items"]:
                collect(row, "line")
                for choice in row.get("actions", []):
                    if choice.get("story") or choice.get("optionalCardEffects") or choice.get("optionalEffects"):
                        collect(choice, "answer")
                step = action(row)
                if step:
                    steps.append(step)
                    family = "puzzle" if row.get("story", {}).get("puzzle") else "action"
                    features.add((family, step))
    return features, tuple(steps)


def coverage(cards, read=audit.read):
    groups = {family: {key: [] for key in kinds} for family, kinds in KINDS.items()}
    patterns = defaultdict(list)
    for i, card in enumerate(cards, 1):
        features, steps = inspect(read("module/" + card["rUrl"] + ".json"), read)
        for family, key in sorted(features):
            groups.setdefault(family, {}).setdefault(key, []).append(i)
        patterns[" ".join(steps)].append(i)
    groups["patterns"] = dict(sorted(patterns.items(), key=lambda pair: -len(pair[1])))
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    cards = [a for g in audit.read("module/stories.json")["cats"] for a in g["activities"]]
    groups = coverage(cards)
    if args.json:
        print(json.dumps(groups, ensure_ascii=False, indent=2))
        return
    print(f"{len(cards)} stories including drafts. Numbers follow catalog order.")
    for family, entries in groups.items():
        print(f"\n{family}")
        for key, ids in entries.items():
            if family == "patterns" and len(ids) < 2:
                continue
            print(f"{len(ids):3}  {key}  {', '.join(map(str, ids))}")


if __name__ == "__main__":
    main()
