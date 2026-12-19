# 子线程-刷新漫画信息数据库

import os
from concurrent.futures import ThreadPoolExecutor, as_completed

import natsort

from common import function_archive
from common.class_comic import FolderComicInfo, ArchiveComicInfo
from common.class_runtime import TypeRuntimeInfo
from common.function_db_comic_info import DBComicInfo
from thread.thread_pattern import ThreadPattern


class ThreadRefreshComicDB(ThreadPattern):
    """子线程-刷新漫画信息数据库"""

    def __init__(self):
        super().__init__()
        self.step_index = 1
        self.step_info = '刷新漫画信息数据库'

        # 漫画路径列表
        self.comics_path = []
        # 漫画信息数据库对象
        self.comics_db: DBComicInfo = None

    def set_comics_path(self, comics_path: list):
        """设置需要更新的漫画路径列表"""
        self.comics_path = natsort.os_sorted(comics_path)

    def set_comic_db(self, comics_db: DBComicInfo):
        """设置漫画信息数据库对象"""
        self.comics_db = comics_db

    def run(self):
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始刷新漫画信息数据库')
        print('开始子线程 刷新漫画信息数据库')

        comics = self._get_valid_comics()
        if not comics:
            self._finish_refresh()
            return

        comic_info_dict = self._analyse_all_comics(comics)
        if not self._is_stop:
            self.update_db(list(comic_info_dict.values()))
        self._finish_refresh()

    def _get_valid_comics(self):
        """筛选需要刷新的漫画，文件夹类排在压缩文件类之前"""
        folder_comics = []
        archive_comics = []
        for comic_path in self.comics_path:
            if self._is_stop:
                break
            if os.path.isdir(comic_path):
                folder_comics.append(comic_path)
            elif os.path.isfile(comic_path) and function_archive.is_archive_by_filename(comic_path):
                archive_comics.append(comic_path)
        return folder_comics + archive_comics

    def _analyse_all_comics(self, comics):
        """使用线程池分析所有漫画，返回路径与分析结果的字典"""
        total = len(comics)
        completed_count = 0
        comic_info_dict = {}

        if self._is_stop:
            return comic_info_dict

        # 手动管理线程池，便于停止时取消尚未开始的任务
        executor = ThreadPoolExecutor(max_workers=self.max_workers)
        try:
            futures = {}
            for comic_path in comics:
                if self._is_stop:
                    break
                future = executor.submit(self._analyse, comic_path)
                futures[future] = comic_path

            if not self._is_stop:
                for future in as_completed(futures):
                    if self._is_stop:
                        break

                    comic_path = futures[future]
                    completed_count += 1
                    self.SignalRate.emit(f'{completed_count}/{total}')

                    try:
                        comic_info = future.result()
                    except Exception as e:
                        self.SignalRuntimeInfo.emit(
                            TypeRuntimeInfo.Warning,
                            f'分析{comic_path}失败：{str(e)}'
                        )
                        continue

                    comic_info_dict[comic_path] = comic_info
        finally:
            executor.shutdown(wait=True, cancel_futures=self._is_stop)

        return comic_info_dict

    def update_db(self, comic_info_list: list):
        """更新数据库"""
        for comic_info in comic_info_list:
            if self._is_stop:
                break
            self.comics_db.refresh(comic_info)

    def _analyse(self, comic_path: str):
        """分析单本漫画信息（供线程池调用）"""
        if os.path.isdir(comic_path):
            return FolderComicInfo(comic_path)

        if os.path.isfile(comic_path):
            return ArchiveComicInfo(comic_path)

        raise ValueError(f'{comic_path} 类型错误，不是文件夹或文件')

    def _finish_refresh(self):
        """发送完成通知与线程结束信号"""
        if self._is_stop:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '已停止刷新漫画信息数据库')
        else:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '完成数据库更新')
        self.finished()
