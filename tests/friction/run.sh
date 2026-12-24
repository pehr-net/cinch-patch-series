#!/bin/bash
# The friction log's reproducers, run with one Stage 3: the corpus cases under NN/ (with the
# refusal corpus' runner), the scripted checks (cli/, pkg/), and the measured pairs.
# Each corpus case states what its entry ASKS FOR, so on a Stage 3 where the entry is open
# the case fails, and a case that passes marks an entry to recheck as fixed.
# Usage: run.sh STAGE3 [SEED]   STAGE3: a ladder's build/bootstrap/stage3; SEED: the seed's
# `cinch`, for entry 69. Runs in the kit's build sandbox (CINCH_PROJECT, PORT_CACHE).
stage=$1 seed=$2
here=$(cd "$(dirname "$0")" && pwd)
echo "== corpus cases"
bash "$here/../../refuse/run-refuse.sh" "$stage" "$here"/[0-9]* "$here/../../refuse/fixed_array" "$here/../../refuse/foreign_contract"
echo "== command line and built files"
bash "$here/cli/check.sh" "$stage"
echo "== package manager"
bash "$here/pkg/check.sh" "$stage/cinch" "$seed"
echo "== measured pairs (instructions, callgrind, --opt 2)"
M=$PORT_CACHE/friction-measure; rm -rf "$M"; mkdir -p "$M"
for pair in 41:direct:let_bound 43:imported:local 55:array_list:list 56:pair:cell 94:store:load; do
  IFS=: read -r n slow fast <<< "$pair"
  line="$n"
  for p in $slow $fast; do
    if CINCH_SHARED_CACHE=$M/store "$CINCH_PROJECT" --stage "$stage" --root "$here/$n" --out "$M/$n" --opt 2 "$here/$n/$p.cinch" > "$M/$n-$p.build" 2>&1; then
      ir=$(valgrind --tool=callgrind --callgrind-out-file="$M/$n-$p.cg" "$M/$n/$p" 2>&1 | sed -n 's/.*Collected : *//p')
      line="$line $p=${ir:-?}"
    else line="$line $p=refused($(tail -1 "$M/$n-$p.build" | cut -c1-80))"; fi
  done
  echo "$line"
done
