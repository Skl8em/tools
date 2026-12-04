# rumdl upstream: fixing the sentence rule (side project)

Status: not started; picked up in due time (decision of 2026-12-02, see PLAN item 6).
Goal: rumdl's `sentence-per-line` passes every case of the [sentence fixture](../proposals/sentence-fixture) and raises no false positive on the documentation-system corpus, so the template can run it with `--fix` and no standing exception.
Why upstream and not a rule of our own: rumdl has no custom-rule API [to verify], a fix helps every user, and the maintainer is active on exactly this rule (at least 15 closed `MD013 sentence-per-line` issues on 2026-12-02, among them #965 initials, #966 default abbreviations, #933 joined lines).

## Before the first line of code

- Clone [rvben/rumdl](https://github.com/rvben/rumdl).
  CONTRIBUTING.md asks for Rust 1.98 or later, and Conventional Commits; the Intel Mac has rustc 1.95, so work in a toolchain that has 1.98 [to verify how].
- Read `CONTRIBUTING.md`, `docs/md013.md`, the issue and pull-request templates, and `.out-of-scope/` (one entry so far, regex ignore surfaces).
  No policy on AI-assisted contributions was found in `CONTRIBUTING.md` on 2026-12-02 [to verify in the templates, and again at the time].
- Anything filed on the tracker is filed by the owner, under their account: drafts are prepared, the owner submits.

## Work items

Each item starts from a fixture case, which is the minimal reproduction and the acceptance test.
Order: the first item decides whether `--fix` is safe to use, so it comes first.

| # | Item | Fixture cases | Kind | First step |
| --- | --- | --- | --- | --- |
| 0 | The fixer converges: a second `check --fix` reports nothing, and no line is joined that changes the text's meaning | none yet: add one that runs twice | possible bug, high value | Run `check --fix` twice on a copy of the corpus; the pilot (0.3.9) left 28 issues after one run. |
| 1 | A bracketed aside, `(...)` or `[Tag: ...]`, on its own line is its own sentence, not a continuation: today it is joined to the previous sentence (parentheses) or the next (tag) | `parenthesis-in-list-item`, `parenthesis-own-line`, `tag-own-line`; four instances in the corpus | design question | Open an issue with the three cases and ask which behaviour the maintainer wants, before writing code. |
| 2 | An initial chain after a lowercase word, `and R. C. Martin`, does not end a sentence | `initial` | bug candidate: the documentation promises chain protection | Reproduce, then read the initial heuristic (#965 changed it). |
| 3 | German abbreviations, `z. B.`, `d. h.` | `de-abbrev` | missing language | Try the `abbreviations` option first; if it cannot express two-token abbreviations, propose per-language default lists (#966 added English ones). |
| 4 | Corpus residue | a `?` inside a dash aside (`register-derived-constitutive.md`), a parenthesised enumerator `(1)` (`ADR-023-tutorial-rewrite.md`), two unexplained (`schema-pipeline.md`, `ADR.md`) | to investigate; some may be true positives under the strict convention | Reduce each to a fixture case, or discard it. |
| 5 | An initial followed by a number, `J. 2012`, does not end a sentence; a quoted one, `"J." 2012`, neither. It may be ambiguous (`… Washington D.C. 2012 was …`), so the issue asks | `initial-before-number`, `quoted-initial-before-number` | bug candidate or design question; reproduced on rumdl 0.3.4, 0.3.5, 0.3.9 and 0.3.10 | Check whether it is another branch of item 2's heuristic: if so, one issue. Source: [the serie-fabrique-logicielle request](../requests/2026-12-03-rumdl-sentence-rule-from-serie-fabrique-logicielle.md). |

Two findings from the same request that are not items.
`abbreviations` under `[MD013]` extends rumdl's default list (checked on 0.3.4 and 0.3.10: `ref` added, `e.g.` and `i.e.` still recognised), so `ref.` needs no fixture case: a project that cites by `ref.` sets it through `markdown_rules`.
MD041's `front-matter-title = "description"` is ignored on 0.3.4 and honoured on 0.3.10, so there is nothing to file.

## Method, per item

1. A failing case in the fixture, named for what it shows.
2. Search the tracker for the same report.
3. An issue with the case attached, then a pull request with a unit test next to the rule and the case in `tests/`.
4. When released: raise the pinned rumdl in the template, remove the matching expected-failure marker from `tests/test_sentence_rule.py` (a strict expected failure turns red when the case starts passing, which is the reminder).

## Done when

All fixture cases pass at a released version, the corpus residue is empty or explained, and the template pins that version.
Out of scope here: an insert-only checker for the relaxed convention (SemBr rule 4), which is a separate question if the convention is loosened.
