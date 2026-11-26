import lzytools_Qt
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication, QDialog

from components.dialog_match_result_cache.res.icon_base64 import ICON_DELETE, ICON_RESTORE, ICON_OUTPUT
from components.dialog_match_result_cache.res.ui_match_result_cache import Ui_Dialog


class MatchResultCacheViewer(QDialog):
    """匹配结果缓存模块的界面组件"""
    Restore = Signal(str, name='还原缓存文件')
    Output = Signal(str, name='导出缓存文件')
    Delete = Signal(str, name='删除缓存文件')
    ShowInfo = Signal(name='显示信息')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)

        # 按行汇总控件，后续统一遍历处理
        self.lines = self._create_lines()

        self._init_buttons()
        self._set_icon()
        self._bind_signal()

    def _create_lines(self):
        """收集每一行的控件"""
        lines = [
            {
                'filename': self.ui.label_filename_1,
                'date': self.ui.label_date_1,
                'group_count': self.ui.label_group_count_1,
                'size_count': self.ui.label_size_count_1,
                'restore': self.ui.pushButton_restore_1,
                'output': self.ui.pushButton_output_1,
                'delete': self.ui.toolButton_delete_1,
            },
            {
                'filename': self.ui.label_filename_2,
                'date': self.ui.label_date_2,
                'group_count': self.ui.label_group_count_2,
                'size_count': self.ui.label_size_count_2,
                'restore': self.ui.pushButton_restore_2,
                'output': self.ui.pushButton_output_2,
                'delete': self.ui.toolButton_delete_2,
            },
            {
                'filename': self.ui.label_filename_3,
                'date': self.ui.label_date_3,
                'group_count': self.ui.label_group_count_3,
                'size_count': self.ui.label_size_count_3,
                'restore': self.ui.pushButton_restore_3,
                'output': self.ui.pushButton_output_3,
                'delete': self.ui.toolButton_delete_3,
            },
            {
                'filename': self.ui.label_filename_4,
                'date': self.ui.label_date_4,
                'group_count': self.ui.label_group_count_4,
                'size_count': self.ui.label_size_count_4,
                'restore': self.ui.pushButton_restore_4,
                'output': self.ui.pushButton_output_4,
                'delete': self.ui.toolButton_delete_4,
            },
            {
                'filename': self.ui.label_filename_5,
                'date': self.ui.label_date_5,
                'group_count': self.ui.label_group_count_5,
                'size_count': self.ui.label_size_count_5,
                'restore': self.ui.pushButton_restore_5,
                'output': self.ui.pushButton_output_5,
                'delete': self.ui.toolButton_delete_5,
            },
        ]
        return lines

    def set_line(self, index: int, match_result_file_info=None):
        """设置指定行的信息，index 从 1 开始；没有信息时清空该行并禁用按钮"""
        line = self.lines[index - 1]

        if match_result_file_info is None:
            filename = ''
            file_date = ''
            group_count = ''
            size_count = ''
        else:
            filename = match_result_file_info.filename
            file_date = match_result_file_info.date
            group_count = match_result_file_info.group_count
            size_count = match_result_file_info.size_count

        line['filename'].setText(str(filename))
        line['date'].setText(str(file_date))
        line['group_count'].setText(str(group_count))
        line['size_count'].setText(str(size_count))

        button_state = match_result_file_info is not None
        line['restore'].setEnabled(button_state)
        line['output'].setEnabled(button_state)
        line['delete'].setEnabled(button_state)

    def _init_buttons(self):
        """初始时所有按钮不可用"""
        for line in self.lines:
            line['restore'].setEnabled(False)
            line['output'].setEnabled(False)
            line['delete'].setEnabled(False)

    def _set_icon(self):
        """设置按钮图标"""
        restore_icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_RESTORE)
        output_icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_OUTPUT)
        delete_icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_DELETE)

        for line in self.lines:
            line['restore'].setIcon(restore_icon)
            line['output'].setIcon(output_icon)
            line['delete'].setIcon(delete_icon)

    def _bind_signal(self):
        """绑定按钮信号"""
        for line in self.lines:
            self._bind_line_signal(line)

    def _bind_line_signal(self, line):
        """绑定单行内三个按钮的信号"""
        filename_label = line['filename']
        line['restore'].clicked.connect(lambda: self.Restore.emit(filename_label.text()))
        line['output'].clicked.connect(lambda: self.Output.emit(filename_label.text()))
        line['delete'].clicked.connect(lambda: self.Delete.emit(filename_label.text()))

    def exec(self):
        self.ShowInfo.emit()
        super().exec()


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = MatchResultCacheViewer()
    program_ui.show()
    app_.exec()
