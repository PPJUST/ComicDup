# 缓存文件的相关类
import os
from datetime import datetime
from typing import List

import lzytools

import common.function_cache_result
from common.class_comic import ComicInfoBase

DATE_FORMAT = '%Y-%m-%d %H:%M:%S'


class CacheMatchResult:
    """匹配结果缓存文件的信息"""

    def __init__(self, filepath: str):
        # 文件路径
        self.filepath = os.path.normpath(filepath)
        # 文件名
        self.filename = os.path.basename(self.filepath)
        # 文件创建时间
        self.date = self._get_file_date()
        # 相似组数
        self.group_count = 0
        # 相似组总大小
        self.size_count = ''
        self._load_match_result()

    def _get_file_date(self) -> str:
        """获取缓存文件的创建时间"""
        create_time = os.path.getctime(self.filepath)
        return datetime.fromtimestamp(create_time).strftime(DATE_FORMAT)

    def _load_match_result(self):
        """读取缓存内容，统计相似组数和总大小"""
        similar_groups = common.function_cache_result.read_match_result(self.filename)
        self.group_count = len(similar_groups)
        total_size_bytes = self._count_total_size(similar_groups)
        self.size_count = lzytools.file.format_bytes_size(total_size_bytes)

    def _count_total_size(self, similar_groups: List[List[ComicInfoBase]]) -> int:
        """统计所有相似组内漫画文件的总大小（字节）"""
        total_size_bytes = 0
        for group in similar_groups:
            for comic_info in group:
                total_size_bytes += comic_info.filesize_bytes
        return total_size_bytes
