from PySide6.QtCore import Signal, QEvent
from PySide6.QtWidgets import QWidget, QApplication, QComboBox, QSpinBox

from components.widget_setting_comic.res.ui_setting_comic import Ui_Form


class SettingComicViewer(QWidget):
    """设置模块（漫画设置项）的界面组件"""
    ChangePagesLowerLimit = Signal(int, name="修改识别为漫画的页数下限")
    ChangeIsAnalyzeArchive = Signal(bool, name="修改是否识别压缩文件")
    ChangeIsAllowOtherFiletypes = Signal(bool, name="修改是否允许漫画包含其他类型文件")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.ui.spinBox_pages_lower_limit.setRange(1, 100)

        self._bind_signal()
        self._disable_mouse_wheel()

    def set_pages_lower_limit(self, count: int):
        """设置识别为漫画的页数下限"""
        self.ui.spinBox_pages_lower_limit.setValue(count)

    def set_is_analyze_archive(self, is_enable: bool):
        """设置是否识别压缩文件"""
        self.ui.checkBox_analyze_archive.setChecked(is_enable)

    def set_is_allow_other_filetypes(self, is_enable: bool):
        """设置是否允许漫画包含其他类型文件"""
        self.ui.checkBox_allow_other_filetypes.setChecked(is_enable)

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        option_widgets = (
            self.ui.spinBox_pages_lower_limit,
            self.ui.checkBox_analyze_archive,
            self.ui.checkBox_allow_other_filetypes,
        )
        for widget in option_widgets:
            widget.setEnabled(is_enable)

    def _bind_signal(self):
        """绑定控件信号"""
        self.ui.spinBox_pages_lower_limit.valueChanged.connect(self.ChangePagesLowerLimit.emit)
        self.ui.checkBox_analyze_archive.toggled.connect(self.ChangeIsAnalyzeArchive.emit)
        self.ui.checkBox_allow_other_filetypes.toggled.connect(self.ChangeIsAllowOtherFiletypes.emit)

    def _disable_mouse_wheel(self):
        """禁止通过滚轮修改选项"""
        option_widgets = (
            self.ui.spinBox_pages_lower_limit,
        )
        for widget in option_widgets:
            widget.installEventFilter(self)

    def eventFilter(self, obj, event):
        """拦截下拉框和数值框的滚轮事件"""
        if event.type() == QEvent.Wheel:
            if isinstance(obj, (QComboBox, QSpinBox)):
                return True
        return super().eventFilter(obj, event)


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = SettingComicViewer()
    program_ui.show()
    app_.exec()
