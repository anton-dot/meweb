"""Check catalog music and scripted music cues, including drafts."""
import hashlib
import unittest

import check_story_translations as audit


def games():
    for group in audit.read("module/stories.json")["cats"]:
        for card in group["activities"]:
            key = card["rUrl"]
            yield key, audit.read(f"module/{key}.json")


class StoryMusic(unittest.TestCase):
    def check_track(self, game, url):
        folder = audit.ROOT / "story" / game["dpath"] / "mus"
        self.assertIsInstance(url, str)
        self.assertTrue(url.startswith(f"/story/{game['dpath']}/mus/"), url)
        track = audit.ROOT / url.lstrip("/")
        self.assertEqual(track.resolve().parent, folder.resolve())
        self.assertTrue(track.is_file(), url)
        self.assertGreater(track.stat().st_size, 0, url)
        return track

    def test_individual_background_tracks(self):
        owners = {}
        for key, game in games():
            with self.subTest(story=key):
                track = self.check_track(game, game["apath"])
                digest = hashlib.sha256(track.read_bytes()).digest()
                self.assertNotIn(digest, owners,
                                 f"{key} repeats the music of {owners.get(digest)}")
                owners[digest] = key

    def test_scripted_music_paths(self):
        for key, game in games():
            for chapter in game.get("storyChapters") or game["cats"]:
                for activity in chapter["activities"]:
                    if activity["aType"] != "Dialog":
                        continue
                    path = f"story/{game['dpath']}/dlg/{activity['rUrl']}.json"
                    for n, row in enumerate(audit.read(path)["items"], 1):
                        cue = row.get("story", {}).get("audio", {})
                        if "music" not in cue:
                            continue
                        with self.subTest(story=key, scene=path, line=n):
                            # An empty string intentionally stops the score.
                            if cue["music"] != "":
                                self.check_track(game, cue["music"])
