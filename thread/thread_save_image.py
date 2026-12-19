# 子线程-保存图片信息到数据库

from typing import List

from common.class_image import ImageInfoBase
from common.class_runtime import TypeRuntimeInfo
from common.function_db_image_info import DBImageInfo
from thread.thread_pattern import ThreadPattern


class ThreadSaveImage(ThreadPattern):
    """子线程-保存图片信息到数据库"""

    # 运行提示文案
    NOTICE_START = '正在保存图片信息到本地数据库'
    NOTICE_FINISHED = '完成保存图片信息到本地数据库'

    def __init__(self):
        super().__init__()
        self.step_index = 5
        self.step_info = '保存图片信息到数据库'

        # 需要保存的图片信息列表
        self.image_info_list: List[ImageInfoBase] = []
        # 图片数据库
        self.db_image_info: DBImageInfo = None

    # ---------- 参数设置 ----------

    def initialize(self):
        """初始化，清空待保存的图片信息列表"""
        super().initialize()
        self.image_info_list = []

    def set_image_info_list(self, image_info_list: List[ImageInfoBase]):
        """设置待保存的图片信息列表"""
        self.image_info_list = image_info_list

    def set_db_image_info(self, db_image_info: DBImageInfo):
        """设置图片信息数据库"""
        self.db_image_info = db_image_info

    def get_image_info_list(self) -> List[ImageInfoBase]:
        """获取待保存的图片信息列表"""
        return self.image_info_list

    # ---------- 线程方法 ----------

    def run(self):
        """线程入口：批量保存图片信息"""
        super().run()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, self.NOTICE_START)

        self._save_all_image_info()

        if not self._is_stop:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, self.NOTICE_FINISHED)
        self.finished()

    def _save_all_image_info(self):
        """逐条保存图片信息，并发送进度"""
        count = len(self.image_info_list)
        for index, image_info in enumerate(self.image_info_list, start=1):
            if self._is_stop:
                break
            self.SignalRate.emit(f'{index}/{count}')
            self.db_image_info.add(image_info)
