import os

import natsort

import common.function_cache_result
from common.class_cache import CacheMatchResult
from common.function_cache_result import CACHE_MATCH_RESULT_FOLDER, CACHE_MATCH_RESULT_FILE_EXTENSION

MAX_COUNT = 5  # 最多保留 5 个缓存文件


class MatchResultCacheModel:
    """匹配结果缓存模块的模型组件"""

    def get_cache_filenames(self):
        """获取缓存文件名列表"""
        common.function_cache_result.check_cache_exist()
        cache_filenames = []
        for filename in os.listdir(CACHE_MATCH_RESULT_FOLDER):
            if filename.endswith(CACHE_MATCH_RESULT_FILE_EXTENSION):
                cache_filenames.append(filename)
        return cache_filenames

    def get_cache_file_infos(self):
        """获取缓存文件信息"""
        cache_infos = []
        for filename in self.get_cache_filenames():
            cache_filepath = os.path.join(CACHE_MATCH_RESULT_FOLDER, filename)
            if os.path.exists(cache_filepath):
                cache_infos.append(CacheMatchResult(cache_filepath))
        return cache_infos

    def save_match_result(self, data):
        """保存匹配结果"""
        if not data:
            return

        # 检查文件数量，超过上限则删除最旧的
        cache_filenames = self.get_cache_filenames()
        if len(cache_filenames) >= MAX_COUNT:
            oldest_filename = natsort.os_sorted(cache_filenames)[0]
            self.delete(oldest_filename)

        common.function_cache_result.save_match_result(data)

    def read_match_result(self, filename):
        """读取匹配结果"""
        return common.function_cache_result.read_match_result(filename)

    def output(self, filename):
        """导出缓存文件"""
        common.function_cache_result.output_match_result_to_excel(filename)

    def delete(self, filename):
        """删除缓存文件"""
        # 组合缓存路径
        cache_filepath = os.path.normpath(os.path.join(CACHE_MATCH_RESULT_FOLDER, filename))
        # 删除
        os.remove(cache_filepath)
