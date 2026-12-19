# 子线程-对比漫画信息
import itertools
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict
from typing import List

import lzytools
import lzytools_image

from common.class_comic import ComicInfoBase
from common.class_config import TYPES_HASH_ALGORITHM, TYPES_ENHANCE_ALGORITHM, FileType
from common.class_runtime import TypeRuntimeInfo
from thread.thread_pattern import ThreadPattern

# 纯色图片的 hash 中 0 的占比过高或过低，均不参与匹配
MIN_ZERO_RATIO = 0.1
MAX_ZERO_RATIO = 0.9
# 相近页数的允许差异比例（以页数较少的一本为基准）
PAGE_COUNT_DIFF_RATIO = 0.2
# 估算 hash 中 0 的个数的有效范围时，取汉明距离阈值的一半
ZERO_COUNT_MARGIN_RATIO = 0.5


class ThreadCompareComic(ThreadPattern):
    """子线程-对比漫画信息"""

    def __init__(self):
        super().__init__()
        self.step_index = 6
        self.step_info = '对比漫画相似度'

        # 需要匹配的漫画信息类列表
        self.comic_info_list: List[ComicInfoBase] = []
        # 匹配到的相似漫画组列表
        self.similar_comic_info_groups: List[List[ComicInfoBase]] = []

        # 用于 hash 匹配的字典，键为虚拟图片路径，值为 3 种图片 hash * 3 种长度的字典
        self.cache_image_hash_dict: Dict[str, Dict[str, str]] = dict()
        # 是否匹配缓存数据
        self.is_match_cache = False
        # 是否仅匹配相近页数的漫画
        self.is_match_near_page_count = False
        # 缓存中的漫画信息类列表（如果需要匹配缓存数据）
        self.cache_comic_info_list: List[ComicInfoBase] = []
        # 提取的图片数量
        self.extract_pages_count = 0
        # 匹配的 hash 值类型
        self.hash_type: TYPES_HASH_ALGORITHM = None
        # 匹配的 hash 值长度
        self.hash_length: int = 64
        # 判断 hash 值相似时的汉明距离阈值
        self.hamming_distance: int = 10
        # 是否仅匹配相同父目录
        self.is_match_same_parent_dir: bool = False
        # 匹配的父目录层级
        self.parent_dir_level: int = 0
        # 是否使用增强算法再次校验（预留参数，暂未参与对比逻辑）
        self.is_use_enhance_algorithm: bool = False
        # 增强算法类型（预留参数，暂未参与对比逻辑）
        self.enhance_algorithm_type: TYPES_ENHANCE_ALGORITHM = None

    def initialize(self):
        """初始化"""
        super().initialize()
        self.comic_info_list = []
        self.similar_comic_info_groups = []
        self.cache_image_hash_dict = dict()
        self.is_match_cache = False
        self.is_match_near_page_count = False
        self.cache_comic_info_list = []
        self.extract_pages_count = 0
        self.hash_type = None
        self.hash_length = 64
        self.hamming_distance = 10
        self.is_match_same_parent_dir = False
        self.parent_dir_level = 0
        self.is_use_enhance_algorithm = False
        self.enhance_algorithm_type = None

    # ---------- 参数设置 ----------

    def get_similar_groups(self):
        """获取匹配到的相似漫画组列表"""
        return self.similar_comic_info_groups

    def set_comic_info_list(self, comic_info_list: List[ComicInfoBase]):
        """设置需要匹配的漫画信息类列表"""
        self.comic_info_list = comic_info_list

    def set_is_match_cache(self, is_enable: bool):
        """设置是否匹配缓存数据"""
        self.is_match_cache = is_enable

    def set_is_match_near_page_count(self, is_enable: bool):
        """设置是否仅匹配相近页数的漫画"""
        self.is_match_near_page_count = is_enable

    def set_cache_comic_info_list(self, cache_comic_info_list: List[ComicInfoBase]):
        """设置缓存中的漫画信息类列表"""
        self.cache_comic_info_list = cache_comic_info_list

    def set_extract_pages(self, extract_pages_count: int):
        """设置提取的图片数量"""
        self.extract_pages_count = extract_pages_count

    def set_hash_type(self, hash_type: TYPES_HASH_ALGORITHM):
        """设置匹配的 hash 值类型"""
        self.hash_type = hash_type

    def set_hash_length(self, hash_length: int):
        """设置匹配的 hash 值长度"""
        self.hash_length = hash_length

    def set_hamming_distance(self, hamming_distance: int):
        """设置判断 hash 值相似时的汉明距离阈值"""
        self.hamming_distance = hamming_distance

    def set_image_hash_dict(self, image_hash_dict: Dict[str, Dict[str, str]]):
        """设置用于 hash 匹配的字典，键为虚拟图片路径，值为 3 种图片 hash * 3 种长度的字典"""
        self.cache_image_hash_dict = image_hash_dict

    def set_is_match_same_parent_dir(self, is_enable: bool):
        """设置是否仅匹配相同父目录"""
        self.is_match_same_parent_dir = is_enable

    def set_parent_dir_level(self, parent_dir_level: int):
        """设置匹配的父目录层级"""
        self.parent_dir_level = parent_dir_level

    def set_is_enhance_algorithm(self, is_enable: bool):
        """设置是否使用增强算法再次校验"""
        self.is_use_enhance_algorithm = is_enable

    def set_enhance_algorithm(self, enhance_algorithm_type: TYPES_ENHANCE_ALGORITHM):
        """设置增强算法类型"""
        self.enhance_algorithm_type = enhance_algorithm_type

    # ---------- 线程入口 ----------

    def run(self):
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始对比漫画相似度')
        print(f'启动线程池 对比漫画相似度，线程数量：{self.max_workers}')

        total_comic = len(self.comic_info_list)
        print('漫画总数', total_comic)
        if total_comic == 0:
            self._finish_compare()
            return

        # note 直接生成的漫画信息类和从数据库中读取的漫画信息类不是同一个对象，所以在勾选匹配缓存选项的情况下，
        # note 会导致漫画信息类与其自身进行匹配并判断为相似，最终导致相似结果中出现相同文件路径的两个不同项目，
        # note 需要在后续判断时做一次筛选来处理这问题

        # 预处理漫画信息类
        self.preprocess_comic_info()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '预处理漫画信息类')

        similar_groups = self._compare_all_comics(total_comic)
        self.similar_comic_info_groups = self._merge_similar_groups(similar_groups)
        self._finish_compare()

    def _compare_all_comics(self, total_comic: int):
        """使用线程池对比所有漫画，返回两两匹配得到的相似漫画组列表"""
        similar_groups = []
        completed_count = 0

        executor = ThreadPoolExecutor(max_workers=self.max_workers)
        try:
            # 提交任务，记录每个任务对应的漫画信息类
            futures = {executor.submit(self._compare, comic): comic for comic in self.comic_info_list}

            for future in as_completed(futures):
                if self._is_stop:
                    break

                comic = futures[future]
                try:
                    similar_group = future.result()
                except Exception as e:
                    self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, f'对比{comic.filepath}失败：{str(e)}')
                    continue

                if similar_group:
                    similar_groups.append(similar_group)
                completed_count += 1
                self.SignalRate.emit(f'{completed_count}/{total_comic}')
        finally:
            # 停止时取消尚未开始的任务；已开始的任务等待其完成
            executor.shutdown(wait=True, cancel_futures=self._is_stop)

        return similar_groups

    def _merge_similar_groups(self, similar_groups):
        """把两两匹配的相似组合并成互不相交的相似组，并转换回漫画信息类"""
        # 先统一转换为文件路径，再合并有交集的项目
        groups_filepath = [[comic.filepath for comic in group] for group in similar_groups]
        groups_filepath_merged = lzytools.common.merge_intersection_item(groups_filepath)

        # 路径到漫画信息类的映射：先放入缓存列表，再用当前列表覆盖，保证自匹配时保留当前漫画信息类
        comic_info_by_path = dict()
        for comic_info in self.cache_comic_info_list:
            comic_info_by_path[comic_info.filepath] = comic_info
        for comic_info in self.comic_info_list:
            comic_info_by_path[comic_info.filepath] = comic_info

        groups_merged = []
        for group_filepath in groups_filepath_merged:
            group = []
            # 去重并保持原有顺序
            for filepath in dict.fromkeys(group_filepath):
                comic_info = comic_info_by_path.get(filepath)
                if comic_info is not None:
                    group.append(comic_info)
            if group:
                groups_merged.append(group)

        return groups_merged

    def _finish_compare(self):
        """完成对比后的处理"""
        print('结束线程池 对比漫画相似度')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '全部漫画对比完成')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'共匹配到{len(self.similar_comic_info_groups)}组相似组')
        self.finished()

    # ---------- 预处理与 hash ----------

    def preprocess_comic_info(self):
        """提取漫画 hash 值，过滤无可用 hash 的漫画并排序"""
        self.comic_info_list = self._filter_comics_with_hashs(self.comic_info_list)
        self.cache_comic_info_list = self._filter_comics_with_hashs(self.cache_comic_info_list)

        self.comic_info_list.sort(key=self._get_min_zero_count)
        self.cache_comic_info_list.sort(key=self._get_min_zero_count)

    def _filter_comics_with_hashs(self, comic_info_list):
        """过滤掉没有可用 hash 的漫画，并把 hash 写入漫画信息类"""
        result = []
        for comic_info in comic_info_list:
            hash_list = self.get_needed_hashs(comic_info)
            if not hash_list:
                continue
            comic_info.set_image_hashs(hash_list)
            result.append(comic_info)
        return result

    def get_needed_hashs(self, comic_info: ComicInfoBase):
        """获取一本漫画需要匹配的 hash 值（按 0 的个数升序排列）"""
        hash_list = []
        images = comic_info.get_page_paths()[:self.extract_pages_count]
        for image in images:
            hash_ = self._get_image_hash(comic_info, image)
            if not hash_:
                continue

            # 过滤纯色图片：hash 中 0 的占比过高或过低
            zero_ratio = hash_.count('0') / len(hash_)
            if zero_ratio >= MAX_ZERO_RATIO or zero_ratio <= MIN_ZERO_RATIO:
                continue

            hash_list.append(hash_)

        hash_list.sort(key=lambda image_hash: image_hash.count('0'))
        return hash_list

    def _get_image_hash(self, comic_info: ComicInfoBase, image_path: str):
        """根据漫画类型取图片 hash，压缩包内图片使用虚拟路径查询"""
        if isinstance(comic_info.filetype, FileType.Folder):
            return self.get_hash(image_path, self.hash_type, self.hash_length)

        if isinstance(comic_info.filetype, FileType.Archive):
            path_db_key = os.path.normpath(os.path.join(comic_info.filepath, image_path))
            return self.get_hash(path_db_key, self.hash_type, self.hash_length)

        return None

    def get_hash(self, path, hash_type, hash_length):
        hash_key = f'{hash_type.text}_{hash_length}'
        _hash = self.cache_image_hash_dict.get(path, {}).get(hash_key, '')
        return _hash

    # ---------- 相似度对比 ----------

    def _compare(self, comic_info: ComicInfoBase):
        """对比一本漫画与候选列表，返回包含自身的相似组；未匹配到时返回空列表"""
        comic_path = comic_info.filepath
        if not comic_path:
            return []

        # 匹配缓存时，候选列表为缓存数据库（其中已包含本次需要匹配的漫画）
        if self.is_match_cache:
            match_comic_info_list = self.cache_comic_info_list  # note 不要修改列表
        else:
            match_comic_info_list = self.comic_info_list  # note 不要修改列表

        min_zero_base, max_zero_base = self._get_zero_count_range(comic_info)
        zero_count_margin = self.hamming_distance * ZERO_COUNT_MARGIN_RATIO
        min_zero_limit = min_zero_base - zero_count_margin
        max_zero_limit = max_zero_base + zero_count_margin

        similar_group = []
        for compare_comic_info in match_comic_info_list:
            compare_path = compare_comic_info.filepath
            if compare_path == comic_path:
                continue

            if self.is_match_near_page_count and not self._is_near_page_count(comic_info, compare_comic_info):
                continue

            if self.is_match_same_parent_dir and not self._is_related_parent_dir(comic_path, compare_path):
                continue

            # 两本漫画的 hash 中 0 的个数差异过大时，汉明距离不可能低于阈值
            min_zero_compare, max_zero_compare = self._get_zero_count_range(compare_comic_info)
            if min_zero_compare < min_zero_limit or max_zero_compare > max_zero_limit:
                continue

            if self._has_similar_hash(comic_info.image_hashs, compare_comic_info.image_hashs):
                similar_group.append(compare_comic_info)

        if similar_group:
            similar_group.append(comic_info)
        return similar_group

    @staticmethod
    def _get_min_zero_count(comic_info: ComicInfoBase):
        """获取漫画 hash 列表中 0 的个数的最小值，用于排序"""
        return comic_info.image_hashs[0].count('0')

    @staticmethod
    def _get_zero_count_range(comic_info: ComicInfoBase):
        """获取漫画 hash 列表中 0 的个数的最小值和最大值（hash 列表已按 0 的个数升序排列）"""
        hash_list = comic_info.image_hashs
        return hash_list[0].count('0'), hash_list[-1].count('0')

    @staticmethod
    def _is_near_page_count(comic_info: ComicInfoBase, compare_comic_info: ComicInfoBase):
        """判断两本漫画的页数是否相近"""
        page_count = comic_info.page_count
        compare_page_count = compare_comic_info.page_count
        allowed_diff = int(min(page_count, compare_page_count) * PAGE_COUNT_DIFF_RATIO)
        return abs(page_count - compare_page_count) <= allowed_diff

    def _is_related_parent_dir(self, comic_path: str, compare_path: str):
        """判断两本漫画的指定层级父目录是否相同或互为父子目录"""
        parent_dir = lzytools.file.get_parent_dirpath(comic_path, self.parent_dir_level)
        compare_parent_dir = lzytools.file.get_parent_dirpath(compare_path, self.parent_dir_level)

        if parent_dir == compare_parent_dir:
            return True
        if lzytools.file.is_subpath(parent_dir, compare_parent_dir):
            return True
        if lzytools.file.is_subpath(compare_parent_dir, parent_dir):
            return True
        return False

    def _has_similar_hash(self, hash_list, compare_hash_list):
        """判断两组 hash 中是否存在汉明距离不高于阈值的组合"""
        for hash_1, hash_2 in itertools.product(hash_list, compare_hash_list):
            if not hash_1 or not hash_2:
                continue
            hamming_distance = lzytools_image.calc_hash_hamming_distance(hash_1, hash_2)
            # 位数不一致时函数返回False，不能视为距离为0，直接跳过
            if isinstance(hamming_distance, bool):
                continue
            if hamming_distance <= self.hamming_distance:
                return True
        return False
