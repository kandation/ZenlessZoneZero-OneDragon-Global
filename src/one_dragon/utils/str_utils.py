import difflib
import re
from typing import Optional, List, Tuple

from one_dragon.utils.i18_utils import gt

_WITH_CHINESE_PATTERN = re.compile(r'[\u4e00-\u9fff]+')


def find(source: str, target: str, ignore_case: bool = False) -> int:
    """
    find 
    :param source: 
    :param target: 
    :param ignore_case: 
    :return:
    """
    if source is None or target is None:
        return -1
    if ignore_case:
        return source.lower().find(target.lower())
    else:
        return source.find(target)


def find_by_lcs(source: str, target: str, percent: float = 0.3,
                ignore_case: bool = True) -> bool:
    """
    Determine if strings have a containment relationship based on LCS length and a threshold.
    Used for matching OCR results with targets.
    :param source: OCR target
    :param target: OCR result
    :param percent: Percentage of source length the LCS must occupy
    :param ignore_case: Whether to ignore case
    :return: Whether source is contained in target
    """
    if source is None or target is None or len(source) == 0 or len(target) == 0:
        return False
    source_usage = source.lower() if ignore_case else source
    target_usage = target.lower() if ignore_case else target

    common_length = longest_common_subsequence_length(source_usage, target_usage)

    return common_length >= len(source) * percent


def longest_common_subsequence_length(str1: str, str2: str) -> int:
    """
    :param str1:
    :param str2:
    :return:
    """
    m = len(str1)
    n = len(str2)

    # See code.
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    # See code.
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if str1[i - 1] == str2[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])

    return dp[m][n]


def get_positive_digits(v: str, err: Optional[int] = None) -> Optional[int]:
    """
    :param v: 
    :param err: 
    :return:
    """
    try:
        return int(remove_not_digit(v))
    except Exception:
        return err


def get_positive_float(v: str, err: Optional[int] = None) -> Optional[float]:
    """
    :param v: 
    :param err: 
    :return:
    """
    try:
        fix = re.sub(r'[^\d.]+', '', v)
        return float(fix)
    except Exception:
        return err


def remove_not_digit(v: str) -> str:
    """
    :param v:
    :return:
    """
    return re.sub(r"\D", "", v)


def find_best_match_by_lcs(word: str, target_word_list: List[str],
                           lcs_percent_threshold: Optional[float] = None) -> Optional[int]:
    """
    Find the target word with the highest LCS ratio from a list.
    :param word: Candidate word
    :param target_word_list: List of target words
    :param lcs_percent_threshold: Required LCS threshold
    :return: Index of the best matching target word
    """
    target_idx: Optional[int] = None
    target_lcs_percent: Optional[float] = None

    for idx, target_word in enumerate(target_word_list):
        lcs = longest_common_subsequence_length(word, target_word)
        if lcs == 0:  # See code.
            continue
        lcs_percent = lcs * 1.0 / len(target_word)
        if lcs_percent_threshold is not None and lcs_percent < lcs_percent_threshold:
            continue
        if target_idx is None or lcs_percent > target_lcs_percent:
            target_idx = idx
            target_lcs_percent = lcs_percent

    return target_idx


def find_best_match_by_difflib(word: str, target_word_list: List[str], cutoff=0.6) -> Optional[int]:
    """
    Find the index of the most similar word in a target list using difflib.
    :param word:
    :param target_word_list:
    :return:
    """
    results = difflib.get_close_matches(word, target_word_list, n=1, cutoff=cutoff)
    if results is not None and len(results) > 0:
        return target_word_list.index(results[0])
    else:
        return None


def find_in_list_with_fuzzy(target: str, word_list: list[str], cutoff: float = 0.6) -> int | None:
    """
    Exact match first, fallback to fuzzy match, return index in list.
    """
    # See code.
    if target in word_list:
        return word_list.index(target)
    # See code.
    return find_best_match_by_difflib(target, word_list, cutoff=cutoff)


def find_most_similar(str_list1: List[str], str_list2: List[str]) -> Tuple[Optional[int], Optional[int]]:
    """
    :param str_list1:
    :param str_list2:
    :return:
    """
    for str1 in str_list1:
        str2_results = difflib.get_close_matches(str1, str_list2, n=1)
        if str2_results is None or len(str2_results) == 0:
            continue

        str2 = str2_results[0]

        str1_results = difflib.get_close_matches(str2, str_list1, n=1)
        if str1_results is None or len(str1_results) == 0 or str1_results[0] != str1:
            continue

        return (str_list1.index(str1_results[0]), str_list2.index(str2_results[0]))

    return (None, None)


def with_chinese(s: str) -> bool:
    """
    Check if a string contains Chinese characters
    """
    return _WITH_CHINESE_PATTERN.search(s) is not None


def levenshtein_distance(s1: str, s2: str) -> int:
    """
    Levenshtein
    """
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)

    if len(s2) == 0:
        return len(s1)

    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row

    return previous_row[-1]


def find_best_match_by_similarity(
    ocr_text: str,
    target_texts: List[str],
    threshold: float = 0.5
) -> Tuple[Optional[str], float]:
    """
    Find the most similar text to OCR text from a target list based on edit distance.
    :param ocr_text: Text recognized by OCR
    :param target_texts: List of target texts
    :param threshold: Similarity threshold above which the match is considered valid
    :return: (best matching text, similarity score)
    """
    if not ocr_text or not target_texts:
        return None, 0.0

    best_match = None
    highest_score = -1.0

    for target in target_texts:
        if not target:
            continue
        distance = levenshtein_distance(ocr_text, target)
        max_len = max(len(ocr_text), len(target))
        if max_len == 0:
            score = 1.0 if distance == 0 else 0.0
        else:
            score = 1.0 - (distance / max_len)

        if score > highest_score:
            highest_score = score
            best_match = target

    if highest_score >= threshold:
        return best_match, highest_score
    else:
        return None, highest_score


def is_target_after_ocr_list(
        target_cn: str,
        order_cn_list: list[str],
        ocr_result_list: list[str],
        gt_mode: str = 'game',
        cutoff: float = 0.6,
) -> bool:
    """
    Determine if the target string appears after the currently recognized text list based on a known ordered list.

    Usually used to find the position of a target instance among a set of instances.

    Args:
        target_cn: Target string
        order_cn_list: Known ordered list
        ocr_result_list: List of texts recognized from the current screen
        gt_mode: Multi-language mode
        cutoff: Similarity threshold

    Returns:
        bool: Whether the target string appears after the currently recognized text list
    """
    found_target: bool = False  # See code.
    found_before_target: bool = False  # See code.

    for order_cn in order_cn_list:
        if target_cn == order_cn:
            found_target = True
            break

        if find_in_list_with_fuzzy(gt(order_cn, gt_mode), ocr_result_list, cutoff=cutoff) is not None:
            found_before_target = True

    return found_target and found_before_target

def remove_whitespace(v: str | None) -> str:
    """
    :param v: 
    :return:
    """
    if v is None:
        return ""

    # See code.
    return re.sub(r'\s', '', v)
