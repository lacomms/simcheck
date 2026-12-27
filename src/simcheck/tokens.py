"""Token filter and normalizer, exactly the manuscript procedure (plus D9 for f-strings)."""

import io
import keyword
import tokenize

from simcheck.models import TokenList

DROP = {tokenize.COMMENT, tokenize.NL, tokenize.ENCODING, tokenize.ENDMARKER}  # step 2a


def normalize_text(text: str) -> tuple[TokenList, list[int]]:
    """Return (T', lines): normalized tokens and the 1-based source line of each token.

    Raises tokenize.TokenError or IndentationError if the text cannot be tokenized.
    """
    out: TokenList = []
    lines: list[int] = []
    fstring_depth = 0
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        kind = tok.type
        if kind == tokenize.FSTRING_START:  # D9: one whole f-string becomes one STR
            fstring_depth += 1
            if fstring_depth == 1:
                out.append("STR")
                lines.append(tok.start[0])
            continue
        if kind == tokenize.FSTRING_END:
            fstring_depth -= 1
            continue
        if fstring_depth > 0 or kind in DROP:  # steps 1 and 2a
            continue
        if kind == tokenize.NAME:  # step 2b
            label = tok.string if keyword.iskeyword(tok.string) else "ID"
        elif kind == tokenize.NUMBER:  # step 2c
            label = "NUM"
        elif kind == tokenize.STRING:  # step 2d
            label = "STR"
        elif kind in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):  # step 2e
            label = tokenize.tok_name[kind]
        else:  # OP and anything else: keep the text
            label = tok.string
        out.append(label)  # step 2f
        lines.append(tok.start[0])
    return out, lines  # step 4; L = len(out) (step 3)
