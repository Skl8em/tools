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
| --- | --- | --- | --- | --- | --- | --- |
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
| --- | --- | --- |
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

## Fixture: what counts as a false positive

A false positive makes everyone ignore the error list, so the verdicts are written down before any tool is judged.
[sentence-fixture/](sentence-fixture/) holds one case per file, 38 in all; the file name gives the verdict (`accept-*`: no finding allowed, `flag-*`: a finding required).
`run.sh rumdl` or `run.sh markdownlint <path to sentence-per-line.js>` runs a tool over all of them and lists every case it gets wrong.

Verdicts decided with the owner:

- Break after a bold lead-in (`**Text.** Rest`): flagged.

Verdicts proposed, to confirm:

- A `[Medium confidence: ...]` tag or a parenthetical sentence is accepted on its own line and on the same line as its neighbour: the checker tolerates both, and the fixer never joins them.
- A break after a comma, semicolon or dash, or before a word in the middle of a sentence, is accepted (requirement 2's relaxation).
  This is the single biggest difference with the documentation-system rule, which flags them.
- A closing quote or a code span after a sentence end does not hide the boundary: two sentences on one line stay flagged.
- Abbreviations, initials, decimals and URLs, in English, French and German, do not end a sentence.
- Code blocks and tables are not checked.

Results on 2026-11-29 (rumdl 0.3.9; markdownlint-cli2 0.21.0 with the documentation-system rule):

| Tool | Cases wrong | False positives | Missed |
| --- | --- | --- | --- |
| rumdl `sentence-per-line` | 9 of 38 | 9 | 0 |
| documentation-system rule | 12 of 38 | 11 | 1 |

- rumdl: it flags the four clause or mid-sentence breaks, a tag and a parenthesis on their own line, a parenthesis in a list item, the initials `R. C. Martin`, and the German `z. B.` (its documentation says initials are protected).
  It gets the bold lead-in right, and every `flag-*` case.
- documentation-system rule: the four clause breaks are by design (stricter convention), the bold lead-in is by design (it accepts it).
  The other seven are real false positives of that rule: `Dr.` at the start of a line, a period inside a code span or a link text, a tag or a parenthesis on the same line, and French and German abbreviations.
  So the rule I called the reference earlier has false positives too, which the corpus did not reveal.
- The fixture is a first draft written by one person from the cases met so far; it has no case from real FR or DE prose beyond abbreviations.

How to use it: a candidate must score 0 on the fixture and 0 on the documentation-system corpus before it is adopted.
A failing case becomes either a patch or an upstream issue with the case attached.

## The template's own rule

Date: 2026-12-01.
The template ships `sembr-sentence-end` (`markdownlint-rules/sembr-sentence-end.cjs` in a rendered project), which enforces SemBr rules 4 and 9 only (verified in the specification: rule 4 is a MUST, rule 5, clause breaks, a SHOULD).
Fixture, extended to 41 cases (rule 9 added): 0 wrong, run by `tests/test_sentence_rule.py`.
On the documentation-system corpus (121 linted files, copy): 36 findings in 19 files, none a false positive on inspection: 23 follow a bold lead-in or a bold sentence (the verdict decided with the owner), 8 a sentence followed by a code span, 5 two sentences on one line that documentation-system's rule misses (its decimal heuristic skips `06–10.` and `T2.`).
So the rule is stricter than documentation-system's on sentence ends, and looser on mid-sentence breaks, which it allows.

## rumdl, evaluated (PLAN item 6)

Date: 2026-12-01.
Versions: 0.3.10 (upstream, via `uvx`), 0.3.5 (nixpkgs 26.11), 0.1.94 (nixpkgs 26.05, so the Intel Mac); the fixture was run on the first two, with the same result.
Criterion, from the plan: the same findings and fixes as markdownlint-cli2, and one binary pinned by the devShell for the command line and the editor.

| Question | Result |
| --- | --- |
| Does a rumdl mode express the convention (SemBr rule 4, no more)? | No. `sentence-per-line`: 11 of 41 fixture cases wrong, all false positives, because it flags any break inside a sentence. `semantic-line-breaks`: 13 of 41, with a miss (the bold lead-in), because it checks a normal form that clause breaks violate. |
| Same findings on a real corpus? | No. documentality (120 files, shared rules only, MD013, MD033 and MD060 off): markdownlint-cli2 0, rumdl 47 in 8 files. MD051 20 (GitHub line anchors such as `#L27-L33`, valid on GitHub, flagged as missing fragments), MD076 19 (list-item spacing, no markdownlint counterpart), MD057 8 (relative links that do not exist, some being template placeholders). |
| Same fixes? | No, from the first pilot: its fixers join lines and rewrite 926 lines in 57 files, and the corpus holds sealed records a rewrite would break. |
| One pinned binary? | Not today: three versions across the toolchains this repository supports (0.1.94, 0.3.5, 0.3.10). |
| Editor | Not tested: the sessions that ran this have no editor. VS Code bundling and Zed support remain to verify. |

Reading: rumdl is faster (45 ms for the 120 files in this run; markdownlint-cli2 took 2 to 3 s in the first pilot, not re-measured) and has a language server, but it cannot replace the markdownlint-cli2 and rule pair on this convention, and it would add findings nobody asked for.
Zed still gets no Markdown diagnostics; that is the one gap left open.

What would change the verdict: an insert-only sentence-end check (SemBr rule 4) or a custom-rule API in rumdl; the fixture is the test, and an upstream issue with the failing cases attached is the route.
Not filed: it speaks for the owner on a public tracker.

## Next test

Done above for English (documentation-system).
Left:

1. Take FR and DE files with hand-placed clause breaks (none in the corpora used so far).
2. Run mdformat-slw and PyMarkdown through the fixture and over the documentation-system corpus.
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
