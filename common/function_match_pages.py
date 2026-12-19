# 相似页匹配

from typing import Dict, List, Optional

import lzytools_image

from common.class_comic import ComicInfoBase
from common.class_match_page_result import MatchResult

# pHash 共 144 位，汉明距离不超过 15 视为相似（约 10% 的差异）
HASH_DISTANCE_THRESHOLD = 15


def match_pages(comic_info_1: ComicInfoBase, comic_info_2: ComicInfoBase) -> Dict[int, int]:
    """匹配两本漫画相似的页面

    :return: key 为漫画 1 的页码，value 为漫画 2 的页码，页码均从 1 开始
    """
    # 先尝试按文件大小匹配；只有一侧页面被全部匹配时才采用该结果
    size_matches = match_pages_by_filesize(comic_info_1, comic_info_2)
    if size_matches is not None:
        return size_matches

    # 文件大小匹配不完整时，再按图片 hash 匹配
    return match_pages_by_hash(comic_info_1, comic_info_2)


def match_pages_by_filesize(comic_info_1: ComicInfoBase,
                            comic_info_2: ComicInfoBase) -> Optional[Dict[int, int]]:
    """根据图片大小匹配两本漫画相似的页面

    :return: 匹配表；只要有一侧的全部页面都被匹配就返回结果，否则返回 None
    """
    sizes_1 = list(comic_info_1.calc_all_pages_filesize().values())
    sizes_2 = list(comic_info_2.calc_all_pages_filesize().values())

    page_matches = _build_matches_by_size(sizes_1, sizes_2)
    if _is_complete_match(page_matches, comic_info_1.page_count, comic_info_2.page_count):
        return page_matches
    return None


def _build_matches_by_size(sizes_1: List[int], sizes_2: List[int]) -> Dict[int, int]:
    """为漫画 1 的每页找到漫画 2 中大小相同的首页，建立页码对应表。"""
    size_to_page_2 = _build_first_page_by_size(sizes_2)

    page_matches = {}
    for page_1, size_1 in enumerate(sizes_1, start=1):
        if size_1 in size_to_page_2:
            page_matches[page_1] = size_to_page_2[size_1]
    return page_matches


def _build_first_page_by_size(sizes: List[int]) -> Dict[int, int]:
    """记录每种文件大小第一次出现的页码，页码从 1 开始。"""
    size_to_page = {}
    for page_number, size in enumerate(sizes, start=1):
        if size not in size_to_page:
            size_to_page[size] = page_number
    return size_to_page


def _is_complete_match(page_matches: Dict[int, int], page_count_1: int, page_count_2: int) -> bool:
    """只要漫画 1 或漫画 2 的全部页面都被匹配，就认为匹配结果可用"""
    if len(page_matches) == page_count_1:
        return True
    return len(set(page_matches.values())) == page_count_2


def match_pages_by_hash(comic_info_1: ComicInfoBase, comic_info_2: ComicInfoBase) -> Dict[int, int]:
    """根据图片 hash 匹配两本漫画相似的页面

    每页取汉明距离最小的候选页；没有相似页时不加入匹配表。
    """
    hashes_1 = list(comic_info_1.calc_all_pages_hash().values())
    hashes_2 = list(comic_info_2.calc_all_pages_hash().values())

    page_matches = {}
    for page_1, hash_1 in enumerate(hashes_1, start=1):
        page_2 = _find_best_hash_page(hashes_2, hash_1)
        if page_2 is not None:
            page_matches[page_1] = page_2
    return page_matches


def _find_best_hash_page(hashes_2: List[str], hash_1: str) -> Optional[int]:
    """在漫画 2 中找到与指定 hash 最接近的页码；没有相似页则返回 None。"""
    best_page = None
    best_distance = None
    for page_2, hash_2 in enumerate(hashes_2, start=1):
        # 跳过空 hash，汉明距离无法计算时（位数不一致返回False）也跳过
        if not hash_1 or not hash_2:
            continue
        distance = lzytools_image.calc_hash_hamming_distance(hash_1, hash_2)
        if isinstance(distance, bool) or distance > HASH_DISTANCE_THRESHOLD:
            continue
        if best_distance is None or distance < best_distance:
            best_distance = distance
            best_page = page_2
    return best_page


def check_match_result(comic_info_1: ComicInfoBase, comic_info_2: ComicInfoBase,
                       similar_pages: Dict[int, int]):
    """检查相似页匹配结果

    :param similar_pages: key 为漫画 1 的页码，value 为漫画 2 的页码，页码均从 1 开始
    """
    page_count_1 = comic_info_1.page_count
    page_count_2 = comic_info_2.page_count
    pages_1 = list(similar_pages.keys())
    pages_2 = list(similar_pages.values())

    if page_count_1 == page_count_2:
        return _check_same_page_count(page_count_1, similar_pages, pages_1, pages_2)
    return _check_different_page_count(page_count_1, page_count_2, pages_1, pages_2)


def _check_same_page_count(page_count: int, similar_pages: Dict[int, int],
                           pages_1: List[int], pages_2: List[int]):
    """页数相同时，区分完全匹配、页码错误、缺页和未知情况。"""
    if not _is_same_matched_pages(pages_1, pages_2):
        return _create_unknown_result(page_count, page_count, pages_1, pages_2)

    if not _is_all_pages_matched(pages_1, page_count):
        # 两侧的匹配页码一致，但都缺少部分页面
        missing_pages = _get_missing_pages(page_count, pages_1)
        result = MatchResult.SameCountButWrongPage()
        result.wrong_pages_comic_1 = missing_pages
        result.wrong_pages_comic_2 = list(missing_pages)
        return result

    wrong_pages = _get_wrong_number_pages(similar_pages)
    if not wrong_pages:
        return MatchResult.OneToOne()

    result = MatchResult.SameCountButWrongPageNumber()
    result.wrong_pages_comic_1 = wrong_pages
    result.wrong_pages_comic_2 = list(wrong_pages)
    return result


def _is_same_matched_pages(pages_1: List[int], pages_2: List[int]) -> bool:
    """两侧已匹配的页码是否一致（pages_1 本身按升序排列）。"""
    return pages_1 == sorted(pages_2)


def _is_all_pages_matched(pages_1: List[int], page_count: int) -> bool:
    """漫画 1 的所有页面是否都已出现在匹配表中。"""
    return len(set(pages_1)) == page_count


def _get_wrong_number_pages(similar_pages: Dict[int, int]) -> List[int]:
    """返回两侧页码不一致的漫画 1 页码。"""
    wrong_pages = []
    for page_1, page_2 in similar_pages.items():
        if page_1 != page_2:
            wrong_pages.append(page_1)
    return wrong_pages


def _check_different_page_count(page_count_1: int, page_count_2: int,
                                pages_1: List[int], pages_2: List[int]):
    """页数不同时，判断是否存在一侧缺页。"""
    if not _is_ordered(pages_1) or not _is_ordered(pages_2):
        return _create_unknown_result(page_count_1, page_count_2, pages_1, pages_2)
    if len(pages_1) != len(set(pages_2)):
        return _create_unknown_result(page_count_1, page_count_2, pages_1, pages_2)

    missing_1 = _get_missing_pages(page_count_1, pages_1)
    missing_2 = _get_missing_pages(page_count_2, pages_2)

    if page_count_1 > page_count_2:
        if not missing_2:
            # 漫画 2 的页面全部被匹配，漫画 1 有多余页
            result = MatchResult.LossPageComic2()
            result.wrong_pages_comic_1 = missing_1
            return result
    else:
        if not missing_1:
            # 漫画 1 的页面全部被匹配，漫画 2 有多余页
            result = MatchResult.LossPageComic1()
            result.wrong_pages_comic_2 = missing_2
            return result

    return _create_unknown_result(page_count_1, page_count_2, pages_1, pages_2)


def _is_ordered(pages: List[int]) -> bool:
    """页码是否按升序排列。"""
    return pages == sorted(pages)


def _get_missing_pages(page_count: int, matched_pages: List[int]) -> List[int]:
    """返回从 1 到 page_count 中未被匹配的页码。"""
    missing_pages = []
    for page_index in range(1, page_count + 1):
        if page_index not in matched_pages:
            missing_pages.append(page_index)
    return missing_pages


def _create_unknown_result(page_count_1: int, page_count_2: int,
                           pages_1: List[int], pages_2: List[int]):
    """构造未知结果，并记录两侧各自未匹配的页码。"""
    result = MatchResult.Unknown()
    result.wrong_pages_comic_1 = _get_missing_pages(page_count_1, pages_1)
    result.wrong_pages_comic_2 = _get_missing_pages(page_count_2, pages_2)
    return result
