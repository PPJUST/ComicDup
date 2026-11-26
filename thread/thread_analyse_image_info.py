# 子线程-分析图片信息
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List

from common.class_comic import ComicInfoBase
from common.class_config import SimilarAlgorithm, TYPES_HASH_ALGORITHM, FileType
from common.class_image import ImageInfoBase, ImageInfoFolder, ImageInfoArchive
from common.class_runtime import TypeRuntimeInfo
from thread.thread_pattern import ThreadPattern


class ThreadAnalyseImageInfo(ThreadPattern):
    """子线程-分析图片信息"""

    def __init__(self):
        super().__init__()
        self.step_index = 4
        self.step_info = '分析图片信息'

        # 需要提取图片信息的漫画信息类列表
        self.comic_info_list: List[ComicInfoBase] = []
        # 提取得到的图片信息类
        self.image_info_dict: Dict[str, ImageInfoBase] = dict()
        # 每本漫画需要提取的图片数
        self.extract_pages = 2

        # 计算的图片hash类型
        self.hash_type = SimilarAlgorithm.dHash()
        # 计算的图片hash长度
        self.hash_length = 64
        # 图片指纹（虚拟图片路径+文件大小bytes）对应的9种图片hash值
        self.fingerprint_hashs_dict: Dict[str, Dict[str, str]] = dict()

    def initialize(self):
        """初始化"""
        super().initialize()
        self.comic_info_list = []
        self.image_info_dict = dict()
        self.extract_pages = 2
        self.hash_type = SimilarAlgorithm.dHash()
        self.hash_length = 64

    def get_image_info_dict(self):
        """获取图片信息字典"""
        image_info_dict = self.image_info_dict
        return image_info_dict

    def set_comic_info_list(self, comic_info_list: list):
        """设置图片所在的漫画信息类列表"""
        self.comic_info_list = comic_info_list

    def set_hash_type(self, hash_type: TYPES_HASH_ALGORITHM):
        """设置需要计算的图片hash类型"""
        self.hash_type = hash_type

    def set_hash_length(self, length: int):
        """设置需要计算的图片hash类型"""
        self.hash_length = length

    def set_db_image_hashs_dict(self, fingerprint_hash_dict: Dict[str, Dict[str, str]]):
        """设置数据库中的所有图片的hash值
        键为图片指纹（虚拟图片路径+文件大小bytes），值为3种图片hash*3种长度的字典"""
        self.fingerprint_hashs_dict = fingerprint_hash_dict

    def set_extract_pages(self, extract_pages: int):
        """设置需要提取的图片数"""
        self.extract_pages = extract_pages

    def clear(self):
        """清空数据"""
        self.comic_info_list = []
        self.image_info_dict = dict()

    def get_corr_comic_info(self, image_path: str):
        """获取图片对应的漫画信息类"""
        image_path = os.path.normpath(image_path)
        for comic_info in self.comic_info_list:
            image_list = comic_info.get_page_paths()
            if image_path in image_list:
                return comic_info
        return None

    def run(self):
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始分析图片信息')
        print(f'启动线程池 分析图片信息，线程数量：{self.max_workers}')

        if not self.comic_info_list:
            self._finish_analyse(0)
            return

        total_images = self._analyse_all_comics()
        self._finish_analyse(total_images)

    def _analyse_all_comics(self):
        """使用线程池分析所有漫画中的图片，返回分析得到的图片总数"""
        total_comics = len(self.comic_info_list)
        completed_count = 0
        total_images = 0

        # 手动管理线程池，便于在停止时取消尚未开始的任务
        executor = ThreadPoolExecutor(max_workers=self.max_workers)
        try:
            # 提交任务，并记录每个任务对应的漫画信息类
            futures = {}
            for comic_info in self.comic_info_list:
                future = executor.submit(self._analyse, comic_info)
                futures[future] = comic_info

            # 按完成顺序收集结果
            for future in as_completed(futures):
                if self._is_stop:
                    break

                comic_info = futures[future]
                try:
                    image_info_list = future.result()
                except Exception as e:
                    print(e)
                    self.SignalRuntimeInfo.emit(
                        TypeRuntimeInfo.Warning,
                        f'分析漫画{comic_info.filepath}的图片失败：{str(e)}'
                    )
                    continue

                # 使用虚拟路径作为键，防止压缩文件内相对文件名重复
                for image_info in image_info_list:
                    self.image_info_dict[image_info.faker_path] = image_info

                total_images += len(image_info_list)
                completed_count += 1
                self.SignalRate.emit(f'{completed_count}/{total_comics}')
        finally:
            # 停止时取消尚未开始的任务；已开始的任务等待其完成
            executor.shutdown(wait=True, cancel_futures=self._is_stop)

        return total_images

    def _finish_analyse(self, total_images: int):
        """完成分析后的处理"""
        print('结束线程池 分析图片信息')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '全部图片信息完成分析')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, f'共完成分析{total_images}张图片')
        self.finished()

    def _analyse(self, comic_info: ComicInfoBase):
        """分析单本漫画中的图片信息（供线程池调用）"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.RateInfo, f'开始分析漫画中的图片信息：{comic_info.filepath}')

        image_info_list = []
        images_extract = comic_info.get_page_paths()[:self.extract_pages]

        for image in images_extract:
            image_info = self._create_image_info(comic_info, image)
            image_info.update_info_by_comic_info(comic_info)
            self._update_image_hash(image_info)
            image_info_list.append(image_info)

        return image_info_list

    def _create_image_info(self, comic_info: ComicInfoBase, image: str):
        """根据漫画类型实例化对应的图片信息类"""
        if isinstance(comic_info.filetype, FileType.Folder):
            return ImageInfoFolder(image)

        if isinstance(comic_info.filetype, FileType.Archive):
            return ImageInfoArchive(image)

        raise ValueError(f'未知的漫画类型：{type(comic_info.filetype)}')

    def _update_image_hash(self, image_info: ImageInfoBase):
        """优先使用缓存中的hash值，缓存不存在或为空时重新计算"""
        image_fingerprint = f'{image_info.faker_path}{image_info.filesize}'
        hash_key = f'{self.hash_type.text}_{self.hash_length}'
        hash_dict = self.fingerprint_hashs_dict.get(image_fingerprint, dict())
        hash_ = hash_dict.get(hash_key, '')

        if hash_:
            image_info.update_hash(hash_, self.hash_type, self.hash_length)
        else:
            image_info.calc_hash(self.hash_type, self.hash_length)
