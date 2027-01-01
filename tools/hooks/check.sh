#!/usr/bin/env bash
# Repo rules check. Usage: check.sh [file...]  (no args = every tracked file)
# Used by the pre-commit hook (staged files) and by CI (all files).
set -u
fail=0
files=("$@")
if [ $# -eq 0 ]; then files=(); while IFS= read -r f; do files+=("$f"); done < <(git ls-files); fi
allowed_large=$(cat .large-files-allowed 2>/dev/null)
content_ext='bin|rom|tap|tzx|sna|z80|ch8|mp4|mov|wav|mp3|flac|ogg'
# Private words (bench host names, home network, local paths...) live OUTSIDE every repo,
# so the list itself is never published. One fixed string per line, '#' comments.
private_list="${LAB_PRIVATE_WORDS:-$HOME/.config/lab-private-words}"
repo_list="$(git rev-parse --git-common-dir 2>/dev/null)/info/private-words"   # per project, never tracked
private_pat=$(cat "$private_list" "$repo_list" 2>/dev/null | grep -v '^#' | grep -v '^$')
# Ignored files stay out even when they are added by force.
ignored=$([ ${#files[@]} -gt 0 ] && printf '%s\n' "${files[@]}" | git check-ignore --no-index --stdin 2>/dev/null)
key_pat='(gh[pousr]_|github_pat_)[A-Za-z0-9_]{30,}|(^|[^A-Za-z0-9])sk-[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|OIDC_TOKEN="?[A-Za-z0-9]{20,}|BEGIN [A-Z ]*PRIVATE KEY'
for f in ${files[@]+"${files[@]}"}; do
  [ -f "$f" ] || continue
  case "$f" in
    .env|*/.env|*secrets.h) echo "BLOCKED  $f: secrets never enter the repo"; fail=1; continue;;
  esac
  if [ -n "$ignored" ] && grep -qxF "$f" <<< "$ignored"; then
    echo "BLOCKED  $f: git is set to ignore this file, it is private or generated"; fail=1; continue
  fi
  # Name the line only, never print the key itself.
  if line=$(grep -I -n -E "$key_pat" "$f" 2>/dev/null | head -1 | cut -d: -f1) && [ -n "$line" ]; then
    echo "BLOCKED  $f: line $line looks like an access key"; fail=1
  fi
  # -I: binary files are skipped; compressed bytes match short words by chance.
  if [ -n "$private_pat" ] && hit=$(grep -I -n -i -F "$private_pat" "$f" 2>/dev/null | head -3) && [ -n "$hit" ]; then
    echo "BLOCKED  $f: private word (lists: $private_list, $repo_list):"; echo "$hit" | sed 's/^/           /'; fail=1
  fi
  size=$(wc -c < "$f" | tr -d ' ')
  if [ "$size" -gt 1048576 ] && ! grep -qxF "$f" <<< "$allowed_large"; then
    echo "BLOCKED  $f: $((size/1024)) KB > 1 MB and not in .large-files-allowed"; fail=1
  fi
  if [[ "$f" =~ \.($content_ext)$ ]]; then
    d=$(dirname "$f")
    if ! compgen -G "$d/LICENSE*" >/dev/null && ! compgen -G "$d/*.LICENSE*" >/dev/null; then
      echo "BLOCKED  $f: content file without a LICENSE next to it"; fail=1
    fi
    if ! grep -qF "$f" THIRD_PARTY.md 2>/dev/null && ! grep -qF "$(basename "$f")" THIRD_PARTY.md 2>/dev/null; then
      echo "BLOCKED  $f: not listed in THIRD_PARTY.md"; fail=1
    fi
  fi
done
[ -z "$private_pat" ] && echo "note: no private word list at $private_list, that check was skipped"
[ $fail -eq 0 ] && echo "repo rules: ok (${#files[@]} files)"
exit $fail
