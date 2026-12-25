"""Check the four-stage TOP expansion using only Python's standard library."""

from collections import Counter
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SLOT = re.compile(r'\{txt:([^{}]+)\}')


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8-sig'))


def labels(entries, locales, field='name'):
    assert sorted(t['lang'] for t in entries) == sorted(locales)
    for t in entries:
        assert t[field].strip() and t[field] == t[field].strip()
        assert not any(c in t[field] for c in ('\ufffd', '???', '{txt:', '*'))


def check_deck(key, spec, activity, locales):
    battle = spec['kind'] == 'inline'
    folder = 'inline' if battle else 'dict'
    kind = 'InlineSelect' if battle else 'UNIVERSAL'
    assert activity['aType'] == spec['intendedActivityType'] == kind
    assert not activity.get('fordev') and not activity.get('inProgress')
    deck = read(f'{folder}/{key}.json')
    assert deck['name'] == spec['name'] == activity['name']
    labels(deck['Translations'], locales)
    labels(activity['translates'], locales)
    items = deck['items']
    n = len(items)
    assert n == activity['numAct'] == spec['actualCards'] == spec['targetCards'] > 0
    assert [i['id'] for i in items] == list(range(n))
    seen = set()
    answers = Counter()
    meanings = {lang: set() for lang in locales}
    if battle:
        assert deck['choiceMode'] is True and deck['isRandom'] is True
        assert len(spec['choices']) in (2, 3)
    else:
        assert n == deck['numWords']
    for item in items:
        labels(item['translates'], locales)
        prompt = item['name']
        if battle:
            assert prompt == 'Choose the verb.'
            mask = item['taskMask']
            slots = SLOT.findall(mask)
            assert len(slots) == 1
            prompt = SLOT.sub('___', mask)
            assert '{' not in prompt and '}' not in prompt
            options = [a['name'] for a in item['answers']]
            assert len(set(options)) == len(options)
            assert sorted(options) == sorted(spec['choices'])
            assert all(a['answerType'] == 2 for a in item['answers'])
            assert slots[0].lower() in options
            answers[slots[0].lower()] += 1
            labels(item['masktranslates'], locales)
            labels(item['masktranslates'], locales, 'explanation')
        else:
            ipa = item['transcription']
            if len(prompt.split()) <= 3:
                assert re.fullmatch(r'\[[^?\[\]]+\]', ipa), prompt
            else:
                assert not ipa
            for t in item['translates']:
                meaning = re.sub(r'\W', '', t['name'].casefold())
                assert meaning and meaning not in meanings[t['lang']], (prompt, t['lang'])
                meanings[t['lang']].add(meaning)
                assert t.get('spokenName', t['name']).strip()
                if key == 'top_common_mistakes':
                    assert t['studyNote'] and '«' not in t['name']
        normalized = ' '.join(prompt.casefold().split())
        assert normalized and normalized not in seen, prompt
        seen.add(normalized)
    if battle:
        assert answers == {x: n // len(spec['choices']) for x in spec['choices']}
    return ('questions' if battle else 'cards'), n


def main():
    if not __debug__:
        raise RuntimeError('Run without -O so validation assertions are enabled.')
    plan = read('docs/top-vocabulary-expansion.json')
    locales = plan['locales']
    assert len(locales) == len(set(locales)) == 12
    assert {'es-ES', 'ar-SA'} <= set(locales)
    catalog = read('module/top_module.json')
    entries = [(c['name'], a) for c in catalog['cats'] for a in c['activities']]
    # Keep the expression list available as source data without a second menu entry.
    assert not any(a.get('rUrl') == 'etc/makeTakeCards' for _, a in entries)
    icons = set()
    for _, activity in entries:
        icon = activity['img']
        assert icon.startswith('/img/dict/top/') and icon.endswith('.png'), icon
        content = (ROOT / icon.lstrip('/')).read_bytes()
        assert content.startswith(b'\x89PNG\r\n\x1a\n'), icon
        assert content[12:16] == b'IHDR' and content[16:24] == (256).to_bytes(4, 'big') * 2, icon
        assert content not in icons, f'Duplicate TOP icon: {icon}'
        icons.add(content)
    assert sum(category == 'Verb Battles' for category, _ in entries) == 24
    totals = Counter()
    decks = Counter()
    for spec in plan['sets']:
        if not spec.get('stage'):
            continue
        key = spec['rUrl']
        matches = [(c, a) for c, a in entries if a.get('rUrl') == key]
        assert len(matches) == 1 and matches[0][0] == spec['category'], key
        try:
            kind, n = check_deck(key, spec, matches[0][1], locales)
        except (AssertionError, KeyError) as error:
            raise AssertionError(f'{key}: {error}') from error
        totals[kind] += n
        decks[kind] += 1
    assert totals == {'cards': 2900, 'questions': 980}
    assert decks == {'cards': 32, 'questions': 24}
    print(f"{decks['cards']} dictionaries, {totals['cards']} cards, "
          f"{decks['questions']} battles, {totals['questions']} questions, "
          f"{len(locales)} locales")


if __name__ == '__main__':
    main()
