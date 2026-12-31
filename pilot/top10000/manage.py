"""Build, verify or inspect the isolated MENGLISH TOP 10,000 pilot. Python >= 3.9."""
import argparse
import gzip
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
SOURCE = ROOT / 'dict/top_countable_top_10000.json'
EXTRAS = ['contexts.json', 'links.json', 'other-uses.json']
MASK = re.compile(r'\{txt:([^{}]+)\}')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), 'duplicate JSON key')
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def split(source):
    locales = [entry['lang'] for entry in source['Translations']]
    require(len(set(locales)) == len(locales) == 12, 'expected 12 distinct locales')
    core = {**source, 'items': []}
    tables = {lang: {} for lang in locales}
    require(len(source['items']) == source['numWords'] == 10000, 'expected 10000 rows')
    for item in source['items']:
        key = str(item['id'])
        require(type(item['id']) is int and key not in tables[locales[0]], 'duplicate or invalid id '+key)
        require(item['image'] == '/fake_path/', 'real image in input, update exporter before proceeding')
        require([t['lang'] for t in item['translates']] == locales, 'unexpected locale order at '+key)
        core['items'].append({field: item[field] for field in ('id', 'name', 'transcription')})
        for t in item['translates']:
            tables[t['lang']][key] = t['name']
    require(restore(core, tables) == source, 'lossy export')
    return core, tables


def restore(core, tables):
    rows = []
    for item in core['items']:
        tr = [{'lang': lang, 'name': col[str(item['id'])]} for lang, col in tables.items()]
        rows.append({**item, 'image': '/fake_path/', 'translates': tr})
    return {**core, 'items': rows}


def project_file(path):
    relative = Path(path)
    require(not relative.is_absolute() and '..' not in relative.parts, 'bad path '+path)
    return ROOT / relative


@lru_cache(maxsize=None)
def deck(path):
    require(path.startswith(('dict/', 'inline/')) and path.endswith('.json'), path)
    return read(project_file(path))['items']


def canonical(text):
    return text.casefold().replace('’', "'").strip()


def verify_extras(core, inventory=None):
    words = {str(i['id']): i['name'] for i in core['items']}
    contexts, links, others = [read(BASE / f) for f in EXTRAS]
    require(contexts['license'] == (BASE/'WORDNET-LICENSE.txt').read_text(encoding='utf8'), 'license')
    ctx = contexts['items']
    require(ctx.keys() == words.keys(), 'missing or extra context IDs')
    require(links.keys() <= words.keys() and others.keys() <= words.keys(), 'unknown link ID')
    review = {str(i) for group in read(BASE/'qa/context-review.json').values() for i in group}
    require(review <= words.keys(), 'unknown context review ID')
    for key, row in ctx.items():
        require(row['pos'] and row['context'].strip(), 'empty context '+key)
        if 'wn' in row:
            require(re.fullmatch(r'\d{8}-[nvar]', row['wn']), 'bad WordNet reference '+key)
    files, phrases, counts = {}, set(), {}
    for kind, items in [('images', links), ('phrases', links), ('otherUses', others)]:
        cnt = total = 0
        for key, record in items.items():
            entries = record if kind == 'otherUses' else record.get(kind, [])
            cnt += bool(entries)
            seen = set()
            for entry in entries:
                source, index = entry['source'], entry['row']
                rows = deck(source)
                require(0 <= index < len(rows), 'bad source row '+source)
                row = rows[index]
                word = canonical(words[key])
                if kind == 'images':
                    value = entry['path']
                    require(value.startswith('/img/dict/') and value == row['image'], 'image '+key)
                    require(canonical(row['name']) == word, 'image word '+key)
                    path = value.lstrip('/')
                    size = inventory[path] if inventory is not None else project_file(path).stat().st_size
                    require(size > 0, 'missing image '+path)
                    files[path] = size
                else:
                    value = entry['text']
                    actual = MASK.sub(r'\1', row.get('taskMask', row['name'])).strip()
                    require(actual == value and '{txt:' not in value, 'changed phrase '+source+' '+key)
                    require(re.search(r'(?<!\w)'+re.escape(word)+r'(?!\w)', canonical(value)),
                            'word missing in phrase '+word+' / '+value)
                    if kind == 'otherUses':
                        require(entry['context'].strip(), 'empty alternative '+key)
                        require(value not in {x['text'] for x in links.get(key,{}).get('phrases',[])},
                                'repeated primary and alternative example '+key)
                    else:
                        phrases.add(value)
                require(value not in seen, 'duplicate link '+key)
                seen.add(value)
                total += 1
        counts[kind] = {'words': cnt, 'links': total}
    return {'contexts': len(ctx), 'wordNet': sum('wn' in x for x in ctx.values()),
            'contextReview': len(review), 'withMediaOrExample': len(links), **counts,
            'uniqueImages': len(files), 'imageBytesIfAllFetched': sum(files.values()),
            'uniquePhraseTexts': len(phrases)}


def size(blob):
    return {'bytes': len(blob), 'gzipBytes': len(gzip.compress(blob, compresslevel=6, mtime=0))}


def benchmark(tables, counts):
    files = ['words.json', *EXTRAS, *['lang/'+loc+'.json' for loc in tables]]
    parts = {f: size((BASE/f).read_bytes()) for f in files}
    def total(names):
        return {k: sum(parts[f][k] for f in names) for k in ('bytes','gzipBytes')}
    cases = {}
    for label, langs in [('one', ['ru-RU']), ('two', ['ru-RU', 'de-DE']), ('all', list(tables))]:
        names = ['words.json', *['lang/'+l+'.json' for l in langs]]
        cases[label] = {'locales': langs, 'core': total(names), 'enriched': total(names+EXTRAS)}
    return {'sourceSha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'original': size(SOURCE.read_bytes()), 'gzipLevel': 6, 'counts': counts,
            'cases': cases, 'files': parts}


def run(build=False, inventory=None):
    source = read(SOURCE)
    core, tables = split(source)
    expected = {'words.json': core, **{'lang/'+l+'.json': col for l,col in tables.items()}}
    existing = {p.stem for p in (BASE/'lang').glob('*.json')}
    require(existing <= set(tables), 'unexpected language file')
    if not build:
        require(existing == set(tables), 'missing language file')
    counts = verify_extras(core, inventory)
    if build:
        (BASE/'lang').mkdir(exist_ok=True)
        for name, obj in expected.items():
            (BASE/name).write_bytes(encode(obj))
    for name, obj in expected.items():
        require((BASE/name).read_bytes() == encode(obj), 'mismatch '+name)
    exported = {l: read(BASE/'lang'/(l+'.json')) for l in tables}
    restored = restore(read(BASE/'words.json'), exported)
    require(restored == source, 'restored cards differ from the original')
    report = benchmark(tables, counts)
    if not build:
        saved = read(BASE/'qa/sizes.json')
        # Compressed sizes can vary by zlib version, so compare source and raw sizes.
        require(saved['sourceSha256'] == report['sourceSha256'], 'source changed')
        require(saved['counts'] == counts, 'stale coverage report')
        for name, actual in report['files'].items():
            require(saved['files'][name]['bytes'] == actual['bytes'], 'stale size for '+name)
    if build:
        (BASE/'qa/sizes.json').write_bytes(encode(report))
    return report


def lookup(query, locales):
    items = read(BASE/'words.json')['items']
    row = next((i for i in items if canonical(i['name']) == canonical(query)),None)
    require(row is not None, 'word not found')
    key = str(row['id'])
    tables = {p.stem:p for p in (BASE/'lang').glob('*.json')}
    return {**row, 'translations': {l:read(tables[l])[key] for l in locales},
            **read(BASE/'contexts.json')['items'][key],
            **read(BASE/'links.json').get(key,{}), 'otherUses': read(BASE/'other-uses.json').get(key,[])}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['build','check','lookup'], nargs='?', default='check')
    ap.add_argument('word', nargs='?')
    ap.add_argument('languages', nargs='*')
    args = ap.parse_args()
    if args.action == 'lookup':
        if not args.word:
            ap.error('lookup needs a word')
        result = lookup(args.word, args.languages or ['ru-RU'])
    else:
        result = run(args.action == 'build')
    print(json.dumps(result, ensure_ascii=False, indent=2))
