#!/bin/bash
# Friction entries shown through Stage 3's own command line or its built files rather than a
# corpus case (10, 11, 27, 28, 30). One line an entry: `open` when it reproduces, `fixed` when
# what the entry asks for happens, `unclear` with what stopped it.
# Usage: check.sh STAGE3   STAGE3: a ladder's build/bootstrap/stage3 directory. Needs
# CINCH_PROJECT (cinch-bindings' driver) for 11 and 30; runs in a fresh directory under
# $PORT_CACHE (or the current directory).
stage=$1
cinch=$stage/cinch
here=$(cd "$(dirname "$0")" && pwd)
W=${PORT_CACHE:-$PWD}/friction-cli; rm -rf "$W"; mkdir -p "$W"; cd "$W" || exit 2
say() { printf '%-3s %-7s %s\n' "$1" "$2" "$3"; }
# The runtime archive Stage 3's build links, as base-objects.json names it. Stage 3's build
# writes its refusal to PREFIX.ll.diagnostics, not to its output.
runtime=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["runtime_archive"])' "$stage/base-objects.json" 2>/dev/null)

# 10: the installed compiler builds a program whose entry imports a module beside it.
mkdir -p t10
printf 'import data/core\n\nexport seven\n\nseven: Int\nseven = 7\n' > t10/lib.cinch
printf 'import data/core\nimport lib\n\nmain: Int\nmain = seven\n' > t10/main.cinch
out=$(cd t10 && "$cinch" --interfaces "$stage/base.cpk" --objects "$stage/base-objects.json" build "$runtime" prog ./main.cinch 2>&1); code=$?
out="$out$(cat t10/prog.ll.diagnostics 2>/dev/null)"
if [ $code -eq 0 ]; then say 10 fixed "a sibling module resolved"
elif echo "$out" | grep -q "missing source module or checked interface"; then say 10 open "$(echo "$out" | grep -m1 'missing source module')"
else say 10 unclear "exit $code, runtime ${runtime:-not found}: $(echo "$out" | tail -1)"; fi

# 11: a module's object refusal names the colliding symbol. Friction 12's program is the
# collision we know; where 12 builds, it no longer shows 11.
out=$("$CINCH_PROJECT" --stage "$stage" --root "$here/../12" --out "$W/t11" "$here/../12/main.cinch" 2>&1); code=$?
if [ $code -eq 0 ]; then say 11 unclear "friction 12's program builds, so it no longer shows a collision"
elif echo "$out" | grep -q "sub-of"; then say 11 fixed "$(echo "$out" | grep -m1 'sub-of')"
elif echo "$out" | grep -q "symbols collide"; then say 11 open "$(echo "$out" | grep -m1 'symbols collide')"
else say 11 unclear "exit $code: $(echo "$out" | tail -1)"; fi

# 27: `cinch build --shared`, which reference/01 and 15 document, exists on Stage 3. Its
# `-C shared` spelling is parsed and dropped: the build still asks for `main`.
out=$(cd t10 && "$cinch" --interfaces "$stage/base.cpk" --objects "$stage/base-objects.json" build --shared "$runtime" lib ./lib.cinch 2>&1); code=$?
c=$(cd t10 && "$cinch" --interfaces "$stage/base.cpk" --objects "$stage/base-objects.json" -C shared build "$runtime" libc ./lib.cinch >/dev/null 2>&1; echo "-C shared exit $?: $(cat libc.ll.diagnostics 2>/dev/null | head -1)")
if [ $code -eq 0 ]; then say 27 fixed "build --shared accepted"
else say 27 open "build --shared exit $code: ${out:-no message}; $c"; fi

# 28: the library object carries absolute relocations in .text (R_X86_64_64).
obj=$(find "$stage/.." -path '*library-provider*' -name '*.o' -size +1M 2>/dev/null | head -1)
if [ -z "$obj" ]; then say 28 unclear "no library-provider object found"
else
  n=$(readelf -rW "$obj" 2>/dev/null | awk '/^Relocation section/ { s = (index($3, "'"'"'.rela.text") == 1) } s && /R_X86_64_64/ { c++ } END { print c + 0 }')
  if [ "$n" -gt 0 ]; then say 28 open "$n R_X86_64_64 relocations in .text of $(basename "$obj")"
  else say 28 fixed "no R_X86_64_64 in .text of $(basename "$obj")"; fi
fi

# 30: a null opaque handle from a foreign import is reported naming the import. ttyname
# returns NULL when descriptor 0 is not a terminal, as in a sandbox.
mkdir -p t30
cat > t30/null_handle.cinch <<'CINCH'
import data/core

opaque type TtyName: Type

foreign import ccall "ttyname" tty-name: I32 -> [IO] TtyName

main: [IO] Int
main = let _ = tty-name 0 in 0
CINCH
out=$("$CINCH_PROJECT" --stage "$stage" --root t30 --out t30/out t30/null_handle.cinch 2>&1); code=$?
if [ $code -ne 0 ]; then say 30 unclear "did not build: $(echo "$out" | tail -1)"
else
  run=$(t30/out/null_handle < /dev/null 2>&1); rc=$?
  if [ $rc -eq 0 ]; then say 30 unclear "ran to exit 0: ttyname did not return null here"
  elif echo "$run" | grep -q "tty-name"; then say 30 fixed "$(echo "$run" | head -1)"
  else say 30 open "exit $rc: $(echo "$run" | head -1)"; fi
fi
