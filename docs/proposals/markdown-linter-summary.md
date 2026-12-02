# Markdown linter for docs-as-code: summary

Date: 2026-11-29.
Status: decided 2026-12-02 (see "Decision"); the sections after it are the evidence, in the order it was gathered.

## Where we landed

Writing a new markdownlint contender in Rust is not worth it as such: several already exist (rumdl, mado, mkdlint).
Rough effort for a from-scratch contender: a few weeks for an MVP, roughly 2-4 person-months for credible parity (my estimate, not measured).
The effort sits in the long tail of rules (lists, nesting, tables), not in the plumbing.
Benefits beyond dropping Node: speed (vendor benchmarks only), a pinned single binary, embeddability (LSP, WASM).
Correctness is not a benefit of Rust.

## Decision

Date: 2026-12-02, owner.

- The convention is strict: one sentence per line, no break inside a sentence.
  The template enforces that, and will consider loosening it to SemBr (rule 4 only, clause breaks left to the author) when tools exist that check and fix it without false positives.
  Text written strictly already satisfies the relaxed rule, so loosening later needs no rewrite; the other direction would.
- The engine is rumdl (`sentence-per-line`), for speed, and it is run with `--fix`: a standing list of unhandled findings is worse than a fixer that sometimes acts wrongly.
  The owner accepts living with the false positives measured below, and fixing them upstream as a side project ([plan](../plans/rumdl-upstream.md)).
- The relaxed rule of the template, `sembr-sentence-end`, is superseded; requirement 2 below was the relaxed form.
- What this commits the template to is in PLAN item 6.

Open, and not decided by this: the pinned version (rumdl 0.1.94, 0.3.5 and 0.3.10 are what the three sources give), the editor integration (not tested), and the verdict on a bracketed aside placed on the same line as a neighbour (proposed as tolerated, to confirm).

Why it is not a reversal of the rumdl evaluation of 2026-12-01: that evaluation judged rumdl against the relaxed convention, which it cannot express (11 and 13 of 41 cases wrong); against the strict one, the six cases of a break inside a sentence become correct findings, and what remains is five cases of the kinds listed in "rumdl's 11 fixture failures, read".

## Active requirements

1. No Node in dev environments.
2. Sentence-end break enforced (SemBr rule 4, a MUST [To verify against the spec]).
   Superseded on 2026-12-02: the convention is the strict one again (see "Decision"); the text below is the relaxed form that was asked for until then.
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

✓ documented · ~ partial or uncertain · `?` not found · ✗ no

| Tool | No Node | Sentence-end check | Insert-only fix | VS Code/Codium | Zed | Own rules |
| --- | --- | --- | --- | --- | --- | --- |
| markdownlint + max-one-sentence rule | ✗ | ✓ | ? | ✓ | ? | ✓ (JS) |
| rumdl | ✓ | ~ | ~ | ✓ | ✓ | ? |
| mkdlint | ✓ | ✗ (0.11.9: 72 rules, none about sentences; MD013 is length only) | ✗ | ✓ | ✓ | ✗ (a Rust trait in the library; the user guide says "not yet" for the CLI) |
| mado | ✓ | ✗ (0.4.0: MD013 is length only; 12 of 12 `flag` cases missed) | ✗ (no fixer) | ? (no extension or LSP found) | ? | ✗ (no mechanism found) |
| panache | ✓ | ✗ (a different rule set, for Pandoc/Quarto) | ✗ | ✓ (LSP) | ? | ? |
| PyMarkdown | ✓ (Python) | ✓ (plugin written: 41 of 41 on the fixture, see "PyMarkdown plugin") | ✗ (not written) | ? | ? | ✓ (plugins; the API is undocumented) |
| mdformat + slw | ✓ (Python) | ~ | ~ | ~ | ? | ~ |
| flowmark | ✓ | ~ | ✓ | ✓ | ? | ✗ |
| snapper / mdreflow | ✓ | ~ | ~ | ? | ? | ✗ |
| textlint + rule | ✗ | ✓ | ✓ | ? | ? | ✓ (JS) |
| mdsmith | ✓ | ? | ? | ✓ | ? | ? |

No sentence rule, no custom-rule route: mkdlint, mado (both measured below).
Different target: panache (Pandoc, Quarto, R Markdown), measured below for speed and scope only.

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
- A break after a comma, semicolon or dash, or before a word in the middle of a sentence, was proposed as accepted (requirement 2's relaxation).
  Reversed on 2026-12-02 (see "Decision"): these five cases are now `flag-*`, and the hyphenated-word case is one line.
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

## mkdlint, evaluated, and the speed of the three

Date: 2026-12-02.
Versions: mkdlint 0.11.9 (crates.io, `cargo install --locked`, 2026-02-18, Apache-2.0), rumdl 0.3.10, markdownlint-cli2 0.23.2.

mkdlint cannot pass the fixture: `mkdlint --list-rules` shows 72 rules, none about sentences or line breaks (MD013 is length only), and its user guide answers "can I create custom rules" with "not yet" (`docs/USER_GUIDE.md`).
So it is further from the convention than rumdl, which has two sentence modes, both wrong on it.
Writing the rule would mean a Rust patch to mkdlint (the `Rule` trait is in the library), which is the "custom-rule API" route in another form.
Other facts, from the crate: it ships a VS Code extension and an LSP server (`mkdlint-lsp`, behind the `lsp` cargo feature); the project is one organisation's, with few users (503 downloads on crates.io on 2026-12-02) and no release since 2026-02-18 [maintenance to watch].

Speed, by `docs/proposals/bench/bench.sh` (hyperfine, 5 runs after a warm-up, wall-clock with process start, default rules, no configuration, run from a copy of the corpus; the source is the documentation-system repository, 164 Markdown files, 1.0 MB, minus the engine submodule; one Intel i5-8279U, so absolute figures are slow and ratios are the point):

| Scenario | markdownlint-cli2 | rumdl | mkdlint |
| --- | ---: | ---: | ---: |
| one file (an editor's save) | 340 ms | 17 ms | 12.5 ms |
| the corpus, 164 files | 1.63 s | 0.061 s | 0.134 s |
| the corpus ×10, 1640 files | 10.7 s | 0.30 s | 1.25 s |

Reading:

- Both Rust tools are 25 to 35 times faster than markdownlint-cli2 on a single file, where Node's start-up dominates.
- rumdl is about 2 to 4 times faster than mkdlint on the corpus, and the gap widens with size.
  mkdlint is faster only on one file, by 4 ms.
- Neither Rust tool's speed is a reason by itself: the gate runs the corpus once, 1.6 s with markdownlint-cli2, and the sentence rule is what it cannot give up.
- The finding counts differ by tool (4367, 3878 and 7773 on default rules) because the rule sets differ; they say nothing about correctness and were not inspected.

What the first run of the script taught: a benchmark that lints nothing is fast.
markdownlint-cli2 reads `.markdownlint-cli2.jsonc` from the working directory, and the first runs started in the source project, so the project's exclusions applied to the copy and the tool linted 121 files instead of 164, in 0.6 s whatever the corpus.
The script now runs from the copy, refuses a tool that prints no summary, and rumdl runs with `--no-cache` (it caches results by content, which makes repeated runs and repeated copies free).

## mado and panache, evaluated; the speed of five

Date: 2026-12-02.
Versions: mado 0.4.0 (git tag, `cargo install --locked --git`; crates.io `mado` is an unrelated project; Apache-2.0, last release 2026-10-27), panache 3.20.0 (crates.io), rumdl 0.3.10 (PyPI wheel: the crate needs rustc 1.98, the machine has 1.95), mkdlint 0.11.9, markdownlint-cli2 0.21.0 (nixpkgs; the previous section's 0.23.2 was another install).
Same method and corpus as the previous section, 10 runs after a warm-up, `bench.sh` with `MADO` and `PANACHE` templates; rumdl and panache run with `--no-cache`, mado has no cache.
Two VS Code rumdl language servers were running during the run, which may slow rumdl and mkdlint a little.

| Scenario | markdownlint-cli2 | rumdl | mkdlint | mado | panache |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file | 341 ms | 16.4 ms | 12.2 ms | 11.0 ms | 28.1 ms |
| the corpus, 164 files | 1.67 s | 0.072 s | 0.165 s | 0.024 s | 0.76 s |
| the corpus ×10, 1640 files | 11.3 s | 0.28 s | 1.18 s | 0.128 s | 7.4 s |

Findings on default rules: 4367, 3878, 7773, 4679 and 114; they differ with the rule sets and were not inspected.

Reading:

- mado is the fastest (3 times rumdl on the corpus, 70 times markdownlint-cli2), mkdlint and rumdl follow, panache is the slowest of the Rust tools: about 13 times slower than rumdl, scaling linearly (11 times the time for 10 times the files).
- rumdl, mkdlint and mado all lint this corpus in under 0.2 s against 1.7 s for the Node gate: speed does not separate them, and none of them needs to be faster to be acceptable.

mado, configuration (README, `mado.toml` example, JSON schema `pkg/json-schema/mado.json`, `--help`, and runs):

- Rules: an allowlist (`[lint] rules`) over 38 MD rules and the markdownlint alias names; no per-rule severity, no ignore list.
- Options: a few per rule (MD013: `line-length`, `code-blocks`, `tables`; no `strict`, `stern`, heading length or reflow).
  Other keys: `exclude`, `respect-ignore`, `respect-gitignore` (never, repository-only, always), `output-format` (concise, mdl, markdownlint), `quiet`.
- No fixer, no language server, no custom-rule mechanism (CLI: `check` and shell completion only; no issue about it).
- Checked by running it: an unknown rule name fails with the list of valid names, but an unknown option key (`[lint.md013] strict = true`, `[lint] bogus = 1`) is silently ignored although the schema forbids it.
  Exit code 1 means both "findings" and "bad configuration", so a wrapper cannot tell them apart by the code.
  `line-length = 0` flags every line, where markdownlint reads 0 as "off".
- Fixture (MD013 alone, `line-length = 100000`, an ad-hoc loop, not `run.sh`): 12 of 12 `flag` cases missed, 0 false positives on the 29 `accept` cases.

panache: a language server, formatter and linter for Pandoc, Quarto, R Markdown and MyST, with its own rules (undefined reference labels, and so on), 114 findings here against thousands for the markdownlint family: a different rule set, not a different severity.
It would matter for `.qmd` and `.Rmd` files, which none of the others parse (fenced divs, citations, chunk options).
Its formatter was not evaluated, and its lint rules were not mapped to the convention.

### Which tool

Nothing here passes the fixture except the template's own markdownlint rule (41 of 41), so requirement 2 decides, not speed.
My advice, in order:

1. Keep markdownlint-cli2 and `sembr-sentence-end` as the gate.
   It is the only pair that enforces the convention, and 1.7 s per corpus is not what hurts.
   Node stays in the dev shell, which is requirement 1's price; the open question is whether that price is acceptable, a human decision.
2. If a Rust engine is wanted next to it, for the other rules and the editor, rumdl: the most configurable (a `MD013` with reflow modes, markdownlint config import), a language server, Zed support, an active project; its cost is findings the gate never asked for (see the rumdl section).
3. mado only if speed alone mattered: it is the fastest but has the least: 38 rules, no fixer, no editor integration, no extension route, and a configuration that fails silently on a typo.
4. mkdlint: no advantage over the two above (slower than both, one organisation, no release since 2026-02).
5. panache: add it, beside the others, only for `.qmd` and `.Rmd` documents (your R work); never as the Markdown gate.

None of the three fast tools would let the sentence rule be written in their own language without a Rust patch to the tool itself.

### Other candidates

Not run, only looked up on 2026-12-02 (crates.io, GitHub, the READMEs):

| Tool | What it is | Why it might matter | What is missing |
| --- | --- | --- | --- |
| PyMarkdown (Python, active: release v0.9.42, commits on 2026-12-02) | markdownlint-style linter with a plugin mechanism | tested below: the sentence rule runs as a plugin | see "PyMarkdown plugin" |
| mdsmith (Go, MIT, one author, 22 stars) | ~75 rules, LSP, VS Code extension, conventions, cross-file checks | the nearest in ambition to a docs-as-code pipeline | no sentence-end line-break rule in the rule list (it has paragraph readability and structure rules, not read in detail) |
| markdownlint-rs, mdbook-lint (hyalo-mdlint wraps its core), gomarklint, katana-markdown-linter | more markdownlint re-implementations (Rust, Go) | none identified | not opened; the same gap is likely, since none advertises a sentence rule |

The pattern holds across all of them: the markdownlint family copies the same rule set, and the sentence rule is nobody's priority.
So the real contender is not another binary: it is an engine where writing the rule costs little, and PyMarkdown's plugin route is the one that was tested (next section).

## rumdl's 11 fixture failures, read

Date: 2026-12-02.
rumdl 0.3.10, `sentence-per-line`, the fixture's `rumdl.toml`.
All 11 are false positives; none of the 12 `flag` cases is missed.
The messages and rumdl's own documentation (`docs/md013.md`) sort them into three groups:

| Group | Cases | Reading |
| --- | --- | --- |
| A break inside a sentence | `break-mid-sentence-before-word`, `clause-break-after-comma`, `-dash`, `-semicolon`, `spaced-dash-then-break`, `hyphenated-word-on-one-line` | The original strict convention ("one sentence per line, no break inside one"), not a bug: rumdl says "found 1 sentences across 2 lines". Only requirement 2's relaxation makes them acceptable. |
| Abbreviations and initials | `de-abbrev` (`z. B.`, `d. h.`), `initial` (`and R. C. Martin`) | German is not mentioned in the documentation: a missing language, the `abbreviations` option is global and was not tried. For `initial`, the documentation says a lone initial after a lowercase word "can follow the sentence-ending heuristic" (its example: `edited by A. Smith`): a documented trade-off rather than a bug, though it does not protect the chain `R. C.` here. |
| A parenthesis or tag on its own line | `parenthesis-in-list-item`, `parenthesis-own-line`, `tag-own-line` | rumdl does not treat a bracketed aside as a sentence, and attaches it to a neighbour, inconsistently: to the previous sentence for the two parentheses ("2 sentences across 3 lines", "1 sentences across 2 lines"), to the next one for the tag. Under a strict rule where the aside counts as its own sentence, these would be accepted. |

So the first group is a choice of convention, the second is a gap or a heuristic limit, the third is an unsettled question that the fixture decided one way (tolerate both) and rumdl decides another (the aside belongs to a sentence, side unpredictable).

On the real corpus (documentation-system, 121 files after the repository's own exclusions; the template rule flags 36 lines there, none a false positive on inspection): rumdl flags 45 paragraphs in 26 files.
36 coincide with a finding of the template rule (a coarse match: a rumdl finding within 15 lines of one).
Of the 9 others, read in the source: 4 are a parenthesis on its own line (`writing/rules.md`, `structuring/concepts.md`, `steering/environment.md`, `tutorial-revision-plan.md`), 1 a colon followed by a line break (`content-hash-fixity.md`), 1 a `?` inside a dash aside (`register-derived-constitutive.md`), 1 a parenthesised enumerator `(1)` (`ADR-023-tutorial-rewrite.md`), and 2 not explained (`schema-pipeline.md`, `ADR.md`).
So about a fifth of rumdl's findings are noise on this corpus, and it is the same kinds as on the fixture.
Used as a check only (never `--fix`, which joins lines and would break the sealed files), `sentence-per-line` is a strict gate with these 9 false positives; whether that is acceptable depends on which convention the project keeps, which is the owner's decision.

## PyMarkdown plugin: the rule written and tested

Date: 2026-12-02.
PyMarkdown 0.9.42 (`uv tool install pymarkdownlnt`).
The plugin was `docs/proposals/sentence-fixture/rule_sembr.py`, 131 lines, a port of the template's former `sembr-sentence-end.cjs` (same heuristic, same abbreviation lists), so that the test compares engines, not heuristics.
It was removed on 2026-12-02, with the `pymarkdown` mode of `run.sh`: it implements the relaxed convention, depends on a package this repository does not use, and the gate no longer needs it.
`git show f6c4490:docs/proposals/sentence-fixture/rule_sembr.py` gives it back.

| Check | Result |
| --- | --- |
| Fixture (relaxed verdicts of that day) | 0 of 41 wrong (3 of 41 on the first run; the three fixes are below) |
| Corpus, 164 files (the documentation-system copy, no exclusions) | the same 393 flagged lines as the template rule, file by file and line by line |
| Time, the rule alone, 164 files | 6.8 s with PyMarkdown, 0.64 s with markdownlint-cli2 (about 10 times slower) |
| Fixer | not written; the `fix` command and the plugin fix API exist, untested |

What writing it taught (the API has no documentation: the page "Writing Rule Plugins" says `TBD`; everything below came from reading the source and from failed runs):

- The file name decides the class name (`rule_sembr.py` must define `RuleSembr`), and the rule id must have the form `aaannn` (`SBR001`; `SEMBR001` is refused).
- The parser hands text tokens with replacement markers (a `"` arrives as `\a"\a&quot;\a`), so a rule that reads `token_text` sees `&quot;`: `ParserHelper.remove_all_from_text` undoes it.
  This was a false negative on `flag-closing-quote-then-sentence`.
- Code spans, links and autolinks are tokens, so no masking regex is needed, but the filler of a code span must keep its backticks (they open a sentence: `flag-sentence-then-code-span`).
- Tables and front matter are parsed only if the `markdown-tables` and `front-matter` extensions are enabled; without them `accept-two-sentences-in-table` fails.
- Exit code 1 means both "findings" and "error" in the default scheme, as in mado; `--return-code-scheme explicit` gives a finding its own code (4), and `minimal` returns 0 on findings.
  The first `run.sh` run counted a plugin load error as 29 findings.
- Only the selected rule runs with `"plugins": {"selectively_enable_rules": true}` and `-e SBR001`.

Reading: PyMarkdown is the only candidate that gives requirement 1 (no Node), 2 (the sentence rule, exactly the template's) and 5 (own rules) together.
It does not make anything better than today's pair except removing Node: the same findings, ten times slower, an undocumented API, and a rule that has to be carried as Python next to the JavaScript one.
If Node must go, this is the route, and the remaining work is the insert-only fixer, the editor integration (not tested) and the speed with all of its other rules enabled (not measured).

## Next test

Done above for English (documentation-system).
Left:

1. Take FR and DE files with hand-placed clause breaks (none in the corpora used so far).
2. Run mdformat-slw through the fixture and over the documentation-system corpus (PyMarkdown is done above).
3. Check whether each tool flags, rejoins or preserves the hand-placed breaks, and whether its fix converges.

## To verify

- rumdl `check` flags clause breaks in `sentence-per-line`?
  (pilot: not isolated, 13 false positives mixed in).
- Sentence detection in rumdl for FR/DE.
- Whether the rumdl VS Code extension bundles its binary, and whether rumdl has a custom-rule API (not found in the docs).
- Zed support for the tools marked `?`.
- JetBrains support, if relevant later.

## Sources

- [SemBr specification](https://github.com/sembr/specification)
- [rumdl](https://github.com/rvben/rumdl) (docs: [MD013](https://github.com/rvben/rumdl/blob/main/docs/md013.md), [LSP](https://rumdl.dev/lsp/))
- [mkdlint](https://docs.rs/crate/mkdlint/latest/source/README.md)
- [mado](https://github.com/akiomik/mado) (config: `mado.toml`, `pkg/json-schema/mado.json`)
- [panache](https://crates.io/crates/panache)
- [mdsmith](https://github.com/jeduden/mdsmith)
- [PyMarkdown](https://github.com/jackdewinter/pymarkdown)
- [mdformat-slw](https://pypi.org/project/mdformat-slw/)
- [markdownlint-rule-max-one-sentence-per-line](https://npmjs.com/package/markdownlint-rule-max-one-sentence-per-line)
- [mdsmith VS Code guide](https://raw.githubusercontent.com/jeduden/mdsmith/HEAD/docs/guides/editors/vscode.md)
