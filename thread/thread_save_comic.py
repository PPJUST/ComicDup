# 子线程-保存漫画信息到数据库

import os
from typing import List

from common.class_comic import ComicInfoBase
from common.class_runtime import TypeRuntimeInfo
from common.function_db_comic_info import DBComicInfo
from common.function_db_image_info import DBImageInfo
from thread.thread_pattern import ThreadPattern


class ThreadSaveComic(ThreadPattern):
    """子线程-保存漫画信息到数据库"""

    def __init__(self):
        super().__init__()
        self.step_index = 3
        self.step_info = '保存漫画信息到数据库'

        # 需要保存的漫画信息列表
        self.comic_info_list: List[ComicInfoBase] = []
        # 漫画数据库
        self.db_comic_info: DBComicInfo = None
        # 图片数据库
        self.db_image_info: DBImageInfo = None

    def initialize(self):
        """初始化"""
        super().initialize()
        self.comic_info_list = []

    def set_comic_info_list(self, comic_info_list: List[ComicInfoBase]):
        """设置待保存的漫画信息列表"""
        self.comic_info_list = comic_info_list

    def set_db_comic_info(self, db_comic_info: DBComicInfo):
        """设置漫画信息数据库"""
        self.db_comic_info = db_comic_info

    def set_db_image_info(self, db_image_info: DBImageInfo):
        """设置图片信息数据库"""
        self.db_image_info = db_image_info

    def get_comic_info_list(self) -> List[ComicInfoBase]:
        """获取待保存的漫画信息列表"""
        return self.comic_info_list

    def run(self):
        """线程入口：批量保存漫画信息"""
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '正在保存漫画信息到本地数据库')
        print('保存漫画信息到本地数据库')

        # 一次性读取数据库中的现有记录，避免每条漫画都重复查询
        db_fingerprints = set(self.db_comic_info.get_fingerprint_list())
        db_path_fingerprints = set(self.db_comic_info.get_path_fingerprint_list())

        count = len(self.comic_info_list)
        for index, comic_info in enumerate(self.comic_info_list, start=1):
            if self._is_stop:
                break
            self.SignalRate.emit(f'{index}/{count}')
            self._save_one_comic(comic_info, db_fingerprints, db_path_fingerprints, show_tips=True)

        if not self._is_stop:
            self.db_comic_info._vacuum()  # 手动重建一次数据库，清除已删除的数据
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '完成保存漫画信息到本地数据库')
        self.finished()

    def save_comic_info_without_infotips(self, comic_info: ComicInfoBase):
        """保存界面刷新/重命名后的单条漫画信息，不发送运行提示，并同步更新预览图路径"""
        print('保存漫画信息到本地数据库，但不进行提示')
        db_fingerprints = set(self.db_comic_info.get_fingerprint_list())
        db_path_fingerprints = set(self.db_comic_info.get_path_fingerprint_list())
        comic_path = os.path.normpath(comic_info.filepath)

        if (comic_path, comic_info.fingerprint) in db_path_fingerprints:
            # 路径与指纹均未变化时仍需更新可能变化的字段（如修改时间等）
            self.db_comic_info.add(comic_info)
        else:
            self._save_one_comic(comic_info, db_fingerprints, db_path_fingerprints, show_tips=False)

        # 刷新/重命名时预览图已重新生成，需要单独回写预览图路径
        self.db_comic_info.update_preview_path(comic_path, comic_info.preview_path)

    def _save_one_comic(self, comic_info: ComicInfoBase, db_fingerprints, db_path_fingerprints, show_tips: bool):
        """根据数据库中的现有记录，决定新增、跳过还是处理文件移动"""
        # 指纹不存在，直接新增
        if comic_info.fingerprint not in db_fingerprints:
            self._add_comic(comic_info, show_tips)
            return

        # 指纹存在且路径相同，说明记录已在数据库中，无需重复保存
        path_fingerprint = (comic_info.filepath, comic_info.fingerprint)
        if path_fingerprint in db_path_fingerprints:
            self._notify(f'{comic_info.filename}已存在于数据库，跳过更新', show_tips)
            return

        # 指纹存在但路径不同，可能是漫画被移动，也可能是新增了内容相同的漫画
        self._handle_comic_moved(comic_info, show_tips)

    def _handle_comic_moved(self, comic_info: ComicInfoBase, show_tips: bool):
        """处理指纹相同但路径不同的情况"""
        self._notify(f'{comic_info.filename}可能已被移动，尝试更新数据库', show_tips)
        old_comic_path = self.db_comic_info.update_comic_moved(comic_info)
        if not old_comic_path:
            # 没有找到已移动的记录，按新增相同漫画处理
            self._add_comic(comic_info, show_tips)
            return

        # update_comic_moved 已新增当前记录，这里同步更新图片数据库中的所属路径
        self._notify('更新图片数据库中对应的漫画数据', show_tips)
        self.db_image_info.update_belong_comic_moved(
            comic_info.fingerprint,
            old_comic_path=old_comic_path,
            new_comic_path=comic_info.filepath
        )

    def _add_comic(self, comic_info: ComicInfoBase, show_tips: bool):
        """新增漫画信息到数据库"""
        self._notify(f'保存{comic_info.filename}到数据库', show_tips)
        self.db_comic_info.add(comic_info)

    def _notify(self, message: str, show_tips: bool):
        """按需发送运行提示"""
        if show_tips:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, message)
