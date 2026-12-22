"""Check every DOI in a BibTeX file against Crossref (fallback DataCite) and compare titles.
Usage: python -I doi_check.py references.bib out.txt   (also lists cited keys missing from the .bib via main.aux)"""
import concurrent.futures as cf, difflib, json, re, sys, urllib.parse, urllib.request

bib = open(sys.argv[1], encoding='utf8').read()
entries = re.findall(r'@(\w+)\{([^,]+),(.*?)\n\}', bib, re.S)


def field(body, name):
    m = re.search(name + r'\s*=\s*\{(.*?)\}\s*(,|$)', body, re.S)
    return m.group(1) if m else ''


def norm(s):
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\\.|[{}$]', '', s.lower()))


def look(doi):
    q = urllib.parse.quote(doi, safe='/')
    for url, path in ((f'https://api.crossref.org/works/{q}', ('message', 'title', 0)),
                      (f'https://api.datacite.org/dois/{q}', ('data', 'attributes', 'titles', 0, 'title'))):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'doi-check/1.0'})
            d = json.load(urllib.request.urlopen(req, timeout=30))
            for p in path:
                d = d[p]
            return url.split('/')[2], d
        except Exception:
            continue
    return None, None


def check(e):
    kind, key, body = e
    doi = field(body, 'doi')
    if not doi:
        return key, 'NO-DOI', field(body, 'url') or field(body, 'howpublished') or kind
    src, title = look(doi)
    if title is None:
        return key, 'FAIL', doi
    r = difflib.SequenceMatcher(None, norm(field(body, 'title')), norm(title)).ratio()
    return key, 'PASS' if r > 0.85 else 'TITLE-MISMATCH', f'{doi} [{src}] sim={r:.2f} :: {title}'


with cf.ThreadPoolExecutor(8) as ex:
    res = sorted(ex.map(check, entries))
cited = set()
try:
    for m in re.findall(r'\\citation\{([^}]*)\}', open('main.aux', encoding='utf8', errors='replace').read()):
        cited |= set(m.split(','))
except FileNotFoundError:
    pass
keys = {k for _, k, _ in entries}
lines = [f'{s:15s} {k:16s} {d}' for k, s, d in res]
lines += [f'UNCITED         {k}' for k in sorted(keys - cited) if cited]
lines += [f'MISSING-IN-BIB  {k}' for k in sorted(cited - keys)]
summary = {s: sum(r[1] == s for r in res) for s in ('PASS', 'NO-DOI', 'FAIL', 'TITLE-MISMATCH')}
lines.append(f'SUMMARY {summary} entries={len(res)} cited={len(cited)}')
open(sys.argv[2], 'w', encoding='utf8').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
