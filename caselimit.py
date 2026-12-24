"""Ends a test program that runs far past any corpus case, so one that never ends counts as a
failing case instead of holding its check: `python3 caselimit.py REPORT [--limit SECONDS]`, run
beside a check's gates (pr.py). Upstream's corpus runner sets no limit of its own.

It looks at the programs of its own unit alone, those the corpus runner built, which it always
names `program`; a compiler, however slow, is left alone. Each one it ends gets a line in REPORT:

    HUNG bool_short_circuit/general_thunk_elimination.cinch: ended after 612 s, 598 s of CPU

the case found by the source the runner put beside the program. It ends with the check."""
import argparse
import os
import re
import signal
import sys
import time
from pathlib import Path

LIMIT = 600   # seconds; the slowest corpus program takes a few on a loaded machine
EVERY = 15


def unit_pids(proc=Path('/proc'), cgroups=Path('/sys/fs/cgroup')):
    """The processes of this process's own control group: its check's, and no other's."""
    group = (proc / 'self/cgroup').read_text().strip().rsplit('::', 1)[-1].lstrip('/')
    return [int(p) for p in (cgroups / group / 'cgroup.procs').read_text().split()]


def times(stat, uptime, tick):
    """(age, CPU) in seconds from a /proc/PID/stat line, whose second field may hold spaces."""
    f = stat.rsplit(') ', 1)[1].split()
    return uptime - int(f[19]) / tick, (int(f[11]) + int(f[12])) / tick


def text_of(path):
    """A case's text as both it and the runner's copy hold it: the copy opens with a `-- source:` line
    and ends in blank ones."""
    return re.sub(rb'\A(-- source:[^\n]*\n)+', b'', path.read_bytes()).strip()


def case_of(program):
    """The corpus case whose source stands beside `program`, as SUITE/CASE.cinch, else its path."""
    try:
        source = text_of(program.parent / 'Main.cinch')
    except OSError:
        return str(program)
    for top in program.parents:
        corpus = top / 'seed/tests/cinch'
        if corpus.is_dir():
            return next((str(c.relative_to(corpus)) for c in sorted(corpus.rglob('*.cinch'))
                         if text_of(c) == source), str(program))
    return str(program)


def sweep(limit, report, pids, end=os.kill, proc=Path('/proc')):
    """Ends each `program` among `pids` older than `limit`, a line in `report` for each."""
    uptime = float((proc / 'uptime').read_text().split()[0])
    for pid in pids:
        try:
            program = Path((proc / str(pid) / 'exe').readlink())
            age, cpu = times((proc / str(pid) / 'stat').read_text(), uptime, os.sysconf('SC_CLK_TCK'))
        except (OSError, IndexError):
            continue   # ended meanwhile
        if program.name != 'program' or age < limit:
            continue
        line = f'HUNG {case_of(program)}: ended after {age:.0f} s, {cpu:.0f} s of CPU'
        try:
            end(pid, signal.SIGKILL)
        except ProcessLookupError:
            continue
        with open(report, 'a') as out:
            out.write(line + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('report')
    ap.add_argument('--limit', type=float, default=LIMIT, metavar='SECONDS')
    args = ap.parse_args()
    check = os.getppid()
    while os.getppid() == check:
        sweep(args.limit, args.report, unit_pids())
        time.sleep(EVERY)


if __name__ == '__main__':
    sys.exit(main())
