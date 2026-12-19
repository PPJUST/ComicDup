import os
from pathlib import Path
from typing import List

import lzytools
import natsort
from PySide6.QtCore import Signal, QObject

from common import function_cache_preview
from common.class_comic import ComicInfoBase
from common.class_config import TYPES_HASH_ALGORITHM
from common.class_count_info import CountInfo
from common.class_image import ImageInfoBase
from common.class_runtime import TypeRuntimeInfo
from common.function_config import SettingWindowSize, CONFIG_FILE
from common.function_db_comic_info import DBComicInfo
from common.function_db_image_info import DBImageInfo


class WindowModel(QObject):
    """主窗口的模型组件"""
    SignalRuntimeInfo = Signal(object, str, name='运行信息')

    def __init__(self):
        super().__init__()
        # 连接数据库
        self.db_comic_info = DBComicInfo()
        self.db_image_info = DBImageInfo()

    def get_comic_db(self):
        return self.db_comic_info

    def get_image_db(self):
        return self.db_image_info

    def get_hash_list_from_image_infos(self, image_infos: List[ImageInfoBase], hash_type: TYPES_HASH_ALGORITHM,
                                       hash_length: int):
        """从图片信息类列表中读取图片hash值列表"""
        hash_list = []
        for image_info in image_infos:
            hash_ = image_info.get_hash(hash_type, hash_length)
            hash_list.append(hash_)

        return hash_list

    def get_hashs(self, hash_algorithm: TYPES_HASH_ALGORITHM, hash_length: int) -> List[str]:
        """获取数据库中所有图片的hash值"""
        return self.db_image_info.get_hashs(hash_algorithm, hash_length)

    def get_fingerprint_hashs_all_type(self):
        """获取数据库中所有图片的全部类型hash值，3种类型*3种长度"""
        return self.db_image_info.get_fingerprint_hashs_all_type()

    def get_hashs_all_type(self):
        """获取数据库中所有图片的全部类型hash值，3种类型*3种长度"""
        return self.db_image_info.get_hashs_all_type()

    def get_hash_from_image_info(self, image_info: ImageInfoBase, hash_type: TYPES_HASH_ALGORITHM, hash_length: int):
        """从图片信息类中读取图片hash值"""
        return image_info.get_hash(hash_type, hash_length)

    def get_image_info_by_hash(self, hash_: str, hash_type: TYPES_HASH_ALGORITHM):
        """根据hash值获取对应的图片信息类（列表）"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '将图片hash值转换为对应的图片路径')
        # 由于一个hash值可能对应多个图片，因此返回一个列表
        image_infos = self.db_image_info.get_image_info_by_hash(hash_, hash_type)
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'需要转换的hash值：{hash_}')
        for _image_info in image_infos:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'转换的图片路径：{_image_info.image_path}')
        return image_infos

    def get_comic_info_by_image_info(self, image_info: ImageInfoBase):
        """根据图片信息类获取对应的漫画信息类"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '将图片路径转换为对应的漫画路径')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'需要转换的图片路径：{image_info.image_path}')
        comic_path = image_info.belong_comic_path
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'转换的漫画路径：{comic_path}')
        return self.get_comic_info_by_comic_path(comic_path)

    def get_comic_info_by_comic_path(self, comic_path: str):
        """根据漫画路径获取对应的漫画信息类"""
        return self.db_comic_info.get_comic_info_by_comic_path(comic_path)

    def get_comic_infos(self):
        """获取所有漫画信息类"""
        return self.db_comic_info.get_comic_infos()

    def get_comic_paths(self) -> List[str]:
        """获取数据库中所有的漫画路径"""
        return self.db_comic_info.get_comic_paths()

    def convert_hash_group_to_comic_info_group(self,
                                               hash_group: List[List[str]],
                                               hash_type: TYPES_HASH_ALGORITHM) -> List[List[ComicInfoBase]]:
        """将hash值组列表转换为对应的漫画组列表"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '将hash值相似组转换为对应的漫画路径组')

        # hash组格式：[[hash1, hash2, hash3], [hash4, hash5, hash6]]
        # 先转换为漫画路径格式
        comic_path_group = self._convert_hash_group_to_comic_path_group(hash_group, hash_type)
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, f'共完成{len(comic_path_group)}组的转换')

        # 然后合并有交集的项目（用于整合组间相似项）
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '合并有交集的相似组')
        comic_path_group = lzytools.common.merge_intersection_item(comic_path_group)
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, f'合并为{len(comic_path_group)}组')

        # 最后转换为漫画信息类格式
        return self._convert_comic_path_group_to_comic_info_group(comic_path_group)

    def _convert_hash_group_to_comic_path_group(self, hash_group: List[List[str]],
                                                hash_type: TYPES_HASH_ALGORITHM) -> List[List[str]]:
        """将hash组转换为漫画路径组"""
        comic_path_group = []
        for h_group in hash_group:
            comic_paths = set()
            for hash_ in h_group:
                image_infos = self.get_image_info_by_hash(hash_, hash_type)
                for image_info in image_infos:
                    comic_paths.add(image_info.belong_comic_path)
            if len(comic_paths) >= 2:
                comic_path_group.append(list(comic_paths))
        return comic_path_group

    def _convert_comic_path_group_to_comic_info_group(self,
                                                      comic_path_group: List[List[str]]) -> List[List[ComicInfoBase]]:
        """将漫画路径组转换为漫画信息类组"""
        comic_info_group = []
        for comic_paths in comic_path_group:
            comic_infos = []
            for comic_path in comic_paths:
                comic_info = self.get_comic_info_by_comic_path(comic_path)
                if comic_info:
                    comic_infos.append(comic_info)
            comic_info_group.append(comic_infos)
        return comic_info_group

    def filter_comic_info_group_is_exist(self, comic_info_group: List[List[ComicInfoBase]]):
        """筛选漫画信息类列表，剔除已经不存在的项目"""
        # 漫画组格式：[[ComicInfo1,ComicInfo2,ComicInfo3], [ComicInfo4,ComicInfo5,ComicInfo6]]
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '对相似组进行有效性筛选')
        comic_info_group_filter = []
        for group in comic_info_group:
            group_filter = []
            for comic_info in group:
                path = comic_info.filepath
                if os.path.exists(path):
                    group_filter.append(comic_info)
            if len(group_filter) >= 2:
                group_filter = natsort.os_sorted(group_filter)  # 进行一次路径排序，便于后续显示
                comic_info_group_filter.append(group_filter)

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '完成相似组有效性筛选')
        return comic_info_group_filter

    def filter_comic_info_group_is_in_search_list(self, comic_info_group: List[List[ComicInfoBase]],
                                                  comic_path_search_list: List[str]):
        """筛选漫画信息类列表，剔除不在搜索列表中的项目"""
        # 漫画组格式：[[ComicInfo1,ComicInfo2,ComicInfo3], [ComicInfo4,ComicInfo5,ComicInfo6]]
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '对相似组进行相关性筛选')
        comic_info_group_filter = []
        for group in comic_info_group:
            group_filter = []
            for comic_info in group:
                path = comic_info.filepath
                if path in comic_path_search_list:
                    group_filter.append(comic_info)
            if len(group_filter) >= 2:
                comic_info_group_filter.append(group_filter)

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '完成相似组相关性筛选')
        return comic_info_group_filter

    def filter_comic_info_group_is_in_same_parent_folder(self, comic_info_group: List[List[ComicInfoBase]],
                                                         level: int):
        """筛选漫画信息类列表，剔除不在相同n层父目录下的项目"""
        # 漫画组格式：[[ComicInfo1,ComicInfo2,ComicInfo3], [ComicInfo4,ComicInfo5,ComicInfo6]]
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '对相似组进行相关性筛选')
        comic_info_group_filter = []
        for group in comic_info_group:
            group_filter = []
            # 先提取组中所有项目的文件路径
            filepaths = []
            for comic_info in group:
                filepaths.append(comic_info.filepath)

            # 然后提取出文件路径列表中的上n层父目录路径
            parent_folders = []
            for filepath in filepaths:
                parent_folders.append(self._get_parent_folder(filepath, level))

            # 然后提取出父目录路径列表中存在父子关系、相同项的项
            parent_folders_filter = self._filter_parent_folders(parent_folders)

            # 最后逐个匹配文件路径，如果在父目录列表下，则添加进相似组中
            for comic_info in group:
                for parent in parent_folders_filter:
                    if self._is_subpath(parent, comic_info.filepath):
                        group_filter.append(comic_info)
                        break

            if len(group_filter) >= 2:
                comic_info_group_filter.append(group_filter)

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '完成相似组相关性筛选')
        return comic_info_group_filter

    def _get_parent_folder(self, filepath: str, level: int) -> str:
        """获取文件路径上n层的父目录路径"""
        path = Path(filepath)
        max_index = len(path.parents) - 1
        if level > max_index:
            parent_path = path.parents[max_index]  # 超限返回根目录
        else:
            parent_path = path.parents[level - 1]
        return str(parent_path)

    def _filter_parent_folders(self, parent_folders: List[str]):
        """筛选出存在父子关系或重复项的父目录路径"""
        parent_folders_filter = set()
        for p_1 in parent_folders:
            if parent_folders.count(p_1) >= 2:  # 相同项
                parent_folders_filter.add(p_1)
            for p_2 in parent_folders:  # 父子关系
                if p_2 == p_1:
                    continue
                if self._is_subpath(p_2, p_1) or self._is_subpath(p_1, p_2):
                    parent_folders_filter.add(p_1)
                    parent_folders_filter.add(p_2)
        return parent_folders_filter

    @staticmethod
    def _is_subpath(parent_path: str, child_path: str) -> bool:
        """判断子路径是否位于父路径目录下（按路径层级比较，避免字符串前缀误判）"""
        parent_path = os.path.normcase(os.path.normpath(parent_path))
        child_path = os.path.normcase(os.path.normpath(child_path))
        try:
            return os.path.commonpath([parent_path, child_path]) == parent_path
        except ValueError:
            return False

    def write_hash_to_comic_info(self, comic_info_group: List[List[ComicInfoBase]],
                                 hash_algorithm: TYPES_HASH_ALGORITHM, hash_length: int):
        """将ComicInfo对应的图片hash值写入ComicInfo中"""
        for group in comic_info_group:
            for comic_info in group:
                fingerprint = comic_info.fingerprint
                hashs = self.db_image_info.get_hashs_by_belong_comic_fingerprint(fingerprint, hash_algorithm,
                                                                                 hash_length)
                comic_info.set_image_hashs(hashs)

        return comic_info_group

    def save_comic_preview(self, comic_info_group: List[List[ComicInfoBase]]):
        """生成组中漫画的预览图并保存到数据库中"""
        for group in comic_info_group:
            for comic_info in group:
                try:
                    preview_path_db = self.db_comic_info.get_preview_path(comic_info.filepath)
                    if not preview_path_db or not os.path.exists(preview_path_db):
                        # 生成预览图，并保存到数据库中
                        comic_info.save_preview_image()
                        preview_path = comic_info.preview_path
                        self.db_comic_info.update_preview_path(comic_info.filepath, preview_path)

                    else:
                        comic_info.update_preview_path(preview_path_db)
                except Exception as e:
                    # 单本漫画预览图生成失败时跳过，避免中断其余漫画的处理和结果展示
                    self.SignalRuntimeInfo.emit(
                        TypeRuntimeInfo.Warning,
                        f'生成漫画预览图失败：{comic_info.filepath}（{str(e)}）'
                    )

    def delete_useless_cache(self):
        """删除无用缓存"""
        # 删除无效的漫画数据库项目
        self.db_comic_info.delete_useless_items()
        self.db_comic_info._vacuum()  # 手动重建一次数据库，清除已删除的数据
        # 删除无效的图片数据库项目
        self.db_image_info.delete_useless_items()
        self.db_image_info._vacuum()  # 手动重建一次数据库，清除已删除的数据
        # 删除无效的预览图
        preview_paths_in_db = self.db_comic_info.get_preview_paths()
        preview_paths_in_local = function_cache_preview.get_preview_image_paths()
        for preview_path in preview_paths_in_local:
            if preview_path not in preview_paths_in_db:
                lzytools.file.delete(preview_path, send_to_trash=True)  # note 调试阶段，仅删除到回收站而不是直接删除

    def clear_cache(self):
        """清空缓存"""
        # 清空漫画数据库
        self.db_comic_info.clear()
        # 清空图片数据库
        self.db_image_info.clear()
        # 清空预览图
        function_cache_preview.clear_cache()

    def get_comic_db_count_info(self) -> CountInfo:
        """获取漫画数据库统计信息"""
        return CountInfo(
            item_count=self.db_comic_info.get_info_item_count(),
            size_count=self.db_comic_info.get_info_db_size(),
            update_time=self.db_comic_info.get_info_update_time()
        )

    def get_image_db_count_info(self) -> CountInfo:
        """获取图片数据库统计信息"""
        return CountInfo(
            item_count=self.db_image_info.get_info_item_count(),
            size_count=self.db_image_info.get_info_db_size(),
            update_time=self.db_image_info.get_info_update_time()
        )

    def get_preview_image_count_info(self) -> CountInfo:
        """获取预览图缓存的统计信息"""
        filesize_bytes = function_cache_preview.get_preview_size()
        return CountInfo(
            item_count=function_cache_preview.get_preview_image_count(),
            size_count=lzytools.file.format_bytes_size(filesize_bytes)
        )

    def get_window_size_db(self):
        """获取数据库中的窗口尺寸"""
        config = SettingWindowSize(CONFIG_FILE)
        width, height = config.read()
        return width, height

    def set_window_size_db(self, width: int, height: int):
        """设置数据库中的窗口尺寸"""
        config = SettingWindowSize(CONFIG_FILE)
        size = (width, height)
        config.set(size)
