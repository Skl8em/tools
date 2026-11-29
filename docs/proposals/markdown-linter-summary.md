# Markdown linter for docs-as-code: summary

Date: 2026-11-29.
Status: provisional; first pilot run done (see "Pilot on documentation-system"), editors still under review.

## Where we landed

Writing a new markdownlint contender in Rust is not worth it as such: several already exist (rumdl, mado, mkdlint).
Rough effort for a from-scratch contender: a few weeks for an MVP, roughly 2-4 person-months for credible parity (my estimate, not measured).
The effort sits in the long tail of rules (lists, nesting, tables), not in the plumbing.
Benefits beyond dropping Node: speed (vendor benchmarks only), a pinned single binary, embeddability (LSP, WASM).
Correctness is not a benefit of Rust.

## Active requirements

1. No Node in dev environments.
2. Sentence-end break enforced (SemBr rule 4, a MUST [To verify against the spec]).
   Clause breaks are left to the author (relaxed from the original strict "one sentence per line, no break mid-sentence").
3. Goal: meaningful git diffs.
4. Diagnostics as you type, plus fix-on-save, in VS Code/Codium and Zed.
5. Own rules or good configurability (inferred).
6. Reproducible, pinned installs for the audit context (inferred).
7. FR/EN/DE sentence detection (inferred, to confirm).

## What the relaxation changes

- The check becomes one-directional ("no two sentences on one line"), so off-the-shelf rules apply.
- The fixer only inserts breaks, never joins lines, so it is idempotent and never undoes an author's clause break.
- Clause breaks cannot be checked mechanically, so a formatter normal form (`format --check`) no longer fits.
- Sentence boundary detection stays hard: abbreviation lists per language are still needed.
- Line-length rules (MD013) must be loosened, since SemBr allows lines to exceed 80 characters.

## Candidates

✓ documented · ~ partial or uncertain · ? not found · ✗ no

| Tool | No Node | Sentence-end check | Insert-only fix | VS Code/Codium | Zed | Own rules |
|---|---|---|---|---|---|---|
| markdownlint + max-one-sentence rule | ✗ | ✓ | ? | ✓ | ? | ✓ (JS) |
| rumdl | ✓ | ~ | ~ | ✓ | ✓ | ? |
| mkdlint | ✓ | ✗ (64 rules, none about sentences; MD013 is length only) | ✗ | ✓ | ✓ | ? |
| mado | ✓ | ? | ? | ? | ? | ? |
| PyMarkdown | ✓ (Python) | write it | ~ | ? | ? | ✓ (plugins) |
| mdformat + slw | ✓ (Python) | ~ | ~ | ~ | ? | ~ |
| flowmark | ✓ | ~ | ✓ | ✓ | ? | ✗ |
| snapper / mdreflow | ✓ | ~ | ~ | ? | ? | ✗ |
| textlint + rule | ✗ | ✓ | ✓ | ? | ? | ✓ (JS) |
| mdsmith | ✓ | ? | ? | ✓ | ? | ? |

Out of scope: panache (targets Pandoc, Quarto, R Markdown), mkdlint (no sentence rule).

## Reading of the table

rumdl is the only tool that ticks no-Node, VS Code, Zed and built-in sentence modes on paper.
Its open question is behavior: what the check flags when the author places clause breaks by hand.
markdownlint plus the one-sentence rule is the fallback if Node stays acceptable (the npm package looks stale: v0.0.2, about two years old).
mdformat-slw or PyMarkdown fit if Python is preferred over Rust.

## Pilot on documentation-system

Date: 2026-11-29.
Corpus: `../documentation-system`, 116 linted files (174 Markdown files, 163 000 words), copied to a scratch directory so nothing was modified there.
Existing gate: markdownlint-cli2 v0.21.0 with the repository's own rule (`sentence-per-line.js`), which is stricter than requirement 2: it also flags a sentence broken across lines, so clause breaks are not allowed there.
It reports 0 findings.
rumdl: v0.3.9 via `uvx`, `line-length = 0`, same exclusions.
The nixpkgs 26.05 input of this repository ships rumdl 0.1.94, so a pin needs an overlay or `uvx` (to settle).

| Run | Time | Findings |
|---|---|---|
| markdownlint-cli2 + custom rule | 2.2-3.3 s (3 runs) | 0 |
| rumdl, `sentence-per-line` | 0.2 s (one run each) | 13 MD013, all false positives |
| rumdl, `semantic-line-breaks` | 0.2 s | 296 MD013 |
| rumdl, `normalize` | 0.2 s | 1058 MD013 |

Speed: about 10 times faster, from one machine and few runs; the absolute gain (2 s) is small for a corpus this size.
The other findings (MD051, MD076, MD057) come from rules markdownlint does not have; they are noise for this comparison, not differences in sentence handling.

What the false positives show:

- A parenthetical sentence in a list item, a `[Medium confidence: ...]` tag and a bold lead-in (`**Title.** Rest`) are flagged; the custom rule accepts them.
- The other findings were not all inspected (5 of 13 read).

What `check --fix` does (on a copy):

- `sentence-per-line` changes 18 files, 61 lines, and it joins lines: it merged a parenthesis onto the previous sentence, and a list-item continuation onto its first line.
  It also broke a sentence after a `?` that was followed by a dash, in the middle of the sentence.
  So it is not insert-only (requirement 2's relaxation) and the output is not stable: a second run still reports 28 issues, and 3 files still fail the repository's own rule.
- `semantic-line-breaks` rewrites 926 lines in 57 files.
  That is a formatter normal form, which the relaxation ruled out.
- Both modes break the goal "meaningful git diffs" on an existing corpus.

Reading: rumdl is a good engine for the other rules and for speed, but its sentence rule does not replace the existing custom rule as it stands.
Three ways forward, to decide: keep markdownlint-cli2 with the custom rule (Node stays), run rumdl for everything but MD013 and keep a small separate checker for sentences (a Python or Rust script, using `split-sentences.js` as the specification), or report the false positives upstream and re-run.
The sealed files in the exclusions of that repository (hash check) are a second reason against any auto-fix mode.

The text of this repository (`tools`, about 4 000 words, English only) is too small for this test; it does not cover FR or DE.

## Next test

Done above for English (documentation-system).
Left:

1. Take FR and DE files with hand-placed clause breaks (none in the corpora used so far).
2. Run mdformat-slw and PyMarkdown the same way as rumdl above.
3. Check whether each tool flags, rejoins or preserves the hand-placed breaks, and whether its fix converges.

## To verify

- rumdl `check` flags clause breaks in `sentence-per-line`? (pilot: not isolated, 13 false positives mixed in).
- Sentence detection in rumdl for FR/DE.
- Whether the rumdl VS Code extension bundles its binary, and whether rumdl has a custom-rule API (not found in the docs).
- Zed support for the tools marked `?`.
- JetBrains support, if relevant later.

## Sources

- [SemBr specification](https://github.com/sembr/specification)
- [rumdl](https://github.com/rvben/rumdl) (docs: [MD013](https://github.com/rvben/rumdl/blob/main/docs/md013.md), [LSP](https://rumdl.dev/lsp/))
- [mkdlint](https://docs.rs/crate/mkdlint/latest/source/README.md)
- [mado](https://github.com/akiomik/mado)
- [PyMarkdown](https://github.com/jackdewinter/pymarkdown)
- [mdformat-slw](https://pypi.org/project/mdformat-slw/)
- [markdownlint-rule-max-one-sentence-per-line](https://npmjs.com/package/markdownlint-rule-max-one-sentence-per-line)
- [mdsmith VS Code guide](https://raw.githubusercontent.com/jeduden/mdsmith/HEAD/docs/guides/editors/vscode.md)
