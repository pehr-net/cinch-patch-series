#!/bin/bash
# The package manager's friction entries (44, 45, 46, 52, 53, 54, 68, 69), each reduced to the
# smallest projects that show it. Prints one line an entry: `open` when the entry's behaviour
# reproduces, `fixed` when what the entry asks for happens, `unclear` with what stopped it.
# Usage: check.sh CINCH [SEED]   CINCH: a Stage 3 `cinch`; SEED: the seed's `cinch` (69 only).
# 68 builds with CINCH_PROJECT (cinch-bindings' driver), as the entry did.
# Runs offline, in a fresh directory under $PORT_CACHE (or the current directory).
cinch=$1 seed=$2
W=${PORT_CACHE:-$PWD}/friction-pkg; rm -rf "$W"; mkdir -p "$W"; cd "$W" || exit 2
export CINCH_STORE=$W/store
say() { printf '%-3s %-7s %s\n' "$1" "$2" "$3"; }
pkg() { # NAME DIR [DEPS-TOML]
  local short=${1#acme/}
  mkdir -p "$2"
  printf 'schema = 2\nname = "%s"\nversion = "0.1.0"\n\nmodules = [{ path = "%s.cinch" }]\n%s' "$1" "$short" "$3" > "$2/package.toml"
  printf 'import data/core\n\nexport %s-n\n\n%s-n: Int\n%s-n = 7\n' "$short" "$short" "$short" > "$2/$short.cinch"
}
app() { # DIR DEPS-TOML IMPORT
  mkdir -p "$1"
  printf 'schema = 2\nname = "acme/app"\nversion = "0.1.0"\n\nmodules = [{ path = "main.cinch" }]\n%s' "$2" > "$1/package.toml"
  printf 'import data/core\nimport %s\n\nmain: Int\nmain = %s-n\n' "$3" "$3" > "$1/main.cinch"
}

# 44: the documented [[dependencies]] array form is read.
pkg acme/greet t44/greet
app t44/app $'\n[[dependencies]]\nname = "acme/greet"\nsource = "path"\npath = "../greet"\n' greet
out=$(cd t44/app && "$cinch" pkg install 2>&1); code=$?
if [ -d t44/app/vendor/acme/greet ]; then say 44 fixed "array form installed greet"
elif [ $code -ne 0 ]; then say 44 fixed "array form refused: $(echo "$out" | tail -1)"
else say 44 open "exit 0, nothing vendored: $(echo "$out" | tail -1)"; fi

# 52: a path dependency resolves against the declaring manifest, not the working directory.
pkg acme/greet t52/greet
app t52/app $'\n[dependencies]\n"acme/greet" = { path = "../greet" }\n' greet
out=$(cd t52 && "$cinch" pkg install --project app 2>&1); code=$?
if [ $code -eq 0 ] && [ -d t52/app/vendor/acme/greet ]; then say 52 fixed "installed from the parent directory"
elif echo "$out" | grep -q "has no package.toml"; then say 52 open "$(echo "$out" | grep -m1 'has no package.toml')"
else say 52 unclear "exit $code: $(echo "$out" | tail -1)"; fi

# 53: a dependency's own dependencies are installed.
pkg acme/leaf t53/leaf
pkg acme/mid t53/mid $'\n[dependencies]\n"acme/leaf" = { path = "../leaf" }\n'
app t53/app $'\n[dependencies]\n"acme/mid" = { path = "../mid" }\n' mid
out=$(cd t53/app && "$cinch" pkg install 2>&1); code=$?
if [ -d t53/app/vendor/acme/leaf ]; then say 53 fixed "leaf vendored with mid"
elif [ -d t53/app/vendor/acme/mid ]; then say 53 open "mid vendored, leaf not"
else say 53 unclear "exit $code: $(echo "$out" | tail -1)"; fi

# 54: a registry dependency is downloaded and vendored, or the install fails.
mkdir -p t54/reg/api/v1/packages/acme/greet
printf '{"name":"acme/greet","version":"0.1.0"}\n' > t54/reg/api/v1/packages/acme/greet/0.1.0
(cd t54/reg && exec python3 -m http.server 8787 --bind 127.0.0.1 >/dev/null 2>&1) &
srv=$!
sleep 1
app t54/app $'\n[dependencies]\n"acme/greet" = "0.1.0"\n' greet
out=$(cd t54/app && CINCH_REGISTRY=http://127.0.0.1:8787 "$cinch" pkg install 2>&1); code=$?
kill $srv 2>/dev/null
if [ $code -eq 0 ] && [ ! -d t54/app/vendor ] && [ ! -f t54/app/.cinchlock ]; then say 54 open "exit 0, no vendor/ and no lock: $(echo "$out" | head -1)"
elif [ $code -ne 0 ]; then say 54 fixed "refused: $(echo "$out" | tail -1)"
else say 54 fixed "wrote vendor/ or a lock"; fi

# 45: a git dependency installs again with its remote gone, from the store's cache.
pkg acme/greet t45/greet
echo greet > t45/message
git -C t45/greet init -q && git -C t45/greet add -A && git -C t45/greet -c user.name=t -c user.email=t@t commit -q -F ../message
rev=$(git -C t45/greet rev-parse HEAD)
app t45/app "$(printf '\n[dependencies]\n"acme/greet" = { git = "file://%s/t45/greet", rev = "%s" }\n' "$W" "$rev")" greet
out1=$(cd t45/app && "$cinch" pkg install 2>&1); c1=$?
mv t45/greet t45/greet.gone
rm -rf t45/app/vendor t45/app/.cinchlock
out2=$(cd t45/app && "$cinch" pkg install 2>&1); c2=$?
if [ $c1 -ne 0 ]; then say 45 unclear "first install failed: $(echo "$out1" | tail -1)"
elif [ $c2 -eq 0 ]; then say 45 fixed "second install with the remote gone"
else say 45 open "remote gone, install fails: $(echo "$out2" | tail -1)"; fi

# 46: --locked refuses a lock that does not match the manifest.
pkg acme/greet t46/greet
pkg acme/other t46/other
app t46/app $'\n[dependencies]\n"acme/greet" = { path = "../greet" }\n' greet
(cd t46/app && "$cinch" pkg install >/dev/null 2>&1)
sed -i 's#"acme/greet" = { path = "../greet" }#"acme/other" = { path = "../other" }#' t46/app/package.toml
out=$(cd t46/app && "$cinch" pkg install --locked 2>&1); code=$?
if [ ! -f t46/app/.cinchlock ]; then say 46 unclear "the first install wrote no lock"
elif [ $code -ne 0 ]; then say 46 fixed "refused: $(echo "$out" | tail -1)"
else say 46 open "accepted a lock naming greet for a manifest naming other: $(echo "$out" | tail -1)"; fi

# 68: a build finds a module the install vendored.
pkg acme/greet t68/greet
app t68/app $'\n[dependencies]\n"acme/greet" = { path = "../greet" }\n' greet
(cd t68/app && "$cinch" pkg install >/dev/null 2>&1)
out=$(cd t68/app && "$CINCH_PROJECT" --stage "$(dirname "$cinch")" --root . --out out main.cinch 2>&1 && ./out/main); code=$?
if [ ! -d t68/app/vendor/acme/greet ]; then say 68 unclear "nothing vendored"
elif [ $code -eq 7 ]; then say 68 fixed "the build found greet in vendor/"
elif echo "$out" | grep -qi "missing source module\|greet"; then say 68 open "$(echo "$out" | grep -m1 -i 'missing\|greet')"
else say 68 unclear "exit $code: $(echo "$out" | tail -1)"; fi

# 69: the seed accepts the lock and vendor/ that Stage 3's install wrote.
if [ -z "$seed" ] || [ ! -x "$seed" ]; then say 69 unclear "no seed compiler given"
elif [ ! -d t68/app/vendor/acme/greet ]; then say 69 unclear "nothing vendored"
else
  out=$(cd t68/app && "$seed" check ./main.cinch 2>&1); code=$?
  if [ $code -eq 0 ]; then say 69 fixed "the seed checks the Stage 3 install"
  elif echo "$out" | grep -q "disagrees with .cinchlock"; then say 69 open "$(echo "$out" | grep -m1 'disagrees')"
  else say 69 unclear "exit $code: $(echo "$out" | tail -1)"; fi
fi
