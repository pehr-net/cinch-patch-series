#!/bin/bash
# The refusal corpus, run inside the kit's build sandbox (`run.py --sh`). Each case is a
# standalone entry whose first line states what Stage 3 must do with it, in the corpus
# runner's form upstream (seed/tests/cinch_corpus.rs):
#   -- expect: refuse "needle" ...   the build fails and its output holds every needle
#   -- expect: check                 the build succeeds
#   -- expect: run N                 the build succeeds and the program exits N
# A case that holds only once a series item is in the build says so on a line of its own,
# `-- needs: 0057`; a case under the series' tests/NNNN/ needs NNNN. A case that waits on a
# problem no item fixes yet names its friction entry, `-- needs: friction-75`, which no build
# carries until a patch replaces it. CINCH_SERIES_ITEMS names the items the Stage 3 was built
# with (space separated; unset means every numbered item, never a friction entry). A case
# whose items are all built must hold; one that needs an item not built is run and reported
# as awaiting it, and never fails the run.
# Usage: run-refuse.sh STAGE3 DIR...  Prints one line a case and a tally; exits 1 when a case
# that must hold does not. The build log of a failing case follows its line.
stage=$1; shift
store=$PORT_CACHE/store-refuse
mkdir -p "$store"
pass=0 fail=0 wait=0
built() { local k; [[ $1 == friction-* ]] && return 1; [ -z "${CINCH_SERIES_ITEMS+x}" ] && return 0; for k in $CINCH_SERIES_ITEMS; do [ "$k" = "$1" ] && return 0; done; return 1; }
while IFS= read -r entry; do
  line=$(grep -m1 '^-- expect:' "$entry") || continue
  spec=${line#-- expect: }
  kind=${spec%% *}
  needs=$(grep -m1 '^-- needs:' "$entry" | sed 's/^-- needs://')
  [[ $entry =~ tests/([0-9]{4})/ ]] && needs="$needs ${BASH_REMATCH[1]}"
  missing=""
  for k in $needs; do built "$k" || missing="$missing $k"; done
  name=$(basename "$entry" .cinch)
  out=$PORT_CACHE/refuse/$(basename "$(dirname "$entry")")-$name
  rm -rf "$out"; mkdir -p "$out"
  CINCH_SHARED_CACHE=$store timeout 300 "$CINCH_PROJECT" --stage "$stage" --root "$(dirname "$entry")" --out "$out" "$entry" > "$out/build.txt" 2>&1
  code=$?
  ok=1 why=""
  case $kind in
    refuse)
      if [ $code -eq 0 ]; then ok=0 why="compiled"; else
        rest=${spec#refuse}
        while [[ $rest =~ \"(([^\"\\]|\\.)*)\" ]]; do
          needle=${BASH_REMATCH[1]//\\\"/\"}
          grep -qF -- "$needle" "$out/build.txt" || { ok=0; why="refused without: $needle"; }
          rest=${rest#*"${BASH_REMATCH[0]}"}
        done
      fi ;;
    check) [ $code -eq 0 ] || { ok=0; why="refused"; } ;;
    run)
      want=${spec#run }
      if [ $code -ne 0 ]; then ok=0 why="refused"; else
        timeout 60 "$out/$name" > "$out/run.txt" 2>&1; got=$?
        [ "$got" = "$want" ] || { ok=0; why="exit $got, wanted $want"; }
      fi ;;
    *) ok=0 why="unknown expectation: $kind" ;;
  esac
  rel=${entry#./}
  if [ $ok = 1 ]; then pass=$((pass+1)); echo "ok    $rel"
  elif [ -n "$missing" ]; then wait=$((wait+1)); echo "await $rel: $why, needs$missing"
  else fail=$((fail+1)); echo "FAIL  $rel: $why"; grep -v '^entry' "$out/build.txt" | tail -4 | sed 's/^/      /'; fi
done < <(find "$@" -name '*.cinch' | sort)
echo "refusal corpus: $pass as stated, $wait awaiting an item not built, $fail not"
[ $fail = 0 ]
