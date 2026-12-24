#!/bin/bash
# The refusal corpus, run inside the kit's build sandbox (`run.py --sh`). Each case is a
# standalone entry whose first line states what Stage 3 must do with it, in the corpus
# runner's form upstream (seed/tests/cinch_corpus.rs):
#   -- expect: refuse "needle" ...   the build fails and its output holds every needle
#   -- expect: check                 the build succeeds
#   -- expect: run N                 the build succeeds and the program exits N
# Usage: run-refuse.sh STAGE3 DIR...  Prints one line a case and a tally; exits 1 on any
# case that does not do what it states. The build log of a failing case follows its line.
stage=$1; shift
store=$PORT_CACHE/store-refuse
mkdir -p "$store"
pass=0 fail=0
while IFS= read -r entry; do
  line=$(grep -m1 '^-- expect:' "$entry") || continue
  spec=${line#-- expect: }
  kind=${spec%% *}
  name=$(basename "$entry" .cinch)
  out=$PORT_CACHE/refuse/$(basename "$(dirname "$entry")")-$name
  rm -rf "$out"; mkdir -p "$out"
  CINCH_SHARED_CACHE=$store "$CINCH_PROJECT" --stage "$stage" --root "$(dirname "$entry")" --out "$out" "$entry" > "$out/build.txt" 2>&1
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
        "$out/$name" > "$out/run.txt" 2>&1; got=$?
        [ "$got" = "$want" ] || { ok=0; why="exit $got, wanted $want"; }
      fi ;;
    *) ok=0 why="unknown expectation: $kind" ;;
  esac
  rel=${entry#./}
  if [ $ok = 1 ]; then pass=$((pass+1)); echo "ok    $rel"
  else fail=$((fail+1)); echo "FAIL  $rel: $why"; grep -v '^entry' "$out/build.txt" | tail -4 | sed 's/^/      /'; fi
done < <(find "$@" -name '*.cinch' | sort)
echo "refusal corpus: $pass as stated, $fail not"
[ $fail = 0 ]
