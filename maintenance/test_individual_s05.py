"""One Seat to Earth. Keep the radio advice independent, even after a retry."""
import unittest

import check_story_translations as audit
from story_actions import sequence
from test_story_actions import accepted, lines, scene, script
from test_story_genres import after_reply


KEY = 'g_one_seat_to_earth'


class PickupAtTheStation(unittest.TestCase):
    def test_readout_and_two_hatches(self):
        audit.check_story(KEY)
        self.assertEqual(list(sequence(KEY)), 'choice words report talk write'.split())
        air = lines('s05', 2)
        self.assertEqual(accepted(air[4]), {"it's risky but you'd get thirty extra minutes"})
        plan = lines('s05', 4)
        self.assertEqual(' '.join(script(plan[2])['words']),
                         'Waiting is safer for me, but we might run out of air.')
        gauge = lines('s05', 5)[-1]
        self.assertIn('fifty-five', gauge['name'])
        self.assertIn('Five minutes later', gauge['name'])
        self.assertIn('Fifty minutes left', gauge['name'])
        last = scene('s05', 6)
        self.assertEqual(last['name'], 'Twenty Minutes Later')
        rows = last['items']
        self.assertIn('Thirty minutes', rows[5]['name'])
        self.assertIn('five minutes', rows[6]['name'])
        self.assertIn('front hatch', rows[3]['name'])
        self.assertIn('back hatch', rows[5]['name'])
        self.assertTrue(rows[3]['image'].endswith('/hatch.webp'))
        self.assertEqual({x['image'] for x in rows[3:9]}, {rows[3]['image']})

    def test_radio_recommendation_success_retry_and_skip(self):
        last = scene('s05', 6)
        self.assertTrue({'talk', 'branch', 'resume', 'reactions'} <= set(last['requiredStoryFeatures']))
        self.assertIn('write', last['requiredStoryFeatures'])
        rows = last['items']
        call, = (r for r in rows if r['dialogType'] == 'Talk')
        self.assertEqual(call['replyActor'], 'Bea')
        self.assertIn('Bea', {a['id'] for a in last['actors'] if a['image']})
        self.assertNotIn('meta', call)
        self.assertNotIn('words', script(call))
        self.assertNotRegex(call['name'].lower(), 'longer|safer|five|antenna')
        self.assertTrue(all('but' in tr['name'] for tr in call['translates']))
        forms = accepted(call)
        self.assertEqual(len(forms), len(call['actions']))
        self.assertTrue({"going around takes longer but it's safer",
                         "using the back hatch takes five minutes longer but it's safer",
                         "it takes five extra minutes but it's safer",
                         "it takes longer but you'll avoid the antenna",
                         "going around takes longer but it's less risky"} <= forms)
        self.assertFalse({"it's safer", "it takes longer", "it takes longer but it's riskier",
                          "it's faster but safer", "it is safer but takes longer"} & forms)
        retry, typed, again, ship = rows[rows.index(call) + 1:rows.index(call) + 5]
        self.assertEqual(script(retry)['id'], script(call)['onMiss'])
        self.assertEqual(script(call)['mistakes']['hintAfter'], 2)
        self.assertFalse(script(call)['mistakes']['penalty'])
        self.assertIs(after_reply(rows, call), typed)
        self.assertEqual(script(typed)['id'], script(call)['next'])
        self.assertEqual((typed['replyActor'], typed['meta']), ('Bea', 'sentenceCheck'))
        self.assertEqual(script(again)['id'], script(typed)['onMiss'])
        self.assertIs(after_reply(rows, typed), ship)
        variants = {a['name']: a['translates'] for a in call['actions']}
        self.assertEqual({a['name']: a['translates'] for a in typed['actions']}, variants)
        self.assertNotEqual(variants["Using the back hatch takes longer, but it's safer."],
                            variants["Going around takes longer, but it's safer."])
        self.assertEqual(script(call)['results'], script(typed)['results'])
        self.assertEqual({script(a)['next'] for a in call['actions']}, {script(ship)['id']})
        self.assertIn('ship swings around', ship['name'])
        self.assertEqual(script(ship)['audio']['effect'], 'radio.mp3')

    def test_one_chair_two_patients_and_a_teddy_bear(self):
        promise = lines('s05', 3)
        self.assertTrue(promise[0]['image'].endswith('/patient.webp'))
        self.assertIn('without fur', promise[3]['name'])
        self.assertIn('at six', lines('s05', 5)[7]['name'])
        ending = lines('s05', 6)
        seat, second, plan, visit = ending[-4:]
        self.assertIn("I've got a seat", seat['name'])
        self.assertIn('daughter', second['name'])
        self.assertIn('Six fifteen', plan['name'])
        self.assertIn('bear', visit['name'])
        self.assertTrue(seat['image'].endswith('/seat.webp'))
        self.assertTrue(visit['image'].endswith('/six.webp'))
        self.assertFalse(any(x.get('image') in {seat['image'], visit['image']} for x in ending[:-4]))
