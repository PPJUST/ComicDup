from PySide6.QtWidgets import QApplication, QWidget

from components.widget_runtime_info.res.ui_runtime_info import Ui_Form

MAX_LINES = 500
DEFAULT_RUNTIME = '0:00:00'
DEFAULT_INDEX = '-'
DEFAULT_PROGRESS = '-/-'
TIME_TEXT_COLOR = 'black'
INFO_FONT_SIZE = 12


class RuntimeInfoViewer(QWidget):
    """运行信息模块的界面组件。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.lines_count = 0
        self.clear_step_info()

    def update_runtime_total(self, time_str: str):
        """更新任务运行总耗时。"""
        self.ui.label_runtime_total.setText(time_str)

    def update_runtime_current(self, time_str: str):
        """更新任务运行当前步骤耗时。"""
        self.ui.label_runtime_current.setText(time_str)

    def update_step_index(self, index: int):
        """更新当前步骤索引。"""
        self.ui.label_step_index.setText(str(index))

    def update_step_count(self, count: int):
        """更新步骤总数。"""
        self.ui.label_step_count.setText(str(count))

    def update_step_title(self, title: str):
        """更新当前步骤标题。"""
        self.ui.label_step_title.setText(title)

    def update_progress_current(self, progress: str):
        """更新任务运行当前步骤的内部进度。"""
        self.ui.label_progress_current.setText(progress)

    def clear_step_info(self):
        """清空步骤信息。"""
        self.update_runtime_total(DEFAULT_RUNTIME)
        self.update_runtime_current(DEFAULT_RUNTIME)
        self.update_step_index(DEFAULT_INDEX)
        self.update_step_count(DEFAULT_INDEX)
        self.update_step_title('')
        self.update_progress_current(DEFAULT_PROGRESS)

    def append_textline(self, time_str: str, color: str, text_info: str):
        """向文本框中添加一行带时间戳的富文本。"""
        if self.lines_count >= MAX_LINES:
            self.ui.textBrowser_runtime_info.clear()
            self.lines_count = 0

        content = (
            '<p>'
            f'<span style="color: {TIME_TEXT_COLOR}; font-size: {INFO_FONT_SIZE}px">{time_str}</span> '
            f'<span style="color: {color}; font-size: {INFO_FONT_SIZE}px">{text_info}</span>'
            '</p>'
        )
        self.ui.textBrowser_runtime_info.append(content)
        self.lines_count += 1


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = RuntimeInfoViewer()
    program_ui.show()
    app_.exec()
