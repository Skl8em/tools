"""A PyMarkdown rule plugin for SemBr rules 4 and 9: a port of markdownlint-rules/sembr-sentence-end.cjs.

Run:  pymarkdown --config <selectively_enable_rules + markdown-tables, front-matter> --add-plugin rule_sembr.py -e SBR001 scan <files>
(`run.sh pymarkdown` does it.) The file name decides the class name (rule_sembr -> RuleSembr) and the id must be `aaannn`.

The heuristic is the .cjs rule's, so that the fixture compares engines, not heuristics.
What differs is how prose is isolated: the .cjs masks code spans, links and autolinks with regular
expressions on source lines; here the parser has already split them into tokens, so the paragraph
text is rebuilt from text tokens, with a filler for each code span, link text and autolink.
"""

import re
from typing import List, Optional

from pymarkdown.general.parser_helper import ParserHelper
from pymarkdown.plugin_manager.plugin_details import PluginDetailsV3
from pymarkdown.plugin_manager.plugin_scan_context import PluginScanContext
from pymarkdown.plugin_manager.rule_plugin import RulePlugin
from pymarkdown.tokens.markdown_token import MarkdownToken

CLOSERS = "\"')]”’»*_"
OPENERS = "`“\"'«*_"
BOUNDARY = re.compile("[.!?][" + re.escape(CLOSERS) + "]*\\s+")

ABBREVIATIONS = {
    # English
    "e.g", "i.e", "cf", "vs", "etc", "al", "ibid", "no", "nos", "dr", "mr", "mrs", "ms", "st", "fig", "figs",
    "eq", "ch", "pp", "vol", "approx", "ph.d", "u.s", "a.k.a", "prof", "sec", "ca", "resp", "incl", "jr", "sr",
    # French
    "mme", "mlle", "mm", "pr", "av", "bd", "env", "chap", "éd", "p.ex", "c.-à-d", "s.v.p",
    # German
    "bzw", "usw", "vgl", "abb", "nr", "hr", "fr", "ggf", "inkl", "evtl", "sog", "bspw", "ff", "zzgl", "mio", "mrd",
}  # fmt: skip


def _opens_sentence(char: str) -> bool:
    return char.isupper() or char in OPENERS


def _ends_abbreviation(before: str) -> bool:
    token = re.sub(r"^[\s\S]*?([^\s(\[\"“'«*_`]+)$", r"\1", before)
    word = re.sub(r"\.$", "", re.sub(r"^[*_]+", "", token)).lower()
    return word in ABBREVIATIONS or (len(word) == 1 and word.isalpha()) or word.isdigit()


def _closes_bracket(before: str, closers: str) -> bool:
    return any(close in closers and before.count(open_) > before.count(close) for open_, close in (("(", ")"), ("[", "]")))


def two_sentences(text: str) -> int:
    """Column (0-based) where the second sentence starts on a line, or -1."""
    for match in BOUNDARY.finditer(text):
        if match.end() >= len(text) or not _opens_sentence(text[match.end()]):
            continue
        before = text[: match.start() + 1]
        if _closes_bracket(before, match.group(0)):
            continue
        if text[match.start()] != "." or not _ends_abbreviation(before):
            return len(match.group(0).rstrip()) + match.start()
    return -1


class RuleSembr(RulePlugin):
    """SemBr 4 (two sentences on one line) and 9 (a break inside a hyphenated word)."""

    def __init__(self) -> None:
        super().__init__()
        self.__paragraph: Optional[MarkdownToken] = None
        self.__parts: List[str] = []
        self.__link_depth = 0

    def get_details(self) -> PluginDetailsV3:
        return PluginDetailsV3(
            plugin_name="sembr-sentence-end",
            plugin_id="SBR001",
            plugin_enabled_by_default=False,
            plugin_description="Semantic line breaks: a break after each sentence, none inside a hyphenated word",
            plugin_version="0.0.1",
            plugin_url="https://sembr.org",
        )

    def starting_new_file(self) -> None:
        self.__paragraph = None
        self.__parts = []
        self.__link_depth = 0

    def __filler(self, text: str) -> str:
        return "".join("\n" if c == "\n" else "x" for c in text)

    def next_token(self, context: PluginScanContext, token: MarkdownToken) -> None:
        if token.is_paragraph:
            self.__paragraph, self.__parts, self.__link_depth = token, [], 0
        elif self.__paragraph is None:
            return
        elif token.is_paragraph_end:
            self.__check(context)
            self.__paragraph = None
        elif token.is_inline_link or token.is_inline_image:
            self.__link_depth += 1
            self.__parts.append("[")
        elif token.is_inline_link_end:
            self.__link_depth = max(self.__link_depth - 1, 0)
            self.__parts.append("]")
        elif token.is_inline_code_span:
            self.__parts.append("`x`")  # the backticks open a sentence, as in the .cjs rule
        elif token.is_inline_autolink or token.is_inline_raw_html:
            self.__parts.append("<x>")
        elif token.is_inline_hard_break:
            self.__parts.append("\n")
        elif token.is_text:
            # The parser wraps characters such as `"` in replacement markers; undo them.
            text = ParserHelper.remove_all_from_text(token.token_text, True)  # type: ignore[attr-defined]
            self.__parts.append(self.__filler(text) if self.__link_depth else text)

    def __check(self, context: PluginScanContext) -> None:
        assert self.__paragraph is not None
        lines = "".join(self.__parts).split("\n")
        for i, line in enumerate(lines):
            text = line.rstrip()
            column = two_sentences(text)
            if column >= 0:
                self.report_next_token_error(
                    context, self.__paragraph, "Two sentences on one line: break after the first (SemBr rule 4).",
                    line_number_delta=i, column_number_delta=-(column + 1),
                )  # fmt: skip
            following = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if re.search(r"[^\W\d_]-$", text) and following[:1].isalpha():
                self.report_next_token_error(
                    context, self.__paragraph, "Line break inside a hyphenated word (SemBr rule 9).",
                    line_number_delta=i, column_number_delta=-max(len(text), 1),
                )  # fmt: skip
