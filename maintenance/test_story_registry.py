"""Keep the 138-entry ME Story review queue in sync with its source files."""
import re
import unittest

import check_story_translations as audit


class StoryRegistry(unittest.TestCase):
    def test_individuality_reports_and_next_batch(self):
        docs = audit.ROOT / "docs"
        registry = (docs / "story-registry.md").read_text(encoding="utf-8")
        section = registry.split("## Индивидуальность историй\n", 1)[1].split("\n## ", 1)[0]
        cards = [card for group in audit.read("module/stories.json")["cats"]
                 for card in group["activities"]]
        progress = re.search(r"Проверено (\d+) из (\d+)\. Осталось (\d+)\.", section)
        self.assertIsNotNone(progress)
        done, total, left = map(int, progress.groups())
        self.assertEqual(total, 151)  # Fixed cohort, even if new stories are appended.
        self.assertEqual(done + left, total)
        self.assertLessEqual(total, len(cards))
        links = re.findall(r"\[№(\d+) ([^\]]+)\]\(story-reviews/individuality-(\d+)\.md#(g_\w+)\)", section)
        self.assertEqual(len(links), done)
        self.assertEqual(len(set(key for _, _, _, key in links)), done)
        covered = set()
        for offset in range(0, done, 5):
            batch = f"{1 + offset // 5:02d}"
            stem = f"story-reviews/individuality-{batch}"
            self.assertIn(f"]({stem}-initial.md)", section)
            self.assertTrue((docs / f"{stem}-initial.md").is_file())
            report = (docs / f"{stem}.md").read_text(encoding="utf-8")
            group = links[offset:offset + 5]
            self.assertEqual(len(group), min(5, total - offset))
            self.assertCountEqual(re.findall(r'<a id="(g_\w+)"></a>', report),
                                  [key for _, _, _, key in group])
            for index, title, number, key in group:
                with self.subTest(index=index, story=key):
                    self.assertEqual(number, batch)
                    self.assertIn(int(index), range(1, total + 1))
                    card = cards[int(index) - 1]
                    self.assertEqual((title, key), (card["name"], card["rUrl"]))
                    covered.add(int(index))
        remaining = [str(i) for i in range(1, total + 1) if i not in covered]
        self.assertEqual(len(remaining), left)
        if remaining:
            self.assertIn("Далее №" + ", ".join(remaining[:5]) + ".", section)
        else:
            self.assertNotIn("Далее №", section)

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
