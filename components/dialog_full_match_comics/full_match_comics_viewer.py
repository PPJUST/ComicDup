from typing import Optional

import lzytools
import lzytools_Qt
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QApplication, QDialog, QPushButton, QLabel

from components.dialog_full_match_comics.res.icon_base64 import ICON_RIGHT, ICON_WARNING, ICON_ERROR
from components.dialog_full_match_comics.res.ui_full_match_comics import Ui_Dialog

TABLE_HEADERS = ["主编号", "次编号", "比对情况"]


class FullMatchComicsViewer(QDialog):
    """全量对比模块的界面组件"""

    FullMatch = Signal(name='全量匹配')
    OpenMainComicPage = Signal(int, name='打开主漫画页面')
    OpenCompComicPage = Signal(int, name='打开次漫画页面')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)

        self.ui.checkBox_show_diff_pages.setChecked(True)
        self._init_table()
        self._bind_signal()

    def show_simple_result(self, result: str):
        """显示简单结果"""
        current_time = lzytools.time.get_current_time()
        self.ui.textBrowser_simple_result.setText(f'{current_time}\n{result}')

    def add_combobox_items(self, items: list[str]):
        """添加下拉框项目"""
        self.ui.comboBox_main_comic.addItems(items)
        self.ui.comboBox_comp_comic.addItems(items)
        if items:
            self.ui.comboBox_main_comic.setCurrentIndex(0)
            # 只有一本漫画时次编号也只保留第0项，避免设置无效索引导致文本为空
            self.ui.comboBox_comp_comic.setCurrentIndex(1 if len(items) >= 2 else 0)

    def clear_combobox_items(self):
        """清空下拉框项目"""
        self.ui.comboBox_main_comic.clear()
        self.ui.comboBox_comp_comic.clear()

    def get_main_comic_index(self) -> int:
        """获取主漫画编号"""
        return self._get_comic_index(self.ui.comboBox_main_comic.currentText())

    def get_comp_comic_index(self) -> int:
        """获取对比漫画编号"""
        return self._get_comic_index(self.ui.comboBox_comp_comic.currentText())

    def add_index_button(self, main_index: Optional[int] = None, comp_index: Optional[int] = None):
        """添加一行页码按钮和比对状态"""
        row = self.ui.tableWidget_details_pages.rowCount()
        self.ui.tableWidget_details_pages.insertRow(row)

        if main_index is not None:
            self._add_page_button(row, 0, main_index, self._open_page_main_comic)
        if comp_index is not None:
            self._add_page_button(row, 1, comp_index, self._open_page_comp_comic)

        self._add_status_label(row, main_index, comp_index)

    def hide_matched_pages(self):
        """按“仅显示差异页面”选项隐藏已匹配的页码行"""
        table = self.ui.tableWidget_details_pages
        only_diff = self.ui.checkBox_show_diff_pages.isChecked()
        for row in range(table.rowCount()):
            cell_main = table.cellWidget(row, 0)
            cell_comp = table.cellWidget(row, 1)
            is_matched = cell_main is not None and cell_comp is not None
            if only_diff and is_matched:
                table.hideRow(row)
            else:
                table.showRow(row)

    def _init_table(self):
        """初始化表格控件"""
        table = self.ui.tableWidget_details_pages
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(TABLE_HEADERS)
        table.resizeColumnsToContents()
        table.verticalHeader().setVisible(False)

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.ui.pushButton_match.clicked, self._clear_info),
            (self.ui.pushButton_quit.clicked, self.close),
            (self.ui.checkBox_show_diff_pages.stateChanged, self.hide_matched_pages),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)

    def _clear_info(self):
        """清空信息并重新匹配"""
        self.ui.textBrowser_simple_result.setText('检查中...')
        self.ui.tableWidget_details_pages.setRowCount(0)
        self.FullMatch.emit()

    def _get_comic_index(self, text: str) -> int:
        """从下拉框文本中解析漫画编号，无有效文本时返回0"""
        if not text:
            return 0
        try:
            return int(text.split(' - ')[0])
        except (ValueError, IndexError):
            return 0

    def _add_page_button(self, row: int, column: int, index: int, slot):
        """在表格单元格中添加页码按钮"""
        button = QPushButton(str(index))
        self.ui.tableWidget_details_pages.setCellWidget(row, column, button)
        button.clicked.connect(slot)

    def _add_status_label(self, row: int, main_index: Optional[int], comp_index: Optional[int]):
        """在表格单元格中添加比对状态图标"""
        if main_index is None or comp_index is None:
            icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_ERROR)
        elif main_index == comp_index:
            icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_RIGHT)
        else:
            icon = lzytools_Qt.convert_base64_image_to_pixmap(ICON_WARNING)

        label = QLabel()
        label.setPixmap(icon)
        label.setAlignment(Qt.AlignCenter)
        self.ui.tableWidget_details_pages.setCellWidget(row, 2, label)

    def _open_page_main_comic(self):
        """打开主漫画页面"""
        self._emit_page_signal(self.OpenMainComicPage)

    def _open_page_comp_comic(self):
        """打开次漫画页面"""
        self._emit_page_signal(self.OpenCompComicPage)

    def _emit_page_signal(self, signal):
        """根据按钮文本发送打开页面的信号"""
        button = self.sender()
        signal.emit(int(button.text()))


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = FullMatchComicsViewer()
    program_ui.show()
    app_.exec()
