# rumdl's sentence rule: two false positives met in serie-fabrique-logicielle

From: serie-fabrique-logicielle (GitLab, `foundation-of-software/theory-crafting/series-building-software`), adopting the template at v0.7.0 on 2026-12-03, branch `adopt-tools`.
For: the [sentence fixture](../proposals/sentence-fixture) and the [rumdl upstream plan](../plans/rumdl-upstream.md).
Measured with rumdl 0.3.4 (the `x86_64-darwin` pin) and the fixture's own `rumdl.toml`; not run on 0.3.5.

## 1. An initial followed by a number ends a sentence

The text cites an author OpenAlex records as "J.", by author and year.
rumdl flags every such line as two sentences, and `rumdl check --fix` splits it after `"J."`.

Where it fails, at commit `b26dfbb94e06` (before the adoption):

- `proposals/applied/2026-11-13-symmetry-naur-and-tacit-knowledge-cells.md:19` and `:100`
- `reviews/evidence-in-software-engineering/grid.md:267`
- `reviews/evidence-in-software-engineering/review.md:686`
- `reviews/evidence-in-software-engineering/search-log.md:513`

Reworded to `"J." (2012)` in commit `03394a2d8fe5`, which passes.

The quotes do not matter: both cases below are flagged.
Proposed fixture cases, each verified to fail on 0.3.4:

`accept-initial-before-number.md`

```markdown
# accept-initial-before-number

The candidates are Wyssusek 2007 and J. 2012, which adds Lakatos to Naur.
```

`accept-quoted-initial-before-number.md`

```markdown
# accept-quoted-initial-before-number

The candidates are Wyssusek 2007 and "J." 2012, which adds Lakatos to Naur.
```

Close to item 2 of the plan (`and R. C. Martin`), but the word after the initial is a number, not a capitalised name, so it may be a different branch of the initial heuristic [to verify when reading it].
A sentence can genuinely end on an initial followed by a year (`… Washington D.C. 2012 was …`), so the maintainer may call it ambiguous: the issue should ask, as item 1 does.

## 2. `ref.` is not a known abbreviation

`(ref. 10, March 2017)` is flagged as a sentence end at `reviews/evidence-in-software-engineering/grid.md:335` (same commit); reworded to `(reference 10, …)`.
Not a bug: `abbreviations = ["ref"]` under `[MD013]` makes the line pass (verified).
Two possible uses here, for the owner to choose: a fixture case `accept-abbrev-ref.md`, if `ref.` should be in rumdl's default list (#966 added English ones), or nothing, leaving it to a project's `markdown_rules` answer.
Whether `abbreviations` extends the default list or replaces it was not checked [to verify before recommending the answer].

## 3. MD041's `front-matter-title` seems to ignore its value

Not a sentence-rule issue, noted because it cost time.
`rumdl config --defaults` shows `front-matter-title = "title"`.
Set to `"description"`, or to the regex `^\s*description\s*[:=]`, a file whose front matter has only `description:` is still flagged; a file with a `title:` key passes in every case.
So 0.3.4 behaves as if the option were fixed to `title` [to verify against https://rumdl.dev/md041/ before filing].
serie-fabrique-logicielle turned MD041 off (`markdown_rules: {MD041: false}`) because Claude Code's agent and command files have a `description` and no `title`; it will add a `title` instead, so it needs nothing from the template here.
