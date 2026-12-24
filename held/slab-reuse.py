#!/usr/bin/env python3
"""Instructions per object, allocation plus release, under five allocator and reuse designs
for Stage 3 programs, and the memory a carton costs. A model, not a measurement: every input
is in COST below, marked as measured (callgrind on cincha, with its source) or estimated
(read from seed/runtime at e5cec2255, x86-64). Replace an estimate with a measurement by
editing its row; nothing else in the file holds a number.

    python3 held/slab-reuse.py            the cost table and the memory table
    python3 held/slab-reuse.py --json     the same, as JSON

The designs:
  a. today:   the provider pinned at 00f57ec7a; every free goes through dispose and free_in.
  b. 0050:    the provider at e5cec2255; a shaped block frees through dispose_fast.
  c. carton:  b with the small heap's page replaced by an aligned carton of at most 64 cells,
              a bitmap for free cells, one header per carton.
  d. reuse:   b, with Perceus reset/reuse firing on the share of cells a shape allows.
  e. both:    c and d together.
"""

import json
import sys

# Instructions. (low, high) where the source leaves a range; the table uses the middle.
COST = {
    # Measured: relgraph-probe.md, callgrind, 00f57ec7a, --opt 2.
    'alloc':          ((21, 21),  'measured', 'alloc.ctor.8, Heap::alloc pop plus four Tally adds and charge'),
    'free_today':     ((85, 90),  'measured', 'dispose: drop_box_payload about 15, free_in about 70'),
    'release_call':   ((3, 5),    'measured', 'cinch_drop_slow and rc::release per release call; not in the table, it counts once per dropped root'),
    'walk':           ((95, 105), 'measured', 'release_graph per freed block: visit, slot, header, count, leaf test'),
    # Estimated from seed/runtime/src at e5cec2255.
    'free_0050':      ((25, 40),  'estimated', 'dispose_fast: shape tests, owns, count_freed, discharge, free_local push'),
    'free_carton':    ((20, 30),  'estimated', 'round down, owner compare, cell index, bitmap clear, count, same accounting'),
    'alloc_carton':   ((22, 28),  'estimated', 'bitmap find-first-set and set in place of the free-list pop'),
    'carton_refill':  ((60, 120), 'estimated', 'slow path to the next carton with room, once per carton of allocations'),
    'reuse_hit':      ((5, 8),    'estimated', 'rc.unique test and branch, header restamp; no alloc, no free, no visit'),
    'reuse_test':     ((3, 4),    'estimated', 'the rc.unique test alone, paid on a miss before the normal path'),
    'walk_leaf':      ((30, 45),  'estimated', 'a leaf child disposed inline by its parent visit, no park or resume'),
}

# The shapes the ports make. Per object: the share that are leaves of the release walk (freed
# inline by the parent's visit), the share a Perceus rebuild can take in place (a case that
# takes a unique cell apart followed by an allocation of the same size), and of those the
# share whose rc.unique test a unique type declaration (data %1, %aff) already removes.
SHAPES = {
    'list built and dropped whole': {'leaf': 0.0,  'reusable': 0.0, 'static': 0.0,
        'note': 'relgraph a1 to a3; nothing is rebuilt, so reuse has nothing to take'},
    'list mapped, input unique':    {'leaf': 0.0,  'reusable': 1.0, 'static': 0.0,
        'note': 'each input cell becomes an output cell of the same size'},
    'tree built and dropped':       {'leaf': 0.6,  'reusable': 0.0, 'static': 0.0,
        'note': 'relgraph a4, an Order of 64 items of 4 hits: most blocks are leaves'},
    'tree path-copied update':      {'leaf': 0.0,  'reusable': 0.9, 'static': 0.0,
        'note': 'a persistent map insert: the path is rebuilt; shared subtrees are not'},
    'step records, threaded':       {'leaf': 0.5,  'reusable': 0.8, 'static': 0.5,
        'note': 'the flatbuffers verifier: VState, Found, Result made and consumed each step'},
    'long-lived among short-lived': {'leaf': 0.3,  'reusable': 0.2, 'static': 0.0,
        'note': 'a long-lived table read by short-lived temporaries; the table costs nothing per step'},
}

CARTON_CELLS = 48  # cells per carton for the refill amortisation (40 to 64 by class, below)


def mid(name):
    lo, hi = COST[name][0]
    return (lo + hi) / 2


def release(shape, free):
    """Walk plus free for one dying, non-reused object."""
    leaf = shape['leaf']
    return leaf * mid('walk_leaf') + (1 - leaf) * mid('walk') + free


def per_object(design, shape):
    alloc = mid('alloc')
    free = mid('free_today') if design == 'a' else mid('free_0050')
    if design in ('c', 'e'):
        alloc = mid('alloc_carton') + mid('carton_refill') / CARTON_CELLS
        free = mid('free_carton')
    plain = alloc + release(shape, free)
    if design in ('a', 'b', 'c'):
        return plain
    r, s = shape['reusable'], shape['static']
    # A reused cell pays the hit; a statically unique one skips the test inside the hit.
    hit = mid('reuse_hit') - s * mid('reuse_test')
    return r * hit + (1 - r) * plain


def cost_table():
    rows = []
    for name, shape in SHAPES.items():
        row = {'shape': name, 'note': shape['note']}
        for d in 'abcde':
            row[d] = round(per_object(d, shape))
        rows.append(row)
    return rows


# Memory. A carton is a power of two bytes so a free finds it by rounding down; it holds a
# header and at most 64 cells (one bitmap word). Object sizes are a header word plus payload
# words: most Stage 3 blocks in the ports are 16 to 32 bytes.
HEADER = 32          # owner heap 8, bitmap 8, class, count and state 8, list link 8
PAGE, PAGE_HEADER = 65536, 128  # today's small-heap page


def memory_table():
    """Per object size: each power-of-two carton filled with as many cells as fit, at most 64,
    and today's page. Overhead is the header and the unfilled tail; pinned is what one live
    cell keeps from being given to another class."""
    rows = []
    for size in (16, 24, 32):
        for c in (256, 512, 1024, 2048, 4096):
            cells = min(64, (c - HEADER) // size)
            rows.append({
                'size': size, 'carton': c, 'cells': cells,
                'overhead': round((c - cells * size) / c * 100, 1),
                'pinned_by_one': c - size, 'refill_every': cells,
            })
        cells = (PAGE - PAGE_HEADER) // size
        rows.append({
            'size': size, 'carton': PAGE, 'cells': cells,
            'overhead': round((PAGE - cells * size) / PAGE * 100, 1),
            'pinned_by_one': PAGE - size, 'refill_every': cells, 'today': True,
        })
    return rows


def main():
    costs, mem = cost_table(), memory_table()
    if '--json' in sys.argv:
        print(json.dumps({'cost': COST, 'costs': costs, 'memory': mem}, indent=1))
        return
    print('instructions per object, allocation plus release')
    print(f"{'shape':32} {'a today':>8} {'b 0050':>7} {'c carton':>9} {'d reuse':>8} {'e both':>7}")
    for r in costs:
        print(f"{r['shape']:32} {r['a']:8} {r['b']:7} {r['c']:9} {r['d']:8} {r['e']:7}")
    print()
    print("memory per size class: power-of-two cartons filled to at most 64 cells, and the 64 KiB page of today")
    print(f"{'bytes':>5} {'carton':>6} {'cells':>5} {'overhead %':>10} {'one pins':>8}")
    for m in mem:
        tag = '  today' if m.get('today') else ''
        print(f"{m['size']:5} {m['carton']:6} {m['cells']:5} {m['overhead']:10} {m['pinned_by_one']:8}{tag}")

if __name__ == '__main__':
    main()
