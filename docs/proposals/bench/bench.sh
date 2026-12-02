#!/usr/bin/env bash
# Time Markdown linters on one corpus: wall-clock, processes included, as an editor save or CI step sees it.
# It measures speed; it does not judge whether the findings are right (that is run.sh's fixture).
#
# Usage: bench.sh <git repository with Markdown files> [copies, default 10]
# Needs bash 4 or later and hyperfine (https://github.com/sharkdp/hyperfine) on the PATH.
#
# Each tool is a command template where `{}` stands for the path to lint, set from the environment
# (a tool whose variable is empty is skipped):
#   MARKDOWNLINT  default `markdownlint-cli2 {}`
#   RUMDL         default `rumdl check --no-cache {}`   (rumdl caches results by content: a cold run needs --no-cache)
#   MKDLINT       default `mkdlint {}`
#   MADO          default `mado check {}`  (no cache)
#   PANACHE       default `panache lint --no-cache {}`  (it caches too; it targets Pandoc/Quarto, here on plain .md)
# Install the tools first, outside the corpus: `uvx rumdl@x` adds a launcher's start-up to every run.
#
# Method, so that the numbers mean something:
# - The corpus is copied to a fresh directory outside any repository and the tools run from it,
#   so that none reads a configuration file of the source project (markdownlint-cli2 reads the
#   working directory's, and applies the project's exclusions to the copy).
# - Every tool runs with its default rules, so the rule sets differ: speed is compared, results are not.
#   Each tool's own summary line is printed, only to show how much work each did.
# - A scenario is refused when a tool finds no file, since a run that lints nothing is fast.
# Scenarios: one file (what an editor pays on each save), the corpus once, the corpus `copies` times (how the cost grows).
set -euo pipefail

src=${1:?usage: bench.sh <git repository with Markdown files> [copies]}
copies=${2:-10}
runs=${RUNS:-5}
command -v hyperfine >/dev/null || { echo "hyperfine not found on the PATH" >&2; exit 2; }
[ -d "$src/.git" ] || [ -f "$src/.git" ] || { echo "not a git repository: $src" >&2; exit 2; }
[ "$copies" -ge 1 ] || { echo "copies must be at least 1" >&2; exit 2; }

declare -A tools=(
  [markdownlint-cli2]=${MARKDOWNLINT-markdownlint-cli2 \{\}}
  [rumdl]=${RUMDL-rumdl check --no-cache \{\}}
  [mkdlint]=${MKDLINT-mkdlint \{\}}
  [mado]=${MADO-mado check \{\}}
  [panache]=${PANACHE-panache lint --no-cache \{\}}
)
order=(markdownlint-cli2 rumdl mkdlint mado panache)

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Tracked Markdown files, minus a submodule's (it is another repository, with its own gate).
mkdir "$work/one"
(cd "$src" && git ls-files -z -- '*.md' ':!:docsys/*') | while IFS= read -r -d '' f; do
  mkdir -p "$work/one/$(dirname "$f")"
  cp "$src/$f" "$work/one/$f"
done
files=$(find "$work/one" -name '*.md' | wc -l | tr -d ' ')
[ "$files" -gt 0 ] || { echo "no Markdown file found in $src" >&2; exit 2; }
bytes=$(find "$work/one" -name '*.md' -exec cat {} + | wc -c | tr -d ' ')

mkdir "$work/many"
for i in $(seq "$copies"); do cp -R "$work/one" "$work/many/c$i"; done
single=$(cd "$work" && find one -name '*.md' | sort | head -1)

cd "$work" # the tools run here, where no configuration file exists

cmd() { local t=${tools[$1]}; printf '%s' "${t//\{\}/$2}"; }

echo "corpus: $files files, $bytes bytes; scaled: $((files * copies)) files"
echo "runs per command: $runs (one warm-up)"
echo

names=()
for name in "${order[@]}"; do
  [ -n "${tools[$name]}" ] || continue
  bin=${tools[$name]%% *}
  command -v "$bin" >/dev/null || { echo "skipped: $name (\`$bin\` not found)" >&2; continue; }
  # Each tool's verdict on the corpus: its own summary, and a refusal if it linted nothing.
  # The output goes to a file, not a variable: a tool's report can be large enough to break later exec calls.
  eval "$(cmd "$name" one)" >"$work/out.txt" 2>&1 || true
  summary=$(grep -E '^Summary|^Linting:|Found [0-9]+ issues|^Found [0-9]+ issue\(s\) across|^Found [0-9]+ errors?\.|^[0-9]+ error\(s\)' "$work/out.txt" | tail -2 | tr '\n' ' ') || true
  [ -n "$summary" ] || { echo "refused: $name printed no summary on the corpus; is the template right? $(cmd "$name" one)" >&2; continue; }
  names+=("$name")
  echo "$name: $("$bin" --version 2>&1 | head -1) | $summary"
done
[ "${#names[@]}" -gt 0 ] || { echo "no tool runs" >&2; exit 2; }
echo

scenario() { # <title> <path>
  echo "### $1"
  local args=(--warmup 1 --runs "$runs" --ignore-failure --style none --export-markdown "$work/result.md")
  for name in "${names[@]}"; do args+=(-n "$name" "$(cmd "$name" "$2") >/dev/null 2>&1"); done
  hyperfine "${args[@]}" >/dev/null
  cat "$work/result.md"
  echo
}

scenario "one file" "$single"
scenario "the corpus ($files files)" one
scenario "the corpus times $copies ($((files * copies)) files)" many
