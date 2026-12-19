# 漫画相关的自定义类
import os
from abc import ABC, abstractmethod
from typing import Dict

import lzytools
import lzytools_archive
import natsort

from common import function_file, function_archive, function_cache_preview, function_image
from common.class_config import FileType, SimilarAlgorithm

_BASE_COLOR = ['black', 'maroon', 'red', 'purple', 'fuchsia',
               'green', 'lime', 'olive', 'navy', 'blue',
               'teal', 'aqua']


class ComicInfoBase(ABC):
    """漫画信息基类"""

    def __init__(self, comic_path: str, db_model: bool = False):
        """
        :param comic_path: 漫画路径
        :param db_model: 数据库模式，不主动提取信息，而从数据库中加载
        """

        # 基础文件信息
        self.filepath = os.path.normpath(comic_path)
        self.filename = os.path.basename(self.filepath)
        self.filetitle = None
        self.parent_dirpath = os.path.dirname(self.filepath)
        self.filesize_bytes = None
        self.modified_time = None
        # 文件类型，取值为 FileType.Folder() 或 FileType.Archive()
        self.filetype = None

        # 漫画信息
        self.page_paths = None
        self.page_count = None
        self.preview_path = None

        # 文件指纹：文件大小（字节）+ 内部文件路径，以 | 间隔
        self.fingerprint = None

        # 数据库中对应的图片 hash 值，用于计算整体相似度
        self.image_hashs = []

        # 非数据库模式下，自动分析信息并计算指纹
        if not db_model:
            self._analyse_info()
            self._calc_fingerprint()

    # ---------- 基础信息读取 ----------

    def get_page_paths(self):
        """获取漫画页路径列表"""
        return self.page_paths

    def get_image_hashs(self):
        """获取对应的图片 hash 值"""
        return self.image_hashs

    def set_image_hashs(self, hashs: list):
        """设置对应的图片 hash 值"""
        self.image_hashs = hashs

    def add_image_hash(self, image_hash: str):
        """添加一个图片 hash 值"""
        self.image_hashs.append(image_hash)

    def get_real_filesize(self):
        """获取真实文件大小（字节），文件夹与压缩文件分别处理"""
        if isinstance(self, FolderComicInfo):
            return self.filesize_bytes
        if isinstance(self, ArchiveComicInfo):
            return self.get_extracted_filesize_bytes()
        return 0

    # ---------- 预览图 ----------

    @abstractmethod
    def save_preview_image(self):
        """保存预览小图到缓存目录（手动调用，避免分析漫画信息时重复创建）"""

    def fix_preview_path(self):
        """重新生成预览图，并保持原预览图路径不变；原路径为空时直接使用新路径"""
        old_preview_path = self.preview_path
        self.save_preview_image()
        new_preview_path = self.preview_path

        # 没有可用的预览图（例如漫画无图片），保持无预览状态
        if not new_preview_path:
            return

        # 原预览路径为空，直接保留新生成的路径
        if not old_preview_path:
            return

        # 新旧路径相同，无需移动
        if os.path.normcase(os.path.normpath(new_preview_path)) == os.path.normcase(
                os.path.normpath(old_preview_path)):
            self.preview_path = old_preview_path
            return

        dirpath = os.path.dirname(old_preview_path)
        if dirpath:
            os.makedirs(dirpath, exist_ok=True)
        # 目标文件已存在时覆盖，避免 Windows 下 os.rename 抛出 FileExistsError
        os.replace(new_preview_path, old_preview_path)
        self.preview_path = old_preview_path

    # ---------- 评分与页面数据 ----------

    def calc_point(self) -> float:
        """计算漫画评分（10 分制）"""
        return calc_comic_point(self)

    @abstractmethod
    def calc_all_pages_hash(self, hash_type=SimilarAlgorithm.pHash, hash_length: int = 12) -> Dict[str, str]:
        """计算漫画内所有图片的 hash 值
        :return: 字典，key 为内部页路径，value 为 hash 值（pHash，144 位）
        """

    @abstractmethod
    def calc_all_pages_filesize(self) -> Dict[str, int]:
        """计算漫画内所有图片的文件大小
        :return: 字典，key 为内部页路径，value 为文件大小（字节）
        """

    def refresh(self):
        """文件存在时刷新所有信息"""
        if os.path.exists(self.filepath):
            self._analyse_info()
            self._calc_fingerprint()

    # ---------- 数据库模式下手动更新信息 ----------

    def update_filesize(self, filesize_bytes: int):
        """更新文件大小（字节）"""
        self.filesize_bytes = filesize_bytes

    def update_filetitle(self, filetitle: str):
        """更新文件标题"""
        self.filetitle = filetitle

    def update_modified_time(self, modified_time: float):
        """更新文件修改时间"""
        self.modified_time = modified_time

    def update_page_paths(self, page_paths: tuple):
        """更新漫画页路径列表"""
        self.page_paths = page_paths
        self.page_count = len(self.page_paths)

    def update_preview_path(self, preview_path: str):
        """更新漫画预览小图路径"""
        self.preview_path = preview_path

    def update_fingerprint(self, fingerprint: str):
        """更新文件指纹"""
        self.fingerprint = fingerprint

    # ---------- 自动分析信息 ----------

    def _analyse_base_info(self):
        """分析所有漫画共有的基础信息"""
        self.filesize_bytes = lzytools.file.get_size(self.filepath)
        self.modified_time = os.path.getmtime(self.filepath)
        self._update_filetitle()

    @abstractmethod
    def _analyse_info(self):
        """分析漫画信息，由子类实现"""

    @abstractmethod
    def _calc_fingerprint(self):
        """计算文件指纹，由子类实现"""

    @abstractmethod
    def _update_filetitle(self):
        """更新文件标题，由子类实现"""


class FolderComicInfo(ComicInfoBase):
    """文件夹类漫画信息类"""

    def __init__(self, comic_path: str, db_model: bool = False):
        super().__init__(comic_path, db_model)
        self.filetype = FileType.Folder()

    def save_preview_image(self):
        if not self.page_paths:
            self.preview_path = None
            return
        first_image = self.page_paths[0]
        self.preview_path = function_cache_preview.save_preview_image_to_cache(first_image)

    def get_extracted_filesize_bytes(self):
        """获取解压后的文件大小（字节），文件夹类漫画始终返回 0"""
        return 0

    def calc_all_pages_hash(self, hash_type=SimilarAlgorithm.pHash, hash_length: int = 12) -> Dict[str, str]:
        hash_dict = dict()
        for image in self.page_paths:
            image_path = os.path.normpath(os.path.join(self.filepath, image))
            hash_dict[image] = function_image.calc_image_hash(image_path, hash_type, hash_length)
        return hash_dict

    def calc_all_pages_filesize(self) -> Dict[str, int]:
        filesize_dict = dict()
        for image in self.page_paths:
            image_path = os.path.normpath(os.path.join(self.filepath, image))
            filesize_dict[image] = lzytools.file.get_size(image_path)
        return filesize_dict

    def _analyse_info(self):
        self._analyse_base_info()
        self.page_paths = function_file.get_images_in_folder(self.filepath)
        self.page_count = len(self.page_paths)

    def _calc_fingerprint(self):
        # 内部图片路径转为相对路径，保持与原逻辑一致
        inside_paths_rel = [image.replace(self.filepath, '') for image in natsort.os_sorted(self.page_paths)]
        inside_path_str = '|'.join(inside_paths_rel)
        self.fingerprint = f'{self.filesize_bytes}|{inside_path_str}'

    def _update_filetitle(self):
        self.filetitle = self.filename


class ArchiveComicInfo(ComicInfoBase):
    """压缩文件类漫画信息类"""

    def __init__(self, comic_path: str, db_model: bool = False):
        # 解压后的文件大小（字节），数据库模式下由数据库加载
        self.extracted_filesize_bytes = 0
        super().__init__(comic_path, db_model)
        self.filetype = FileType.Archive()

    def save_preview_image(self):
        if not self.page_paths:
            self.preview_path = None
            return
        first_image = self.page_paths[0]
        self.preview_path = function_cache_preview.save_preview_image_in_archive_to_cache(
            archive=self.filepath,
            image_path_inside=first_image
        )

    def update_extracted_filesize_bytes(self, filesize_bytes: int):
        """更新解压后的文件大小（字节）"""
        self.extracted_filesize_bytes = filesize_bytes

    def get_extracted_filesize_bytes(self):
        """获取解压后的文件大小（字节）"""
        return self.extracted_filesize_bytes

    def calc_all_pages_hash(self, hash_type=SimilarAlgorithm.pHash, hash_length: int = 12) -> Dict[str, str]:
        hash_dict = dict()
        for image in self.page_paths:
            hash_dict[image] = function_image.calc_archive_image_hash(
                self.filepath, image, hash_type, hash_length)
        return hash_dict

    def calc_all_pages_filesize(self) -> Dict[str, int]:
        filesize_dict = dict()
        for image in self.page_paths:
            filesize_dict[image] = function_archive.get_filesize_inside(
                archive_path=self.filepath, filepath_inside=image)
        return filesize_dict

    def _analyse_archive_size_extracted(self):
        """分析压缩文件类漫画解压后的文件大小"""
        self.extracted_filesize_bytes = function_archive.get_archive_real_size(self.filepath)

    def _analyse_info(self):
        self._analyse_base_info()
        self.page_paths = function_archive.get_images_in_archive(self.filepath)
        self.page_count = len(self.page_paths)
        # 刷新漫画信息时同步重新计算解压后的文件大小
        self._analyse_archive_size_extracted()

    def _calc_fingerprint(self):
        inside_path_str = '|'.join(self.page_paths)
        self.fingerprint = f'{self.filesize_bytes}|{inside_path_str}'

    def _update_filetitle(self):
        self.filetitle = lzytools_archive.get_filetitle(self.filename)


def calc_comic_point(comic_info: ComicInfoBase) -> float:
    """对漫画进行评分（10 分制）
    图片质量占 70%，页数占 20%，文件名规范占 10%。
    """
    max_point = 10
    picture_weight = 0.7
    picture_base_mb = 0.4
    count_weight = 0.2
    pages_per_point = 10
    tag_weight = 0.1
    bytes_per_mb = 1024 * 1024

    page_count = comic_info.page_count
    if page_count is None or page_count <= 0:
        return 0.0

    # 图片质量：平均每页大小每 0.4MB 得 1 分
    total_size_mb = comic_info.get_real_filesize() / bytes_per_mb
    point_picture = min(total_size_mb / page_count / picture_base_mb, max_point)

    # 页数：每 10 页得 1 分
    point_count = min(page_count / pages_per_point, max_point)

    # 文件名规范：每个符合规范的 tag 得 1 分（暂未统计 tag，固定为 0）
    tag_count = 0
    point_tag = min(tag_count, max_point)

    return round(point_picture * picture_weight + point_count * count_weight + point_tag * tag_weight, 2)
