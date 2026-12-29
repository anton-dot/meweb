"""Keep the 138-entry ME Story review queue in sync with its source files."""
import re
import unittest

import check_story_translations as audit


class StoryRegistry(unittest.TestCase):
    def test_catalog_coverage_and_reports(self):
        registry = (audit.ROOT / "docs/story-registry.md").read_text(encoding="utf-8")
        rows = [[cell.strip() for cell in line.split("|")[1:-1]]
                for line in registry.splitlines() if re.match(r"^\| \d{2} \|", line)]
        cards = [card for group in audit.read("module/stories.json")["cats"]
                 for card in group["activities"]]
        self.assertEqual(len(rows), 138)
        self.assertGreaterEqual(len(cards), 151)
        seen = set()
        done = 0
        for position, row in enumerate(rows, 14):
            batch, index, title, level, skill, source, status = row
            card = cards[position - 1]
            key = card["rUrl"]
            with self.subTest(index=index, story=key):
                self.assertNotIn(key, seen)
                seen.add(key)
                self.assertEqual(position, int(index))
                self.assertEqual(batch, f"{1 + (position - 14) // 5:02d}")
                self.assertEqual(level, card["level"])
                ru = next(t for t in card["translates"] if t["lang"] == "ru-RU")
                self.assertEqual(title, ru["name"])
                self.assertTrue(skill)
                self.assertRegex(source, rf"(?<!\w){re.escape(key)}(?!\w)")
                module = audit.ROOT / "module" / f"{key}.json"
                if status == "Нет модуля":
                    self.assertFalse(module.exists())
                    plan = re.search(r"/docs/([\w-]+\.md)#L\d+-L\d+", source)
                    self.assertIsNotNone(plan)
                    notes = (audit.ROOT / "docs" / plan[1]).read_text(encoding="utf-8")
                    self.assertIn(f"`{key}`", notes)
                if status.startswith("[Проверено]"):
                    done += 1
                    self.assertTrue(module.is_file())
                    self.assertEqual(status, f"[Проверено](story-reviews/{batch}.md#{key})")
                    doc = audit.ROOT / "docs/story-reviews" / f"{batch}.md"
                    self.assertIn(f'<a id="{key}"></a>', doc.read_text(encoding="utf-8"))
                    audit.check_story(key)
        self.assertIn(f"Завершено {done} из 138 историй.", registry)


if __name__ == "__main__":
    unittest.main()
