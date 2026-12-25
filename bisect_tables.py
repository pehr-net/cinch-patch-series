"""Fill in bisect.md's tables: where two wrong answers enter upstream's main.

    python3 bisect_tables.py CLONE      # CLONE: a clone of iand675/cinch that has the head named in bisect.json

Rewrites the part of bisect.md between its two markers. Positions, commit times and what is "expected"
come from CLONE; tags and publish times from GitHub, through `gh` (reads only); the untagged points and
every result from bisect.json. A result there is good, bad or "won't build", the last as {"got": "won't build"}.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
BEGIN, END = '<!-- bisect_tables.py: begin -->', '<!-- bisect_tables.py: end -->'


def out(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def main():
    data = json.loads((HERE / 'bisect.json').read_text())

    def git(*args):
        return out('git', '-C', sys.argv[1], *args)

    def when(commit):
        return out('env', 'TZ=UTC', 'git', '-C', sys.argv[1], 'log', '-1', '--date=iso-strict-local', '--format=%cd',
                   commit).strip()

    head = git('rev-parse', data['head']).strip()
    line = git('rev-list', '--first-parent', '--reverse', head).split()
    at = {c: i for i, c in enumerate(line, 1)}
    merges = [at[c] for c in git('rev-list', '--first-parent', '--merges', head).split()]

    def results(commit):
        cells = []
        for fault, about in data['faults'].items():
            run = [r for r in data['runs'] if r['fault'] == fault and commit.startswith(r['commit'])]
            if not run:
                got = 'not run'
            elif run[-1]['got'] == "won't build":
                got = "won't build"
            elif run[-1]['control'] != about['control']:
                got = 'no verdict (control failed)'
            else:
                got = {about['right']: 'good', about['wrong']: 'bad'}.get(run[-1]['got'], f"no verdict ({run[-1]['got']})")
            has = subprocess.run(['git', '-C', sys.argv[1], 'grep', '-qF', about['rule'], commit, '--', '*.cinch'],
                                 check=False).returncode == 0
            cells.append(f'**{got}**' if run else f"{got}, expected {'bad' if has else 'good'}")
        return ' | '.join(cells)

    tags = []
    for row in out('gh', 'api', '--paginate', 'repos/iand675/cinch/releases?per_page=100', '--jq',
                   '.[]|[.tag_name,.published_at]|@tsv').splitlines():
        tag, published = row.split('\t')
        commit = out('gh', 'api', f'repos/iand675/cinch/commits/{tag}', '--jq', '.sha').strip()
        tags.append((at.get(commit), tag, commit, published))
    refs = {r.split('refs/tags/')[1].removesuffix('^{}')
            for r in out('git', 'ls-remote', '--tags', 'https://github.com/iand675/cinch').splitlines()}
    if refs != {t[1] for t in tags}:
        sys.exit(f'tags and releases differ: {sorted(refs ^ {t[1] for t in tags})}')
    if any(t[0] is None for t in tags):
        sys.exit("a tag is newer than bisect.json's head, or off main's line: move the head")

    columns = ' | '.join(f"[{f}](friction.md): {about['title']}" for f, about in data['faults'].items())
    rule = ' | '.join(['---'] * len(data['faults']))
    text = [f"Main's official line is `git rev-list --first-parent --reverse {head}`, read on {data['read']}: "
            f'{len(line):,} commits, {len(merges)} of them merges. A position counts from 1, the oldest.', '',
            '**Table 1. Every upstream tag.**', '',
            f'| Position | Tag | Commit | Commit time (UTC) | Published (UTC) | {columns} |', f'| --- | --- | --- | --- | --- | {rule} |']
    text += [f'| {p} | {t} | {c[:12]} | {when(c)} | {pub} | {results(c)} |' for p, t, c, pub in sorted(tags)]
    text += ['', '**Table 2. Untagged points.**', '',
             f'| Position | Commit | Commit time (UTC) | What it is | {columns} |', f'| --- | --- | --- | --- | {rule} |']
    points = sorted((at[c], c, about) for c, about in ((git('rev-parse', k).strip(), v) for k, v in data['points'].items()))
    text += [f'| {p} | {c[:12]} | {when(c)} | {about} | {results(c)} |' for p, c, about in points]
    text += ['', '**Table 3. The runs behind each good and bad.**', '',
             '| Commit | Fault | Program | It gave | Right answer | Control gave | Control should give | Date | Compiler | Library |',
             '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    text += [f"| {git('rev-parse', r['commit']).strip()[:12]} | {r['fault']} | {r['program']} | {r['got']} | {data['faults'][r['fault']]['right']} "
             f"| {r.get('control', '')} | {data['faults'][r['fault']]['control']} | {r['date']} | {r['compiler']} | {r['library']} |"
             for r in data['runs']]
    text += ['', '**Table 4. The seed compiler on the same programs.** These rows decide no good or bad above.', '',
             '| Commit | Fault | Program | It gave | Right answer | Control gave | Control should give | Date |',
             '| --- | --- | --- | --- | --- | --- | --- | --- |']
    text += [f"| {git('rev-parse', '--short=12', r['commit']).strip()} | {r['fault']} | {r['program']} | {r['got']} "
             f"| {data['faults'][r['fault']]['right']} | {r['control']} | {data['faults'][r['fault']]['control']} | {r['date']} |"
             for r in data['seed_runs']]
    text += ['', '**Bounds, from runs alone.**', '']
    for fault, about in data['faults'].items():
        valid = [(at[git('rev-parse', r['commit']).strip()], r['got']) for r in data['runs']
                 if r['fault'] == fault and r.get('control') == about['control']]
        bad = min((p for p, got in valid if got == about['wrong']), default=None)
        good = max((p for p, got in valid if got == about['right'] and (bad is None or p < bad)), default=None)
        inside = sum((good or 0) < m <= (bad or len(line)) for m in merges)
        text += [f"- **{fault}:** newest good {good or 'none'}, oldest bad {bad or 'none'}; "
                 f'{inside} merges could have brought it in.']
    page = (HERE / 'bisect.md').read_text()
    before, rest = page.split(BEGIN)
    (HERE / 'bisect.md').write_text(before + BEGIN + '\n' + '\n'.join(text) + '\n' + END + rest.split(END)[1])


if __name__ == '__main__':
    main()
