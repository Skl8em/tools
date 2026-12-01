// A markdownlint rule for the one part of Semantic Line Breaks that a machine can check
// (https://sembr.org, rules 4 and 9):
//
//   4. A semantic line break MUST occur after a sentence (. ! ?)
//        -> two sentences on one line are flagged;
//   9. A semantic line break MUST NOT occur within a hyphenated word
//        -> a line ending in `word-` that continues with a word is flagged.
//
// Breaks after clauses (rule 5, SHOULD) and anywhere else stay with the author: a sentence
// split across lines is fine. The fixer, if one is written, may only insert breaks.
//
// It reads prose only: paragraphs, including those in lists and quotes; never code blocks,
// tables, headings or front matter. Code spans, link text and destinations are masked before a
// line is read. Sentence ends are found by a heuristic, tuned to prefer a miss to a false
// positive (an error list nobody trusts is ignored): abbreviations (English, French, German)
// and initials do not end a sentence, and a sentence in brackets (`(...)`, `[...]`) may follow
// another on the same line.
//
// The specification is docs/proposals/sentence-fixture in https://github.com/Skl8em/tools:
// one case per file, the file name gives the verdict.
"use strict";

// What may close a sentence after its period, and what may open the next one. Emphasis markers
// are transparent on both sides: `**Stop here.** Next` has a break to make. A bracket or a
// parenthesis opening the next sentence is deliberately not an opener (see above).
const CLOSERS = "\"')\\]”’»*_";
const OPENERS = "\\p{Lu}`“\"'«*_";
const BOUNDARY = new RegExp("[.!?][" + CLOSERS + "]*\\s+(?=[" + OPENERS + "])", "u");

// Words that end in a period without ending a sentence, lower case, without the final period.
const ABBREVIATIONS = new Set([
  // English
  "e.g", "i.e", "cf", "vs", "etc", "al", "ibid", "no", "nos", "dr", "mr", "mrs", "ms", "st", "fig", "figs",
  "eq", "ch", "pp", "vol", "approx", "ph.d", "u.s", "a.k.a", "prof", "sec", "ca", "resp", "incl", "jr", "sr",
  // French
  "mme", "mlle", "mm", "pr", "av", "bd", "env", "chap", "éd", "p.ex", "c.-à-d", "s.v.p",
  // German
  "bzw", "usw", "vgl", "abb", "nr", "hr", "fr", "ggf", "inkl", "evtl", "sog", "bspw", "ff", "zzgl", "mio", "mrd",
]);

// Everything that is not prose on a line, replaced by filler of the same length (so a column in
// the masked line is a column in the real one): code spans, then links (text and destination),
// then autolinks. The delimiters stay, the content inside cannot end a sentence.
function mask(line) {
  const fill = (open, close, character) => (match) =>
    open + character.repeat(Math.max(match.length - open.length - close.length, 0)) + close;
  return line
    .replace(/(`+)[^`]*?\1/g, (match, ticks) => fill(ticks, ticks, "c")(match))
    .replace(/!?\[[^\]]*\]\([^)]*\)/g, fill("[", "]", "l"))
    .replace(/<[^>\s]+>/g, fill("<", ">", "u"));
}

// A list marker or quote marker is not part of the sentence.
function prose(line) {
  return line.replace(/^\s*(?:>\s?)*(?:(?:[-*+]|\d+[.)])\s+)?/, (marker) => " ".repeat(marker.length));
}

// Does the text up to and including this period end an abbreviation, an initial or a number?
function endsAbbreviation(before) {
  const token = before.replace(/[\s\S]*?([^\s(\["“'«*_`]+)$/, "$1");
  const word = token.replace(/^[*_]+/, "").replace(/\.$/, "").toLowerCase();
  return ABBREVIATIONS.has(word) || /^\p{L}$/u.test(word) || /^\d+$/.test(word);
}

// A sentence that ends by closing a bracket opened on the same line, `[Tag: ...]` or `(...)`, is an
// aside: the next sentence may follow it on the line.
function closesBracket(before, closers) {
  const count = (text, character) => text.split(character).length - 1;
  return [["(", ")"], ["[", "]"]].some(
    ([open, close]) => closers.includes(close) && count(before, open) > count(before, close),
  );
}

function twoSentences(text) {
  const boundary = new RegExp(BOUNDARY.source, "gu");
  let match;
  while ((match = boundary.exec(text)) !== null) {
    const before = text.slice(0, match.index + 1);
    if (closesBracket(before, match[0])) {
      continue;
    }
    if (text[match.index] !== "." || !endsAbbreviation(before)) {
      return match.index + match[0].trimEnd().length;
    }
  }
  return -1;
}

module.exports = {
  names: ["sembr-sentence-end", "SEMBR001"],
  description: "Semantic line breaks: a break after each sentence, none inside a hyphenated word",
  tags: ["sentences", "line_length"],
  parser: "markdownit",
  function: (params, onError) => {
    const tokens = (params.parsers && params.parsers.markdownit && params.parsers.markdownit.tokens) || [];
    for (const token of tokens) {
      if (token.type !== "paragraph_open" || !token.map) {
        continue;
      }
      const [start, end] = token.map; // 0-based, end exclusive
      for (let i = start; i < end; i++) {
        const line = (params.lines[i] || "").replace(/\s+$/, "");
        const text = prose(mask(line));
        const column = twoSentences(text);
        if (column >= 0) {
          onError({
            lineNumber: i + 1,
            detail: "Two sentences on one line: break after the first (SemBr rule 4).",
            range: [column + 1, 1],
          });
        }
        const next = i + 1 < end ? prose(mask(params.lines[i + 1] || "")).trim() : "";
        if (/\p{L}-$/u.test(text) && /^\p{L}/u.test(next)) {
          onError({
            lineNumber: i + 1,
            detail: "Line break inside a hyphenated word (SemBr rule 9).",
            range: [line.length, 1],
          });
        }
      }
    }
  },
};
