from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget

from components.widget_exec.res.ui_exec import Ui_Form


class ExecViewer(QWidget):
    """执行模块的界面组件。"""

    Start = Signal(name="开始查重")
    Stop = Signal(name="停止查重")
    LoadLastResult = Signal(name="加载上次结果")
    OpenAbout = Signal(name="打开程序说明")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.set_button_state_end()
        self._bind_signal()

    def set_button_state_start(self):
        """设置按钮状态-启动匹配状态"""
        button_states = (
            (self.ui.pushButton_start, False),
            (self.ui.pushButton_stop, True),
            (self.ui.pushButton_load_last_result, False),
        )
        self._set_buttons_state(button_states)

    def set_button_state_end(self):
        """设置按钮状态-结束匹配状态"""
        button_states = (
            (self.ui.pushButton_start, True),
            (self.ui.pushButton_stop, False),
            (self.ui.pushButton_load_last_result, True),
        )
        self._set_buttons_state(button_states)

    def _bind_signal(self):
        """绑定控件信号"""
        signal_slots = (
            (self.ui.pushButton_start.clicked, self.Start.emit),
            (self.ui.pushButton_stop.clicked, self.Stop.emit),
            (self.ui.pushButton_load_last_result.clicked, self.LoadLastResult.emit),
            (self.ui.pushButton_info.clicked, self.OpenAbout.emit),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)

    def _set_buttons_state(self, button_states):
        """批量设置按钮的启用状态"""
        for button, is_enable in button_states:
            button.setEnabled(is_enable)


if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication

    app_ = QApplication()
    program_ui = ExecViewer()
    program_ui.show()
    app_.exec()
