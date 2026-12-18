"""Check published references offline. --private also needs the lab's original files."""
import argparse
import ast
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import posixpath
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LOG = 'docs/EXPERIMENT_LOG.md'
PRIVATE = {'build', 'private', 'evidence-private'}
TABLE = re.compile(r'^\| \x60([A-Za-z0-9_./+-]+)\x60 \| \x60([a-f0-9]{64})\x60 \|$')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=ROOT, timeout=12)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def local(name):
    path = ROOT / name
    require(path.resolve(strict=True) == path and path.is_file(), 'unsafe or missing ' + name)
    return path.read_bytes()


def references(tracked):
    pages = {p: local(p).decode() for p in tracked if p.endswith('.md')}
    count = 0
    for name, text in pages.items():
        for href in re.findall(r'\]\(([^)\n]+)\)', text):
            if href.startswith(('https://', 'http://')):
                continue
            relative, _, fragment = href.partition('#')
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), relative)) if relative else name
            require(target in tracked and (ROOT / target).is_file(), name + ' broken link ' + href)
            if fragment:
                headings = re.findall(r'^#{1,6} (.+)$', pages[target], re.M)
                anchors = [re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings]
                require(fragment in anchors, name + ' broken section ' + href)
            count += 1
    require(count and LOG in pages, 'missing documents')
    return len(pages), count


def rows(text):
    entries = set()
    for line in text.splitlines():
        if not line.startswith('| \x60'):
            continue
        match = TABLE.fullmatch(line)
        require(match, 'malformed evidence row')
        name, digest = match.groups()
        require(not name.startswith('/') and all(p not in ('', '.', '..') for p in name.split('/')),
                'invalid evidence path')
        entries.add((name, digest))
    require(entries, 'empty evidence table')
    return entries


def audit(entries, tracked, private):
    counts = Counter()
    history = {}
    for name, digest in sorted(entries):
        internal = name.split('/')[0] in PRIVATE
        require(internal != (name in tracked), 'undocumented or published private input ' + name)
        if internal and not private:
            counts['private_skipped'] += 1
            continue
        if sha(local(name)) == digest:
            counts['archive' if internal else 'current'] += 1
            continue
        # Earlier scalar and pre-tracker libraries are kept byte-for-byte.
        if name in ('build/exercises/host.so', 'build/exercises/arm.so'):
            candidates = (p for rev in ('487e4b8','367f54a','116340f')
                          for p in ROOT.glob('build/trace-'+rev+'-*/'+name))
            require(any(sha(local(str(p.relative_to(ROOT)))) == digest for p in candidates),
                    'missing historical build ' + name)
            counts['rebuilt'] += 1
            continue
        require(not internal, 'private digest mismatch ' + name)
        if name not in history:
            changes = git('log', '--format=%H', '--diff-filter=AM', '--', name).decode().split()
            history[name] = {sha(git('cat-file', 'blob', rev + ':' + name)) for rev in changes}
        require(digest in history[name], 'missing Git version ' + name)
        counts['history'] += 1
    return counts


def packages(entries):
    # Read the controller's constant as data. Do not import or run deployment code.
    pins, = [ast.literal_eval(n.value) for n in ast.parse(local('tools/rollout.py')).body
             if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PINS'
                                                 for t in n.targets)]
    require(set(pins) == {'install', 'replay'}, 'package roles')
    checked = {}
    for role, (digest, release) in pins.items():
        names = sorted(p for p, d in entries if d == digest and p.endswith('/' + role + '.zip'))
        require(names, 'missing archive ' + role)
        raw = local(names[0])
        require(sha(raw) == digest, 'archive changed')
        # A new install can reuse a byte-identical replay. Audit every recorded copy.
        for duplicate in names[1:]:
            require(local(duplicate) == raw, 'different archive ' + duplicate)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            receipt = archive.read('manifest.json')
            require(sha(receipt) == release, 'manifest changed')
            info = json.loads(receipt)
            files = info['files']
            require(info['kind'] == role and sorted(archive.namelist()) == sorted([*files, 'manifest.json']),
                    'package membership')
            for filename, expected in files.items():
                require(sha(archive.read(filename)) == expected, 'package content ' + filename)
            checked[role] = len(files) + 1
    return checked


def photo_index(text):
    entries = re.findall(r'^\| \d\d:\d\d:\d\d \| [^|]+ \| (\d+) \| ([a-f0-9]{64}) \|$', text, re.M)
    # Never copy the images or emit metadata. Only compare the four original records.
    files = ('assembly.jpg', 'cn4.jpg', 'cn4-reseated.jpg', 'module.jpg')
    result = set()
    for name in files:
        data = local('evidence-private/20261217-swap/' + name)
        result.add((str(len(data)), sha(data)))
    require(len(result) == len(files) and result <= set(entries), 'photo receipts')
    return len(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private', action='store_true')
    args = parser.parse_args()
    tracked = set(git('ls-files', '-z').decode().rstrip('\0').split('\0'))
    require(not any(s.split('/')[0] in PRIVATE for s in tracked), 'private directory tracked')
    pages, links = references(tracked)
    log = local(LOG).decode()
    entries = rows(log)
    result = audit(entries, tracked, args.private)
    archives = packages(entries) if args.private else {}
    photos = photo_index(log) if args.private else 0
    print('EVIDENCE_TABLE_OK', json.dumps(dict(pages=pages, links=links, distinct=len(entries),
                                               hashes=result, packages=archives, photos=photos), sort_keys=True))


if __name__ == '__main__':
    main()
