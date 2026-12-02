#!/usr/bin/env bash
# Run a Markdown linter's sentence rule against every case and compare with the
# verdict in the file name: `accept-*` must raise no finding, `flag-*` must raise one.
# A finding on an `accept` case is a false positive; none on a `flag` case is a miss.
#
# Usage: run.sh rumdl | pymarkdown | markdownlint <path to the rule file> [rule name, default sentence-per-line]
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
tool=${1:?usage: run.sh rumdl | pymarkdown | markdownlint <path to sentence-per-line.js>}

# Exit 0: no finding. Exit 1: findings. Anything else is a broken run, not a verdict.
run() {
  local code=0
  "$@" >/dev/null 2>&1 || code=$?
  case "$code" in 0) return 1 ;; 1) return 0 ;; *) echo "tool failed (exit $code): $*" >&2; exit 2 ;; esac
}

case "$tool" in
rumdl)
  # The version is part of the result: RUMDL_VERSION, default 0.3.9.
  flagged() { run uvx rumdl@"${RUMDL_VERSION:-0.3.9}" check --config "$here/rumdl.toml" "$1"; }
  ;;
pymarkdown)
  # The plugin is rule_sembr.py, next to this script; only its rule runs.
  cfg=$(mktemp -d)/pymarkdown.json
  trap 'rm -rf "$(dirname "$cfg")"' EXIT
  printf '{"plugins":{"selectively_enable_rules":true},"extensions":{"markdown-tables":{"enabled":true},"front-matter":{"enabled":true}}}\n' >"$cfg"
  # Its default scheme returns 1 for findings and for errors alike; `explicit` gives a finding its own code (4).
  pm() { pymarkdown --return-code-scheme explicit --config "$cfg" --add-plugin "$here/rule_sembr.py" -e SBR001 scan "$1"; local c=$?; case $c in 0) return 0 ;; 4) return 1 ;; *) return 2 ;; esac; }
  flagged() { run pm "$1"; }
  ;;
markdownlint)
  rule=${2:?path to the rule file (documentation-system: docsys/src/docsys/markdownlint/sentence-per-line.js)}
  rule_name=${3:-sentence-per-line}
  [ -f "$rule" ] || { echo "no such rule file: $rule" >&2; exit 2; }
  cfg=$(mktemp -d)/.markdownlint-cli2.jsonc
  trap 'rm -rf "$(dirname "$cfg")"' EXIT
  printf '{"customRules":["%s"],"config":{"default":false,"%s":true}}\n' "$(cd "$(dirname "$rule")" && pwd)/$(basename "$rule")" "$rule_name" >"$cfg"
  flagged() { run markdownlint-cli2 --config "$cfg" "$1"; }
  ;;
*) echo "unknown tool: $tool" >&2; exit 2 ;;
esac

shopt -s nullglob
cases=("$here"/cases/*.md)
[ "${#cases[@]}" -gt 0 ] || { echo "no cases in $here/cases" >&2; exit 2; }

wrong=0
for f in "${cases[@]}"; do
  name=$(basename "$f" .md)
  case "$name" in accept-*) want=accept ;; flag-*) want=flag ;; *) echo "bad case name: $name" >&2; exit 2 ;; esac
  if flagged "$f"; then got=flag; else got=accept; fi
  if [ "$got" = "$want" ]; then continue; fi
  wrong=$((wrong + 1))
  if [ "$want" = accept ]; then echo "FALSE POSITIVE  $name"; else echo "MISSED          $name"; fi
done
echo "$tool: $wrong of ${#cases[@]} cases wrong"
[ "$wrong" -eq 0 ]
