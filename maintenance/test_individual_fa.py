"""My First Apartment. The tenant inspects, reports, and keeps a signed copy."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, scene, script
from test_story_genres import after_reply


KEY = 'g_my_first_apartment'


class MoveIn(unittest.TestCase):
    def test_observations_and_guesses(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), "choice words search talk search write".split())
        wall = scene('fa', 3)
        self.assertIn("there's a puddle by", wall['items'][0]['name'])
        rows = scene('fa', 4)['items']
        choice, = (r for r in rows if r['actions'])
        self.assertEqual(choice['image'], wall['bg'])
        self.assertEqual(choice['replyActor'], 'Nia')
        for a in choice['actions']:
            self.assertIn('Water stain', a['name'])
            self.assertIn('balcony door', a['name'])
        self.assertIn('peeling paint', next(iter(accepted(choice))))
        i = rows.index(choice)
        reactions = {script(r)['id']: r['name'] for r in rows[i + 1:i + 3]}
        self.assertIn('last night', reactions[script(choice)['onMiss']])
        tenant, = (a for a in choice['actions'] if 'tenant' in a['name'])
        self.assertIn('who', reactions[script(tenant)['onMiss']])
        self.assertIn('signed copy', after_reply(rows, choice)['name'])

    def test_trace_the_leak_before_the_repair(self):
        chapter = scene('fa', 5)
        rows = chapter['items']
        self.assertTrue({'search', 'resume'} <= set(chapter['requiredStoryFeatures']))
        caption, = (r for r in rows if 'words' in script(r))
        self.assertEqual(caption['replyActor'], 'Nia')
        self.assertIn("there's a water stain by the balcony door", accepted(caption))
        self.assertIn('zoom in', after_reply(rows, caption)['name'])
        self.assertNotIn(scene('fa', 6)['bg'], [a['image'] for a in chapter['actors']])
        task, = (r for r in rows if 'search' in script(r))
        self.assertNotIn('replyActor', task)
        i = rows.index(task)
        self.assertFalse(any('gap' in r['name'].lower() for r in rows[:i + 1]))
        board = script(task)['search']
        self.assertEqual(board['targets'], ['gap'])
        self.assertEqual((board['width'], board['height']), (960, 640))
        self.assertEqual(rows[i - 1]['image'], board['image'])
        self.assertTrue((audit.ROOT / board['image'].lstrip('/')).is_file())
        for x, y, name in ((375, 395, 'gap'), (558, 350, 'gap'), (516, 301, 'gap'),
                           (474, 500, 'drop'), (458, 592, 'puddle'), (870, 141, 'wall'),
                           (710, 352, 'frame'), (241, 405, 'rubber'), (124, 174, 'panel')):
            hits = [z['id'] for z in board['spots']
                    if z['x'] <= x < z['x'] + z['w'] and z['y'] <= y < z['y'] + z['h']]
            self.assertEqual(hits, [name])
        retry = script(task)['onMiss']
        feedback = {script(r)['id']: r['name'] for r in rows[i + 1:i + 3]}
        self.assertEqual(set(retry.values()), set(feedback))
        self.assertIn('drop', feedback[retry['puddle']])
        self.assertIn('sunlight', feedback[retry['*']])
        self.assertFalse(script(task)['mistakes']['penalty'])
        reveal = rows[i + 3]
        self.assertEqual(reveal['actor'], 'Nia')
        self.assertIn('gap under the balcony door', reveal['name'])
        self.assertEqual(reveal['image'], board['image'])
        self.assertIn('torn', scene('fa', 6)['items'][0]['name'])

    def test_asking_to_be_home_for_the_repair_is_optional(self):
        data = scene("fa", 6)
        self.assertTrue({"branch", "talk"} <= set(data["requiredStoryFeatures"]))
        offer, request, retry, model, reply = data["items"][2:]
        self.assertIn("repair the wall", offer["name"])
        self.assertEqual((request["dialogType"], request["replyActor"]), ("Talk", "Nia"))
        self.assertEqual(script(request)["onMiss"], script(retry)["id"])
        self.assertNotIn("next", script(request))
        self.assertEqual(len(request["actions"]), len(accepted(request)))
        self.assertTrue({"can you give me a heads-up", "could you text me before you come back",
                         "could i get advance notice of your next visit",
                         "please let me know before you return"} <= accepted(request))
        self.assertNotIn("come back tomorrow", accepted(request))
        self.assertEqual({script(a)["next"] for a in request["actions"]}, {script(reply)["id"]})
        self.assertIs(after_reply(data["items"], request), model)
        self.assertEqual(model["actor"], "Nia")
        self.assertEqual(model["name"], script(request)["results"]["words"][0]["name"])
        self.assertIn("day before", reply["name"])

    def test_new_room_then_the_signed_copy(self):
        rows = scene('fa', 7)['items']
        report, = (r for r in rows if r['dialogType'] == 'Write')
        self.assertEqual(report['replyActor'], 'Nia')
        self.assertEqual(report['meta'], 'sentenceCheck')
        self.assertNotIn('words', script(report))
        variants = accepted(report)
        self.assertEqual(len(variants), len(report['actions']))
        self.assertIn("in the hallway there's a scratch on the floor", variants)
        self.assertIn("there is already a scratch on the hallway floor", variants)
        self.assertIn('the hallway floor is already scratched', variants)
        self.assertNotIn('i scratched the hallway floor', variants)
        self.assertIn('both copies', after_reply(rows, report)['name'])
        self.assertEqual(rows[-1]['image'], '/story/fa/img/book.webp')
        self.assertEqual(script(rows[-1])['audio']['effect'], 'pen.mp3')
        end = scene('fa', 8)
        gus, = (a for a in end['actors'] if a['id'] == 'Gus')
        self.assertEqual(gus['image'], '/story/fa/img/text.webp')
        self.assertIn('Completely dry', end['items'][2]['name'])
        self.assertIn('put it in writing', end['items'][-1]['name'])
        self.assertEqual(end['items'][-1]['image'], end['bg'])
