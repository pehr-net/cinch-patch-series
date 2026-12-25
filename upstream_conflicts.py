#!/usr/bin/env python3
"""Whether our patches merge with upstream's open pull requests, textually.

    upstream_conflicts.py --repo CLONE [--fetch] [--json OUT] [--only N ...] [--ours NAME ...]

Reads upstream's open pull requests (GitHub's public API, reading only) and tries each of our
patches against each of them with `git merge-tree`, in the object store of CLONE: no checkout, no
branch moves, and nothing is sent anywhere but the reads. Ours are the clone's `pr/` branches and
every patch file on any `origin/` branch of this repository, found by content; `superseded/`,
`merged/` and probe patches under `tests/` are left out.

  - alone:   main + theirs, merged with main + ours. Ours against main without theirs is tried
             first, so a patch that has only fallen behind main is `behind`, not a conflict.
  - near:    hunks of the two that merge, but stand in one function or within 20 lines. A patch
             that stands on another item applies to no base here, and is compared by file name.
  - length:  a compiler file that merges, but past the line limit upstream's layout check sets
             (tools/cinch-tooling/src/layout.rs), which refuses the merge as a conflict would.
  - stacked: main + every one of theirs in number order, then each of ours on that; and the
             CANDIDATES one after another on main, then each of theirs on those.

--fetch updates CLONE's `refs/upstream-pr/N` and `refs/upstream-main` first; without it the last
fetched ones are read. What a merge cannot say (one change making another wrong or needless) is
in reports/upstream-prs.md, written by a reader; a PR whose head differs from the one named there is
printed as `unread`. Exit 1 when one of ours conflicts with one of theirs, a pull request leaves a file too long, or one is unread.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
UPSTREAM = 'iand675/cinch'
READ = HERE / 'reports/upstream-prs.json'
CANDIDATES = '0086 0087 0002 0056 0080 0081 0057 0071 0075 0076 0083 0052 0063 0064 0066 0074 0078'.split()
# Where a patch may have been written: tried in turn until it applies.
BASES = ('refs/upstream-main', 'c8348fcceca7542d7bf435b3796616570c99f12e',
         'dd48b48474aad47897522d8d913bd199ddaefb62', 'e5cec2255531')
LEFT_OUT = ('superseded/', 'merged/', 'tests/')
AS_US = {f'GIT_{who}_{what}': value for who in ('AUTHOR', 'COMMITTER')
         for what, value in (('NAME', 'merge trial'), ('EMAIL', 'trial@invalid'), ('DATE', '2000-01-01T00:00:00Z'))}
NEAR = 20
DEFINITION = {'.rs': re.compile(r'\s*(?:pub(?:\([^)]*\))? )?(?:const )?(?:unsafe )?(?:extern "C" )?fn (\w+)'),
              '.cinch': re.compile(r'([a-z][\w-]*)(?=[ :])(?!.* hiding|.* as )')}


class Repo:
    def __init__(self, path):
        self.path, self.files = path, {}

    def run(self, *args, env=None, data=None, ok=(0,)):
        r = subprocess.run(['git', '-C', str(self.path), *args], input=data, capture_output=True,
                           env={**os.environ, **AS_US, **(env or {})})
        if ok is not None and r.returncode not in ok:
            raise SystemExit(f'git {" ".join(args)}: {r.stderr.decode(errors="replace").strip()}')
        return r

    def out(self, *args, **kw):
        return self.run(*args, **kw).stdout.decode(errors='replace').strip()

    def merge(self, a, b):
        """A commit merging `a` and `b`, or the paths that conflict."""
        r = self.run('merge-tree', '--write-tree', '--name-only', '--no-messages', a, b, ok=(0, 1))
        tree, *paths = r.stdout.decode().split('\n')
        if r.returncode:
            return None, sorted({p for p in paths if p})
        return self.out('commit-tree', tree, '-p', a, '-p', b, '-m', 'trial'), []

    def too_long(self, commit):
        """{file: 'lines of limit'} of the compiler files past the length upstream's layout check allows."""
        rules = self.out('show', f'{commit}:tools/cinch-tooling/src/layout.rs')
        usual = int(re.search(r'DEFAULT_MODULE_MAX_LOC:usize=(\d+)', rules)[1])
        special = {name: int(most) for name, most in re.findall(r'\("(cinch/[\w/-]+)",(\d+)\)', rules)}
        over = {}
        for line in self.out('grep', '-c', '', commit, '--', 'compiler/cinch', 'compiler/selfhost').splitlines():
            _, path, count = line.split(':')
            most = special.get(path.removeprefix('compiler/').removesuffix('.cinch'), usual)
            if path.endswith('.cinch') and int(count) > most:
                over[path] = f'{count} of {most}'
        return over

    def hunks(self, base, tip):
        """{path: [(first line, last line, function)]} of `tip`'s change, in the lines of `base`."""
        found = {}
        for path, start, end in changed_lines(self.out('diff', '-U0', '--no-renames', base, tip)):
            found.setdefault(path, []).append((start, end, self.definition(base, path, start)))
        return found

    def definition(self, commit, path, line):
        """The function `line` of `path` stands in, by its name; '' where there is none to name."""
        begins = DEFINITION.get(pathlib.PurePath(path).suffix)
        if not begins:
            return ''
        if (commit, path) not in self.files:
            self.files[commit, path] = self.out('show', f'{commit}:{path}').splitlines()
        for text in reversed(self.files[commit, path][:line]):
            if m := begins.match(text):
                return m[1]
        return ''


def changed_lines(diff):
    """(path, first line, last line) of each hunk of `diff`, in the lines it changes."""
    path = None
    for line in diff.splitlines():
        if line.startswith('--- '):
            path = line[6:].split('\t')[0] if line.startswith('--- a/') else None
        elif path and (m := re.match(r'@@ -(\d+)(?:,(\d+))? \+\S+ @@', line)):
            yield path, int(m[1]), int(m[1]) + max(int(m[2] or 1), 1) - 1


def pull_requests():
    with urllib.request.urlopen(f'https://api.github.com/repos/{UPSTREAM}/pulls?state=open&per_page=100') as r:
        return sorted(json.load(r), key=lambda p: p['number'])


def commit_of(repo, blob):
    """A commit of the patch `blob` on the first base it applies to, and that base."""
    for base in BASES:
        with tempfile.TemporaryDirectory() as d:
            env = {'GIT_INDEX_FILE': f'{d}/index'}
            repo.run('read-tree', base, env=env)
            if repo.run('apply', '--cached', '--whitespace=nowarn', '-', env=env, data=blob, ok=None).returncode == 0:
                tree = repo.out('write-tree', env=env)
                return repo.out('commit-tree', tree, '-p', base, '-m', 'a patch file'), base
    return None, None


def ours(repo, only):
    """[{name, commit, from}]: the pr/ branches, then the patch files, each content once."""
    found = [{'name': name.removeprefix('refs/heads/'), 'commit': commit, 'from': 'branch'} for commit, name in
             (line.split() for line in repo.out('for-each-ref', '--format=%(objectname) %(refname)', 'refs/heads/pr').splitlines())]
    series, blobs = Repo(HERE), {}
    refs = sorted(series.out('for-each-ref', '--format=%(refname:lstrip=2)', 'refs/remotes/origin').split(), key=lambda r: (r != 'origin/main', r))
    for ref in refs:
        for line in series.out('ls-tree', '-r', ref).splitlines():
            meta, path = line.split('\t')
            if path.endswith('.patch') and not path.startswith(LEFT_OUT):
                blobs.setdefault(meta.split()[2], (path, ref))
    kept = [(blob, path, ref) for blob, (path, ref) in blobs.items() if not only or number(path) in only]
    found = [o for o in found if not only or number(o['name']) in only]

    def one(item):
        blob, path, ref = item
        text = series.run('cat-file', 'blob', blob).stdout
        commit, base = commit_of(repo, text)
        files = sorted({f for f, *_ in changed_lines(text.decode(errors='replace'))})
        return {'name': path.removesuffix('.patch'), 'commit': commit, 'from': ref, 'base': base, 'files': files}

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        found += pool.map(one, kept)
    return sorted(found, key=lambda o: (number(o['name']) not in CANDIDATES, o['name']))


def number(name):
    m = re.search(r'(?:^|/)(d?\d{4})', name)
    return ('d' + m[1] if name.startswith('docs/') else m[1]) if m else name


def near(a, b):
    """The hunks of `a` and `b` in one function or within NEAR lines, as `path:line (function)`."""
    said = []
    for path in sorted(a.keys() & b.keys()):
        for s, e, f in a[path]:
            if any((f and f == g) or (s <= y + NEAR and x <= e + NEAR) for x, y, g in b[path]):
                said.append(f'{path}:{s}' + (f' ({f[:60]})' if f else ''))
    return said


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repo', required=True, type=pathlib.Path, help='a clone of cinch with our pr/ branches (writes objects, moves no branch)')
    ap.add_argument('--fetch', action='store_true', help='fetch the open pull requests and main first (writes refs/upstream-*)')
    ap.add_argument('--json', type=pathlib.Path, help='write every result there')
    ap.add_argument('--only', nargs='*', type=int, metavar='N', help='only these pull requests')
    ap.add_argument('--ours', nargs='*', metavar='NNNN', help='only these of our items')
    args = ap.parse_args()
    repo = Repo(args.repo.expanduser())
    prs = pull_requests()
    if args.fetch:
        repo.run('fetch', '-q', '--no-tags', f'https://github.com/{UPSTREAM}.git', '+refs/heads/main:refs/upstream-main',
                 *(f'+refs/pull/{p["number"]}/head:refs/upstream-pr/{p["number"]}' for p in prs))
    top = repo.out('rev-parse', 'refs/upstream-main')
    prs = [p for p in prs if not args.only or p['number'] in args.only]
    heads = {p['number']: repo.out('rev-parse', f'refs/upstream-pr/{p["number"]}') for p in prs}
    for p in prs:
        if heads[p['number']] != p['head']['sha']:
            raise SystemExit(f'#{p["number"]}: fetched {heads[p["number"]][:9]}, now {p["head"]["sha"][:9]}: run with --fetch')
    items = ours(repo, set(args.ours or ()))
    # A pull request of ours is compared as theirs, but not with its own item. It may carry a
    # maintainer's commits on top of ours, so a branch of ours within it counts.
    def within(o, head):
        def holds(tip):
            return repo.run('merge-base', '--is-ancestor', o['commit'], tip, ok=(0, 1)).returncode == 0
        return o['from'] == 'branch' and holds(head) and not holds(top)

    posted = {n: {number(o['name']) for o in items if within(o, h)} for n, h in heads.items()}

    def on_main(commit):
        merged, paths = repo.merge(top, commit)
        base = repo.out('merge-base', top, commit)
        return {'merged': merged, 'behind': paths, 'too_long': repo.too_long(merged) if merged else {}, 'hunks': repo.hunks(top, merged) if merged else repo.hunks(base, commit)}

    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        theirs = dict(zip(heads, pool.map(on_main, heads.values())))
        for o, m in zip(items, pool.map(lambda o: on_main(o['commit']) if o['commit'] else None, items)):
            o['on_main'] = m

        def pair(job):
            o, n = job
            mine, other = o['on_main'], theirs[n]
            if not mine:   # it stands on another item: only its files can be compared
                shared = sorted(set(o['files']) & other['hunks'].keys())
                return {'state': 'same file' if shared else 'clear', 'paths': shared, 'by': 'file names only'}
            if number(o['name']) in posted[n]:
                return {'state': 'itself'}
            if not other['merged']:
                return {'state': 'theirs is behind main', 'paths': other['behind']}
            if mine['merged']:
                both, paths = repo.merge(other['merged'], mine['merged'])
            else:   # behind main already: only what theirs adds counts
                both, paths = repo.merge(other['merged'], o['commit'])
                paths = sorted(set(paths) - set(mine['behind']))
            close = near(mine['hunks'], other['hunks'])
            shared = sorted(mine['hunks'].keys() & other['hunks'].keys())
            long = {f: n for f, n in repo.too_long(both).items() if f in shared and f not in other['too_long']} if both and shared else {}
            return {'state': 'conflict' if paths else 'too long' if long else 'near' if close else 'same file' if shared else 'clear',
                    'paths': paths or [f'{f} ({n} lines)' for f, n in long.items()] or shared, **({'near': close} if close else {})}

        jobs = [(o, n) for o in items for n in heads]
        for (o, n), result in zip(jobs, pool.map(pair, jobs)):
            o.setdefault('with', {})[str(n)] = result

    # Stacked: all of theirs, then each of ours; our candidates, then each of theirs.
    stack, stopped = top, {}
    for n in heads:
        if posted[n]:
            continue
        merged, paths = repo.merge(stack, heads[n])
        stack = merged or stack
        if paths:
            stopped[f'#{n}'] = paths
    for o in items:
        if o['commit'] and o['on_main']['merged']:
            _, o['on_all_theirs'] = repo.merge(stack, o['on_main']['merged'])
    pile, order, refused = top, [], {}
    for k in [c for c in CANDIDATES if not args.ours or c in args.ours]:
        # The branch named for the item, or its newest suffix, before any patch file.
        named = [o for o in items if number(o['name']) == k and o['on_main'] and o['on_main']['merged']]
        named.sort(key=lambda o: (o['name'] == f'pr/{k}', o['from'] == 'branch', o['name']), reverse=True)
        if k == '0056':
            named.sort(key=lambda o: re.fullmatch(r'pr/0056-v\d+', o['name']) is not None, reverse=True)
        if not named:
            refused[k] = ['no form of it merges with main']
            continue
        merged, paths = repo.merge(pile, named[0]['commit'])
        if paths:
            refused[named[0]['name']] = paths
        else:
            pile = merged
            order.append(named[0]['name'])
    on_ours = {f'#{n}': repo.merge(pile, h)[1] for n, h in heads.items()}

    read = {p['number']: p['head'] for p in json.loads(READ.read_text())['pull_requests']} if READ.exists() else {}
    unread = [n for n in heads if read.get(n) != heads[n]]
    print(f'upstream main {top[:9]}, {len(heads)} open pull requests, {len(items)} forms of ours\n')
    for p in prs:
        n = p['number']
        print(f'#{n} {heads[n][:9]} {p["updated_at"][:10]} {p["user"]["login"]}{" (draft)" if p["draft"] else ""}{" (ours)" if posted[n] else ""}: {p["title"]}'
              + (' [unread]' if n in unread else ''))
        for f, lines in theirs[n]['too_long'].items():
            print(f'    TOO LONG on main: {f}: {lines} lines')
        for state in ('conflict', 'too long', 'near', 'same file'):
            said = {}
            for o in items:
                r = (o.get('with') or {}).get(str(n))
                if r and r['state'] == state:
                    said.setdefault(', '.join(r['paths'] if state in ('conflict', 'too long') else r.get('near') or r['paths'])[:300], []).append(o['name'])
            for where, names in said.items():
                print(f'    {state}: {where}: ' + ', '.join(sorted(set(names))))
    print('\ntoo long on main by themselves:', *(f'{o["name"]} ({f}: {n})' for o in items if o['on_main'] for f, n in o['on_main']['too_long'].items()), sep='\n    ')
    print('\nbehind main:', *(f'{o["name"]} ({", ".join(o["on_main"]["behind"])})' for o in items if o['on_main'] and o['on_main']['behind']), sep='\n    ')
    print('\nstand on another item, so compared by file only:', *sorted({o['name'] for o in items if not o['commit']}), sep='\n    ')
    print('\nall of theirs together:', stopped or 'merge')
    print('ours on all of theirs, conflicts:', {o['name']: o['on_all_theirs'] for o in items if o.get('on_all_theirs')} or 'none')
    print('candidates stacked:', ' '.join(order), '\n    left out:', refused or 'none')
    print('files too long there:', repo.too_long(pile) or 'none', '| in all of theirs:', repo.too_long(stack) or 'none')
    print('theirs on that stack:', {n: p for n, p in on_ours.items() if p} or 'all merge')
    if args.json:
        for o in items:
            if o['on_main']:
                o['on_main'] = {k: o['on_main'][k] for k in ('behind', 'too_long')}
        args.json.write_text(json.dumps({
            'main': top, 'pull_requests': [{'number': p['number'], 'head': heads[p['number']], 'updated': p['updated_at'], 'author': p['user']['login'],
                                            'draft': p['draft'], 'too_long': theirs[p['number']]['too_long'], 'title': p['title']} for p in prs],
            'ours': items, 'theirs_together': stopped, 'candidates_stacked': order, 'candidates_left_out': refused, 'theirs_on_the_stack': on_ours}, indent=1) + '\n')
    conflicts = [o for o in items if any(r and r['state'] in ('conflict', 'too long') for r in (o.get('with') or {}).values())]
    return 1 if conflicts or unread or any(t['too_long'] for t in theirs.values()) else 0


if __name__ == '__main__':
    sys.exit(main())
