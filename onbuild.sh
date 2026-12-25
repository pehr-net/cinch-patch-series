#!/bin/bash
# What a newly built Stage 3 does with every program whose right answer we know: a report after
# each compiler build of ours. It fails nobody's build: it exits 0 whatever the programs do.
#
#     onbuild.sh STAGE3 SET BASE RECORDS [RUNNER]
#
# STAGE3 is a ladder's build/bootstrap/stage3, SET the patch set it was built from (`plain`,
# `series`, `0057`), BASE its upstream commit, RECORDS the directory of the records, RUNNER this
# repository's commit, which the record names. Each program has a time limit of its own. Runs in the
# kit's build sandbox (CINCH_PROJECT, PORT_CACHE), as refuse/run-refuse.sh does, which runs the
# programs: the numbered folders under tests/friction, and refuse/'s own. CINCH_SERIES_ITEMS names
# the items in the compiler, as there (empty for plain upstream).
#
# It writes RECORDS/SET/BASE.txt: a line saying what ran and when, then one line a program: `ok` or
# `not`, its path, a hash of its text.
# Against the newest other record of SET it prints
#   NOW HOLDS     a fault we know is gone: where upstream repaired it, our patch may go;
#   NO LONGER     a program that did what it states and now does not: a regression.
# Only programs with the same text in both are compared. A run in which nothing held says more
# about the run than about the compiler, so it is reported and not recorded.
#
# The records are kept: about 10 KB a compiler, and what they are for is comparing over time.
set -u
stage=$1 set=$2 base=$3 records=$4/$2 runner=${5:-unknown}
here=$(cd "$(dirname "$0")" && pwd)
cd "$here" || exit 0
mkdir -p "$records" || exit 0
new=$records/.$base.$$ log=$records/$base.log
trap 'rm -f "$new" "$new.2"' EXIT
bash "${ONBUILD_RUNNER:-refuse/run-refuse.sh}" "$stage" tests/friction/[0-9]* refuse/[a-z]*/ > "$log" 2>&1
while read -r state path _; do
  case $state in ok) ;; await | FAIL) state=not path=${path%:} ;; *) continue ;; esac
  [ ! -f "$path" ] || echo "$state $path $(sha256sum "$path" | cut -c1-12)"
done < "$log" | sort -k2 > "$new"
held=$(grep -c '^ok ' "$new")
echo "programs on $set at ${base:0:9}: $held of $(wc -l < "$new") do what they state"
[ "$held" != 0 ] || { echo "none held, so this run is not recorded; its last lines:"; tail -n 5 "$log"; exit 0; }
last=$(find "$records" -maxdepth 1 -name '*.txt' ! -name "$base.txt" -printf '%T@ %p\n' | sort -rn | sed -n '1s/^[^ ]* //p')
if [ -z "$last" ]; then echo "the first record of $set here, so nothing to compare with"
else
  old=$(basename "$last" .txt)
  changed=$(join -1 2 -2 2 -o 0,1.1,2.1,1.3,2.3 <(grep -v '^#' "$last") "$new" | awk '$4 == $5 && $2 != $3 {
    print ($3 == "ok" ? "NOW HOLDS  " : "NO LONGER  ") $1 }' | sort)
  echo "since ${old:0:9}: $([ -n "$changed" ] && echo "$(echo "$changed" | grep -c '^NOW') now hold, $(echo "$changed" | grep -c '^NO ') no longer do" || echo "no change")"
  [ -z "$changed" ] || echo "$changed"
fi
{ echo "# compiler $base, set $set, items ${CINCH_SERIES_ITEMS:-none}, runner $runner, $(date '+%Y-%m-%d %H:%M %Z')"; cat "$new"; } > "$new.2" && mv "$new.2" "$records/$base.txt"
exit 0
