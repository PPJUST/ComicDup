import os
from typing import Union

from PySide6.QtCore import Signal, QEvent
from PySide6.QtWidgets import QWidget, QApplication, QComboBox, QSpinBox

from components.widget_setting_match.res.ui_setting_match import Ui_Form


class SettingMatchViewer(QWidget):
    """设置模块（匹配设置项）的界面组件"""
    ChangeExtractPages = Signal(int, name="修改漫画提取页数")
    ChangeIsMatchCache = Signal(bool, name="修改是否匹配缓存")
    ChangeIsMatchNearPageCount = Signal(bool, name="修改是否匹配相似页数")
    ChangeIsMatchSameParentFolder = Signal(bool, name="修改是否仅匹配相同父目录")
    ChangeSameParentFolderLevel = Signal(int, name="修改匹配父目录的层级")
    ChangeIsMatchSimilarFilename = Signal(bool, name="修改是否仅匹配相似文件名")
    ChangeThreadCount = Signal(int, name="修改线程数")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        # 设置数值类选项的上下限，线程数上限为 CPU 逻辑核心数
        cpu_count = os.cpu_count() or 1
        self.ui.spinBox_extract_pages.setRange(1, 100)
        self.ui.spinBox_same_parent_folder.setRange(1, 10)
        self.ui.spinBox_thread_count.setRange(1, cpu_count)

        self._bind_signal()
        self._disable_mouse_wheel()
        self._hide_unused_options()

    def set_extract_pages(self, count: int):
        """设置提取页数"""
        self.ui.spinBox_extract_pages.setValue(count)

    def set_is_match_cache(self, is_enable: bool):
        """设置是否匹配缓存"""
        self.ui.checkBox_match_cache.setChecked(is_enable)

    def set_is_match_near_page_count(self, is_enable: bool):
        """设置是否仅匹配相近页数的漫画"""
        self.ui.checkBox_match_near_page_count.setChecked(is_enable)

    def set_is_match_same_parent_folder(self, is_enable: bool):
        """设置是否仅匹配相同父目录"""
        self.ui.checkBox_same_parent_folder.setChecked(is_enable)

    def set_match_parent_folder_level(self, count: Union[str, int]):
        """设置匹配父目录的层级"""
        self.ui.spinBox_same_parent_folder.setValue(int(count))

    def set_is_match_similar_filename(self, is_enable: bool):
        """设置是否仅匹配相似文件名"""
        self.ui.checkBox_match_similar_filename.setChecked(is_enable)

    def set_thread_count(self, count: Union[str, int]):
        """设置线程数"""
        self.ui.spinBox_thread_count.setValue(int(count))

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        option_widgets = (
            self.ui.spinBox_extract_pages,
            self.ui.checkBox_match_cache,
            self.ui.checkBox_match_near_page_count,
            self.ui.checkBox_same_parent_folder,
            self.ui.spinBox_same_parent_folder,
            self.ui.spinBox_thread_count,
        )
        for widget in option_widgets:
            widget.setEnabled(is_enable)

    def _bind_signal(self):
        """绑定控件信号"""
        signal_slots = (
            (self.ui.spinBox_extract_pages.valueChanged, self.ChangeExtractPages.emit),
            (self.ui.checkBox_match_cache.toggled, self.ChangeIsMatchCache.emit),
            (self.ui.checkBox_match_near_page_count.toggled, self.ChangeIsMatchNearPageCount.emit),
            (self.ui.checkBox_same_parent_folder.toggled, self.ChangeIsMatchSameParentFolder.emit),
            (self.ui.spinBox_same_parent_folder.valueChanged, self.ChangeSameParentFolderLevel.emit),
            (self.ui.checkBox_match_similar_filename.toggled, self.ChangeIsMatchSimilarFilename.emit),
            (self.ui.spinBox_thread_count.valueChanged, self.ChangeThreadCount.emit),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)

    def _disable_mouse_wheel(self):
        """禁止通过滚轮修改数值"""
        option_widgets = (
            self.ui.spinBox_extract_pages,
            self.ui.spinBox_same_parent_folder,
            self.ui.spinBox_thread_count,
        )
        for widget in option_widgets:
            widget.installEventFilter(self)

    def _hide_unused_options(self):
        """隐藏暂不开放的相似文件名选项"""
        self.ui.checkBox_match_similar_filename.setVisible(False)

    def eventFilter(self, obj, event):
        """拦截下拉框和数值框的滚轮事件"""
        if event.type() == QEvent.Wheel:
            if isinstance(obj, (QComboBox, QSpinBox)):
                return True
        return super().eventFilter(obj, event)


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = SettingMatchViewer()
    program_ui.show()
    app_.exec()
