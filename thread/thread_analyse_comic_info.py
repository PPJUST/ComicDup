# 子线程-分析漫画信息
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List

import natsort

from common.class_comic import ComicInfoBase, FolderComicInfo, ArchiveComicInfo
from common.class_runtime import TypeRuntimeInfo
from thread.thread_pattern import ThreadPattern


class ThreadAnalyseComicInfo(ThreadPattern):
    """子线程-分析漫画信息"""

    def __init__(self):
        super().__init__()
        self.step_index = 2
        self.step_info = '分析漫画信息'

        # 用于分析的漫画列表
        self.comics: List[str] = []
        # 分析得到的漫画信息字典
        self.comic_info_dict: Dict[str, ComicInfoBase] = dict()

    def initialize(self):
        """初始化"""
        super().initialize()
        self.comics = []
        self.comic_info_dict = dict()

    def get_comic_info_dict(self):
        """获取漫画信息类字典"""
        return self.comic_info_dict

    def set_comics(self, comics: list):
        """设置需要分析的漫画路径列表，并按自然排序"""
        self.comics = natsort.os_sorted(comics)

    def run(self):
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始分析漫画信息')
        print(f'启动线程池 分析漫画信息，线程数量：{self.max_workers}')

        if not self.comics:
            self._finish_analyse()
            return

        self._analyse_all_comics()
        self._finish_analyse()

    def _analyse_all_comics(self):
        """使用线程池分析所有漫画，并收集分析结果"""
        total = len(self.comics)
        completed_count = 0

        # 手动管理线程池，便于在停止时取消尚未开始的任务
        executor = ThreadPoolExecutor(max_workers=self.max_workers)
        try:
            # 提交任务，并记录每个任务对应的漫画路径
            futures = {}
            for comic_path in self.comics:
                future = executor.submit(self._analyse, comic_path)
                futures[future] = comic_path

            # 按完成顺序收集结果
            for future in as_completed(futures):
                if self._is_stop:
                    break

                comic_path = futures[future]
                try:
                    comic_info = future.result()
                except Exception as e:
                    self.SignalRuntimeInfo.emit(
                        TypeRuntimeInfo.Warning,
                        f'分析{comic_path}失败：{str(e)}'
                    )
                    continue

                self.comic_info_dict[comic_path] = comic_info
                completed_count += 1
                self.SignalRate.emit(f'{completed_count}/{total}')
        finally:
            # 停止时取消尚未开始的任务；已开始的任务等待其完成
            executor.shutdown(wait=True, cancel_futures=self._is_stop)

    def _finish_analyse(self):
        """完成分析后的处理"""
        print('结束线程池 分析漫画信息')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '全部漫画信息完成分析')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'共完成分析{len(self.comic_info_dict)}本漫画')
        self.finished()

    def _analyse(self, comic_path: str):
        """分析单本漫画信息（供线程池调用）"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'开始分析：{comic_path}')

        # 根据漫画类型实例化对应的信息类
        if os.path.isdir(comic_path):
            return FolderComicInfo(comic_path)

        if os.path.isfile(comic_path):
            return ArchiveComicInfo(comic_path)

        raise ValueError(f'{comic_path} 类型错误，不是文件夹或文件')
