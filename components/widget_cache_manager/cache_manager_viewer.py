from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QMessageBox, QLabel

from common.class_count_info import CountInfo
from components.widget_cache_manager.res.ui_cache_manager import Ui_Form

CLEAR_TITLE = "提示"
CLEAR_MESSAGE = "确定要清空所有缓存吗？\n该操作不可撤销"


class CacheManagerViewer(QWidget):
    """缓存管理器模块的界面组件"""

    RefreshCache = Signal(name="刷新缓存")
    ClearCache = Signal(name="清空缓存")
    DeleteUselessCache = Signal(name="删除无用缓存")
    MatchCache = Signal(name="缓存内部匹配")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        # 绑定信号
        self._bind_signal()

    def set_comic_cache_count_info(self, count_info: CountInfo):
        """设置漫画数据库信息"""
        self._set_count_info(
            self.ui.label_comic_count,
            self.ui.label_comic_size,
            count_info,
            self.ui.label_comic_update,
        )

    def set_image_cache_count_info(self, count_info: CountInfo):
        """设置图片数据库信息"""
        self._set_count_info(
            self.ui.label_image_count,
            self.ui.label_image_size,
            count_info,
            self.ui.label_image_update,
        )

    def set_preview_cache_count_info(self, count_info: CountInfo):
        """设置预览图信息"""
        self._set_count_info(
            self.ui.label_preview_count,
            self.ui.label_preview_size,
            count_info,
        )

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        buttons = (
            self.ui.pushButton_refresh,
            self.ui.pushButton_cache_match,
            self.ui.pushButton_delete_useless,
            self.ui.pushButton_clear,
        )
        for button in buttons:
            button.setEnabled(is_enable)

    def _set_count_info(self, count_label: QLabel, size_label: QLabel,
                        count_info: CountInfo, update_label: Optional[QLabel] = None):
        """写入统计信息；预览图没有更新时间标签，此时不传 update_label"""
        count_label.setText(str(count_info.item_count))
        size_label.setText(count_info.size_count)
        if update_label is not None:
            update_label.setText(count_info.update_time)

    def _clear_cache(self):
        """点击清空缓存按钮"""
        reply = QMessageBox.question(
            self,
            CLEAR_TITLE,
            CLEAR_MESSAGE,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.ClearCache.emit()

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.ui.pushButton_refresh.clicked, self.RefreshCache.emit),
            (self.ui.pushButton_cache_match.clicked, self.MatchCache.emit),
            (self.ui.pushButton_delete_useless.clicked, self.DeleteUselessCache.emit),
            (self.ui.pushButton_clear.clicked, self._clear_cache),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)


if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication

    app_ = QApplication()
    program_ui = CacheManagerViewer()
    program_ui.show()
    app_.exec()
