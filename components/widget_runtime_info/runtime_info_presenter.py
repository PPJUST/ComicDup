import time

import lzytools
from PySide6.QtCore import QObject, QTimer

from common.class_runtime import TYPE_RUNTIME_INFO
from components.widget_runtime_info.runtime_info_model import RuntimeInfoModel
from components.widget_runtime_info.runtime_info_viewer import RuntimeInfoViewer

TIMER_INTERVAL_MS = 500


class RuntimeInfoPresenter(QObject):
    """运行信息模块的桥梁组件。"""

    def __init__(self, viewer: RuntimeInfoViewer, model: RuntimeInfoModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.timer = QTimer(self)
        self.timer.setInterval(TIMER_INTERVAL_MS)
        self.timer.timeout.connect(self._update_runtime)

        self.total_start_time = 0.0
        self.current_step_start_time = 0.0

    def start_time(self):
        """开始计时。"""
        self.clear_step_info()
        now = time.time()
        self.total_start_time = now
        self.current_step_start_time = now
        self.timer.start()

    def stop_time(self):
        """结束计时。"""
        self.timer.stop()

    def clear_step_info(self):
        """清空步骤信息。"""
        self.viewer.clear_step_info()

    def update_step_index(self, index: int):
        """更新当前步骤索引，并重新开始当前步骤计时。"""
        self.current_step_start_time = time.time()
        self.viewer.update_step_index(index)

    def update_step_count(self, count: int):
        """更新步骤总数。"""
        self.viewer.update_step_count(count)

    def update_step_title(self, title: str):
        """更新当前步骤标题。"""
        self.viewer.update_step_title(title)

    def update_progress_current(self, progress: str):
        """更新当前步骤的内部进度。"""
        self.viewer.update_progress_current(progress)

    def update_textline(self, info_type: TYPE_RUNTIME_INFO, text_info: str):
        """更新文本行信息。"""
        time_str = time.strftime("%H:%M:%S")
        self.viewer.append_textline(time_str, info_type.color, text_info)

    def _update_runtime(self):
        """根据开始时间刷新耗时显示。"""
        now = time.time()
        runtime_total = now - self.total_start_time
        runtime_current = now - self.current_step_start_time
        self.viewer.update_runtime_total(lzytools.time.format_duration(runtime_total))
        self.viewer.update_runtime_current(lzytools.time.format_duration(runtime_current))
