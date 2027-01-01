"""Check minimum practice on successful paths in the linear ME Story catalog.

Counts opportunities, not learning. Traverse both sides of optional menus and
allow skipping Talk. Assume boards can be solved and retries eventually succeed.
Replays, checkpoints, hints and speech recognition are outside this model.
"""

import argparse
import json
from dataclasses import dataclass, replace

import check_story_translations as audit
from story_actions import action


@dataclass(frozen=True)
class State:
    memory: tuple = ()
    bag: frozenset = frozenset()
    choice: bool = False
    build: bool = False
    reply: bool = False
    phrase: bool = False
    ordered: bool = False

    def allows(self, step):
        test = step.get("condition")
        if not test:
            return True
        op = test["operator"]
        if op not in ("==", "!="):
            raise ValueError(f"Unsupported comparison {op}")
        target = test["value"]
        actual = dict(self.memory).get(test["variable"], type(target)())
        return (actual == target) == (op == "==")

    def apply(self, step):
        memory = dict(self.memory)
        memory.update(step.get("set", {}))
        bag = set(self.bag)
        if "give" in step:
            bag.add(step["give"]["id"])
        if step.get("consume"):
            bag.remove(step["use"])
        return replace(self, memory=tuple(sorted(memory.items())), bag=frozenset(bag))


def script(obj):
    return obj.get("story", {})


def reactions(rows):
    targets = set()
    for row in rows:
        step = script(row)
        for obj in (step, step.get("puzzle", {}), step.get("search", {}),
                    *map(script, row.get("actions", []))):
            for key in ("onMiss", "onHit"):
                value = obj.get(key, {})
                targets.update([value] if isinstance(value, str) else value.values())
    return targets


def practice(state, mode, row, answer):
    if script(row).get("mistakes", {}).get("kind") == "game":
        return state
    if (mode == "choice" and row.get("replyActor")
            and any(not a["isCorrect"] for a in row["actions"])):
        return replace(state, choice=True)
    if mode == "words" and state.choice:
        return replace(state, build=True)
    if (mode not in ("write", "talk") or not row.get("replyActor")
            or script(row).get("words") or script(row).get("letters")
            or not answer.get("countsAsAnswer", True)):
        return state
    # Keep short acceptable replies, even if a longer alternative exists.
    phrase = len(answer["name"].split()) >= 2
    return replace(state, reply=True, phrase=state.phrase or phrase,
                   ordered=state.ordered or (state.build and phrase))


def scene(rows, incoming):
    labels = {script(r)["id"]: i for i, r in enumerate(rows) if "id" in script(r)}
    labels["@end"] = len(rows)
    feedback = reactions(rows)
    unknown = feedback - labels.keys()
    if unknown:
        raise ValueError(f"Missing reactions {unknown}")
    pending = {(0, s) for s in incoming}
    visited, exits = set(), set()
    while pending:
        index, state = pending.pop()
        if (index, state) in visited:
            continue
        visited.add((index, state))
        if index == len(rows):
            exits.add(state)
            continue
        row = rows[index]
        step = script(row)
        if {"continueTo", "simplifyTo"} & step.get("mistakes", {}).keys():
            raise ValueError("Unsupported mistake branch")
        if step.get("id") in feedback or not state.allows(step):
            pending.add((index + 1, state))
            continue
        state = state.apply(step)
        mode = action(row)
        board = step.get("puzzle") or step.get("search") or {}
        target = board.get("onSuccess") or step.get("onSuccess") or step.get("next")
        if mode == "talk":
            # MoveNext does not select the answer's success edge.
            skip = step.get("next")
            pending.add((labels[skip] if skip else index + 1, state))
        if mode in ("combine", "contradiction"):
            inputs = set(board.get("inputs") or [board.get("evidence")])
            if not inputs <= state.bag:
                pending.add((labels[board["missing"]], state))
                continue
            if mode == "combine":
                bag = state.bag - inputs if board.get("consume") else state.bag
                state = replace(state, bag=bag | {board["result"]["id"]})
        choices = row.get("actions", [])
        found = False
        for answer in choices or [{}]:
            rule = script(answer)
            if not state.allows(rule):
                continue
            item = rule.get("use") or rule.get("needs")
            if item and item not in state.bag:
                continue
            if not answer.get("isCorrect", True):
                if rule.get("next"):
                    raise ValueError("Unexpected branch on a wrong answer")
                continue
            found = True
            dest = rule.get("onSuccess") or rule.get("next") or target
            next_state = practice(state, mode, row, answer)
            if rule.get("set") or rule.get("consume"):
                next_state = next_state.apply(rule)
            pending.add((labels[dest] if dest else index + 1, next_state))
        if not found:
            raise ValueError(f"No available success at line {index + 1}")
    if not exits:
        raise ValueError("No successful exit")
    return exits


def inspect(key, read=audit.read):
    module = read(f"module/{key}.json")
    if "nonlinearMap" in module.get("requiredStoryFeatures", []):
        raise ValueError(f"Nonlinear map in {key}")
    states = {State()}
    for chapter in module.get("storyChapters") or module["cats"]:
        for activity in chapter["activities"]:
            if activity["aType"] != "Dialog":
                raise ValueError(f"Unsupported activity in {key}")
            file = f"story/{module['dpath']}/dlg/{activity['rUrl']}.json"
            try:
                states = scene(read(file)["items"], states)
            except (KeyError, ValueError) as exc:
                raise ValueError(f"{file}: {exc}") from exc
    return {field: all(getattr(s, field) for s in states)
            for field in ("reply", "phrase", "ordered")}


def catalog(read=audit.read):
    return {card["rUrl"]: inspect(card["rUrl"], read)
            for group in read("module/stories.json")["cats"] for card in group["activities"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    options = parser.parse_args()
    results = catalog()
    if options.json:
        print(json.dumps(results, indent=2))
    else:
        for field in ("reply", "phrase", "ordered"):
            gaps = [key for key, flags in results.items() if not flags[field]]
            print(f"{field}: {len(results) - len(gaps)}/{len(results)}. Exceptions: {', '.join(gaps) or 'none'}")
