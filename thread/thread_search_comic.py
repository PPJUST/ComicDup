# 子线程-搜索符合条件的文件夹类/压缩文件类漫画

import os

import lzytools
import natsort

from common import function_file, function_archive
from common.class_runtime import TypeRuntimeInfo
from thread.thread_pattern import ThreadPattern


class ThreadSearchComic(ThreadPattern):
    """子线程-搜索符合条件的文件夹类/压缩文件类漫画"""

    DEFAULT_PAGES_LOWER_LIMIT = 4
    DEFAULT_IS_CHECK_ARCHIVE = False
    DEFAULT_IS_ALLOW_OTHER_FILETYPES = False

    def __init__(self):
        super().__init__()
        self.step_index = 1
        self.step_info = '搜索漫画'

        # 搜索列表
        self.search_list = []
        # 搜索到的漫画清单
        self.comics_path = []

        # 漫画识别条件
        self.pages_lower_limit = self.DEFAULT_PAGES_LOWER_LIMIT
        self.is_check_archive = self.DEFAULT_IS_CHECK_ARCHIVE
        self.is_allow_other_filetypes = self.DEFAULT_IS_ALLOW_OTHER_FILETYPES

    def initialize(self):
        """初始化"""
        super().initialize()
        self.search_list = []
        self.comics_path = []
        self.pages_lower_limit = self.DEFAULT_PAGES_LOWER_LIMIT
        self.is_check_archive = self.DEFAULT_IS_CHECK_ARCHIVE
        self.is_allow_other_filetypes = self.DEFAULT_IS_ALLOW_OTHER_FILETYPES

    def get_comics_path(self):
        """获取搜索到的漫画清单"""
        return self.comics_path

    def set_search_list(self, paths: list):
        """设置需要搜索的路径"""
        self.search_list = natsort.os_sorted(paths)

    def set_pages_lower_limit(self, limit: int):
        """设置漫画页数下限"""
        self.pages_lower_limit = limit

    def set_is_check_archive(self, is_enable: bool):
        """设置是否识别压缩文件类漫画"""
        self.is_check_archive = is_enable

    def set_is_allow_other_filetypes(self, is_enable: bool):
        """设置是否允许包含其他类型的文件"""
        self.is_allow_other_filetypes = is_enable

    def run(self):
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始搜索漫画')
        print('开始子线程 搜索漫画')

        comic_paths = set()
        try:
            # 剔除搜索路径中包含的子路径
            search_paths = lzytools.file.remove_subpaths(self.search_list)

            # 提取搜索列表中的所有文件路径
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '正在提取文件路径')
            all_files = lzytools.file.get_files_in_paths(search_paths)
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '完成提取文件路径')

            # 将提取的文件按父目录分组
            files_by_dir = self._group_files_by_dir(all_files)

            # 搜索文件夹类漫画
            folder_comics = self._search_folder_comics(files_by_dir)
            comic_paths.update(folder_comics)

            # 搜索压缩文件类漫画
            if self.is_check_archive:
                archive_comics = self._search_archive_comics(all_files)
                comic_paths.update(archive_comics)
        except Exception as e:
            # 兜底处理未预期异常，避免线程异常退出后不发送结束信号导致界面卡住
            print(f'搜索漫画过程中出现异常：{e}')
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, f'搜索漫画过程中出现异常：{str(e)}')
        finally:
            self._finish_search(comic_paths)

    def _group_files_by_dir(self, all_files):
        """将文件按所在目录分组，同一个目录只保留一份文件集合"""
        files_by_dir = {}
        for file_path in all_files:
            dir_path = os.path.dirname(file_path)
            if dir_path not in files_by_dir:
                files_by_dir[dir_path] = set()
            files_by_dir[dir_path].add(file_path)
        return files_by_dir

    def _search_folder_comics(self, files_by_dir):
        """搜索所有文件夹类漫画"""
        comic_paths = set()
        total = len(files_by_dir)
        index = 1

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '搜索文件夹类漫画')
        for dir_path in files_by_dir:
            files = files_by_dir[dir_path]
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'检查文件夹：{dir_path}')
            self.SignalRate.emit(f'{index}/{total}')
            index = index + 1

            if self._is_folder_comic(dir_path, files):
                comic_paths.add(dir_path)
                self.SignalRuntimeInfo.emit(
                    TypeRuntimeInfo.RateInfo,
                    f'识别为文件夹类漫画：{dir_path}'
                )

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '文件夹类漫画搜索完成')
        return comic_paths

    def _is_folder_comic(self, dir_path, files):
        """判断指定文件夹是否符合漫画条件"""
        if not os.path.exists(dir_path):
            return False

        # 如果文件夹中存在子文件夹，则不视为漫画
        if len(os.listdir(dir_path)) != len(files):
            return False

        image_files = self._get_image_files(files)

        # 检查图片数量下限
        if len(image_files) < self.pages_lower_limit:
            return False

        # 检查是否允许包含其他类型的文件
        if not self.is_allow_other_filetypes and len(image_files) != len(files):
            return False

        return True

    def _get_image_files(self, files):
        """从文件集合中提取图片文件"""
        image_files = []
        for file_path in files:
            if function_file.is_image_by_filename(file_path):
                image_files.append(file_path)
        return image_files

    def _search_archive_comics(self, all_files):
        """搜索所有压缩文件类漫画"""
        comic_paths = set()
        archives = self._get_archives(all_files)
        total = len(archives)
        index = 1

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '搜索压缩文件类漫画')
        for archive_path in archives:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'检查压缩文件：{archive_path}')
            self.SignalRate.emit(f'{index}/{total}')
            index = index + 1

            if not os.path.exists(archive_path):
                continue

            # 提取压缩文件中的所有图片，单个压缩文件损坏或无法读取时跳过
            try:
                images = function_archive.get_images_in_archive(archive_path)
            except Exception as e:
                self.SignalRuntimeInfo.emit(
                    TypeRuntimeInfo.Warning,
                    f'读取压缩文件失败，已跳过：{archive_path}（{str(e)}）'
                )
                continue

            # 检查图片数量下限
            if len(images) < self.pages_lower_limit:
                continue

            comic_paths.add(archive_path)
            self.SignalRuntimeInfo.emit(
                TypeRuntimeInfo.RateInfo,
                f'识别为压缩文件类漫画：{archive_path}'
            )

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, '压缩文件类漫画搜索完成')
        return comic_paths

    def _get_archives(self, all_files):
        """从所有文件中提取压缩文件"""
        archives = []
        for file_path in all_files:
            if function_archive.is_archive_by_filename(file_path):
                archives.append(file_path)
        return archives

    def _finish_search(self, comic_paths):
        """保存搜索结果并发送结束信号"""
        self.comics_path = natsort.os_sorted(list(comic_paths))

        print('结束子线程 搜索漫画')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '完成漫画搜索')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'共搜索到{len(self.comics_path)}本漫画')
        self.finished()
