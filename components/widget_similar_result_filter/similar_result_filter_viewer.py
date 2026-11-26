from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget

from common.class_order import (
    ORDER_KEYS_TEXT,
    ORDER_DIRECTIONS_TEXT,
    ORDER_KEYS,
    ORDER_DIRECTIONS,
    OrderKey,
    OrderDirection,
    ORDER_KEYS_TEXT_SIMPLE,
)
from components.widget_similar_result_filter.res.ui_similar_result_filter import Ui_Form


class SimilarResultFilterViewer(QWidget):
    """相似结果筛选器模块的界面组件。"""

    RefreshResult = Signal(name='重置匹配结果')
    HideCompleteGroup = Signal(name='隐藏完成处理的相似组')
    FilterSameItems = Signal(name='筛选器 仅显示页数、文件大小相同项')
    FilterSameFilesizeItems = Signal(name='筛选器 仅显示文件大小相同项')
    FilterExcludeDiffPages = Signal(int, name='筛选器 剔除页数差异过大项')
    ReconfirmDelete = Signal(bool, name='删除前再次确认')
    ChangeSortKeyInGroup = Signal(str, name='组内排序的排序键值改变')
    ChangeSortDirectionInGroup = Signal(str, name='组内排序的排序方向改变')
    ChangeSortKeyBetweenGroup = Signal(str, name='组间排序的排序键值改变')
    ChangeSortDirectionBetweenGroup = Signal(str, name='组间排序的排序方向改变')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self._load_setting()
        self._bind_signal()

    def get_order_key_in_group(self):
        """获取组内排序的排序键"""
        return self._get_order_type(
            self.ui.comboBox_sort_key_in_group, ORDER_KEYS, OrderKey.ComicPoint)

    def get_order_direction_in_group(self):
        """获取组内排序的排序方向"""
        return self._get_order_type(
            self.ui.comboBox_sort_direction_in_group, ORDER_DIRECTIONS, OrderDirection.Descending)

    def get_order_key_between_group(self):
        """获取组间排序的排序键"""
        return self._get_order_type(
            self.ui.comboBox_sort_key_between_group, ORDER_KEYS, OrderKey.Filesize)

    def get_order_direction_between_group(self):
        """获取组间排序的排序方向"""
        return self._get_order_type(
            self.ui.comboBox_sort_direction_between_group, ORDER_DIRECTIONS, OrderDirection.Descending)

    def _load_setting(self):
        """加载下拉框的初始选项"""
        self.ui.comboBox_sort_key_in_group.addItems(ORDER_KEYS_TEXT)
        self.ui.comboBox_sort_key_between_group.addItems(ORDER_KEYS_TEXT_SIMPLE)
        self.ui.comboBox_sort_direction_in_group.addItems(ORDER_DIRECTIONS_TEXT)
        self.ui.comboBox_sort_direction_between_group.addItems(ORDER_DIRECTIONS_TEXT)

    def _bind_signal(self):
        """绑定控件信号"""
        signal_slots = (
            (self.ui.pushButton_refresh_result.clicked, self.RefreshResult.emit),
            (self.ui.pushButton_hide_complete_group.clicked, self.HideCompleteGroup.emit),
            (self.ui.pushButton_filter_same_items.clicked, self.FilterSameItems.emit),
            (self.ui.pushButton_filter_same_filesize_items.clicked, self.FilterSameFilesizeItems.emit),
            (self.ui.pushButton_exclude_diff_pages.clicked, self._on_exclude_diff_pages_clicked),
            (self.ui.checkBox_reconfirm_before_delete.stateChanged, self.ReconfirmDelete.emit),
            (self.ui.comboBox_sort_key_in_group.currentTextChanged, self.ChangeSortKeyInGroup.emit),
            (self.ui.comboBox_sort_direction_in_group.currentTextChanged, self.ChangeSortDirectionInGroup.emit),
            (self.ui.comboBox_sort_key_between_group.currentTextChanged, self.ChangeSortKeyBetweenGroup.emit),
            (self.ui.comboBox_sort_direction_between_group.currentTextChanged,
             self.ChangeSortDirectionBetweenGroup.emit),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)

    def _get_order_type(self, combo_box, order_types, default):
        """读取下拉框当前文本，返回匹配的排序类型；未匹配时返回默认值。"""
        text = combo_box.currentText()
        for order_type in order_types:
            if order_type.text == text:
                return order_type
        return default

    def _on_exclude_diff_pages_clicked(self, checked=False):
        """点击剔除按钮时，发送页数差异阈值"""
        value = self.ui.spinBox_diff_pages_threshold.value()
        self.FilterExcludeDiffPages.emit(value)


if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication

    app_ = QApplication()
    program_ui = SimilarResultFilterViewer()
    program_ui.show()
    app_.exec()
