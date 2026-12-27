import unittest
from unittest.mock import patch
import check_story_translations as audit


class StoryTranslations(unittest.TestCase):
    def setUp(self):
        translations = [{"lang": lang, "name": "ok"} for lang in sorted(audit.LANGS)]
        self.action = {"aType": "Dialog", "rUrl": "one", "translates": translations}
        self.chapter = {"translates": translations, "activities": [self.action]}
        self.game = {"dpath": "demo", "cats": [{"activities": [{"aType": "UNSUPPORTED"}]}],
                     "storyChapters": [self.chapter]}
        self.line = {"name": "Hi", "translates": translations}
        self.scene = {"translations": translations, "items": [self.line]}
        mock = patch.object(audit, "read", side_effect={
            "module/demo.json": self.game, "story/demo/dlg/one.json": self.scene}.__getitem__)
        mock.start()
        self.addCleanup(mock.stop)

    def test_real_chapters_take_priority(self):
        audit.check_story("demo")
        self.line["translates"] = self.line["translates"][1:]
        with self.assertRaisesRegex(ValueError, "missing ar"):
            audit.check_story("demo")

    def test_empty_new_chapters_do_not_fall_back(self):
        self.game.update(cats=[self.chapter], storyChapters=[])
        with self.assertRaisesRegex(ValueError, "no chapters"):
            audit.check_story("demo")
        del self.game["storyChapters"]
        audit.check_story("demo")

    def test_object_text_and_hints(self):
        self.line["story"] = {"give": {"id": "p", "name": "Pass", "text": "Day 1"},
                              "mistakes": {"hint": "Try"}}
        self.scene["storyTranslations"] = {k: dict.fromkeys(audit.LANGS, "ok")
                                           for k in ("Pass", "Day 1", "Try")}
        audit.check_story("demo")
        del self.scene["storyTranslations"]["Day 1"]["th"]
        with self.assertRaisesRegex(ValueError, "missing th"):
            audit.check_story("demo")

    def test_scene_can_use_module_labels_but_incomplete_override_is_invalid(self):
        self.game["storyTranslations"] = {"Key": dict.fromkeys(audit.LANGS, "ok")}
        self.line["story"] = {"give": {"id": "key", "name": "Key"}}
        audit.check_story("demo")
        self.scene["storyTranslations"] = {"Key": {"ar": "مفتاح"}}
        with self.assertRaisesRegex(ValueError, "missing"):
            audit.check_story("demo")

    def test_journal_labels_on_lines_and_answers(self):
        self.game["journal"] = True
        self.line["story"] = {"journal": {"id": "bell", "name": "A bell"}}
        self.line["actions"] = [{
            "name": "Look", "translates": self.line["translates"],
            "story": {"journal": [
                {"type": "task", "id": "door", "name": "Open", "text": "Use the key"},
                {"complete": "door"}]}
        }]
        with self.assertRaisesRegex(ValueError, "A bell"):
            audit.check_story("demo")
        self.game["storyTranslations"] = {k: dict.fromkeys(audit.LANGS, "ok")
                                          for k in ("A bell", "Open")}
        with self.assertRaisesRegex(ValueError, "Use the key"):
            audit.check_story("demo")
        self.scene["storyTranslations"] = {"Use the key": dict.fromkeys(audit.LANGS, "ok")}
        audit.check_story("demo")

    def test_duplicate_language_aliases(self):
        self.action["translates"] = [*self.action["translates"], {"lang": "ru_RU", "name": "ещё"}]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.check_story("demo")


if __name__ == "__main__":
    unittest.main()
