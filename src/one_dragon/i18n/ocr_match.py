"""Match raw OCR lines to Chinese msgids via ``ocr_text()`` and LCS/fuzzy rules."""
from __future__ import annotations

from one_dragon.i18n.ocr_text import ocr_text
from one_dragon.utils import str_utils


def match_ocr_line_to_msgid(
    ocr_line: str,
    msgids: list[str],
    *,
    lcs_percent: float = 0.5,
    difflib_cutoff: float = 0.4,
) -> str | None:
    """Return the msgid from *msgids* that best matches OCR output, or ``None``."""
    idx = match_ocr_line_to_index(
        ocr_line,
        msgids,
        lcs_percent=lcs_percent,
        difflib_cutoff=difflib_cutoff,
    )
    if idx is None:
        return None
    return msgids[idx]


def match_ocr_line_to_index(
    ocr_line: str,
    msgids: list[str],
    *,
    lcs_percent: float = 0.5,
    difflib_cutoff: float = 0.4,
) -> int | None:
    """Return index into *msgids* for the best OCR match, or ``None``."""
    if not ocr_line or not msgids:
        return None

    candidates = [ocr_text(m) for m in msgids]
    for i, display in enumerate(candidates):
        if display and str_utils.find_by_lcs(display, ocr_line, percent=lcs_percent):
            return i

    lcs_idx = str_utils.find_best_match_by_lcs(
        ocr_line,
        candidates,
        lcs_percent_threshold=lcs_percent,
    )
    if lcs_idx is not None:
        return lcs_idx

    difflib_idx = str_utils.find_best_match_by_difflib(
        ocr_line,
        candidates,
        cutoff=difflib_cutoff,
    )
    if difflib_idx is not None:
        display = candidates[difflib_idx]
        if display and str_utils.find_by_lcs(display, ocr_line, percent=lcs_percent):
            return difflib_idx

    return None
