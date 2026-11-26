import os

import lzytools_Qt
import lzytools_archive
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QPushButton, QHeaderView

from common.class_config import FileType
from components.widget_search_list.res.icon_base64 import ICON_ARCHIVE, ICON_FOLDER, ICON_WARNING


class TableWidgetFilelist(QTableWidget):
    """用于显示文件列表的表格控件"""
    PathsChanged = Signal(name="路径改变")

    COLUMN_DELETE = 0
    COLUMN_TYPE = 1
    COLUMN_NAME = 2
    COLUMN_PATH = 3

    DELETE_BUTTON_STYLE = """
        background-color: transparent;
        border: none;
        color: red;
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(4)
        self.setHorizontalHeaderLabels(["", "类型", "文件名", "文件路径"])
        self.verticalHeader().setVisible(False)

        header = self.horizontalHeader()
        header.setSectionResizeMode(self.COLUMN_DELETE, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(self.COLUMN_TYPE, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(self.COLUMN_NAME, QHeaderView.Stretch)
        header.setSectionResizeMode(self.COLUMN_PATH, QHeaderView.Stretch)

    def get_paths(self):
        """获取所有文件路径"""
        paths = []
        for row in range(self.rowCount()):
            paths.append(self.item(row, self.COLUMN_PATH).text())
        return paths

    def add_row(self, filepath):
        """添加一行数据"""
        self._append_row(filepath)
        self.PathsChanged.emit()

    def add_rows(self, filepaths):
        """批量添加多行数据"""
        added_count = 0
        for filepath in filepaths:
            self._append_row(filepath)
            added_count += 1
        if added_count > 0:
            self.PathsChanged.emit()

    def remove_row(self, row):
        """删除指定行"""
        self._remove_rows([row])

    def remove_useless_row(self):
        """删除无效行"""
        rows_to_remove = []
        for row in range(self.rowCount()):
            filepath = self.item(row, self.COLUMN_PATH).text()
            if not os.path.exists(filepath):
                rows_to_remove.append(row)
        self._remove_rows(rows_to_remove)

    def clear(self):
        """清空所有行"""
        if self.rowCount() == 0:
            return
        self.setRowCount(0)
        self.PathsChanged.emit()

    def _append_row(self, filepath):
        """在表格末尾插入一行，不触发路径改变信号"""
        row = self.rowCount()
        self.insertRow(row)

        button_delete = QPushButton("X")
        button_delete.setStyleSheet(self.DELETE_BUTTON_STYLE)
        button_delete.clicked.connect(self._remove_row_by_button)
        self.setCellWidget(row, self.COLUMN_DELETE, button_delete)

        item_icon = self._create_item("")
        item_icon.setIcon(self._get_filetype_icon(filepath))
        self.setItem(row, self.COLUMN_TYPE, item_icon)

        item_name = self._create_item(os.path.basename(filepath))
        self.setItem(row, self.COLUMN_NAME, item_name)

        item_path = self._create_item(filepath)
        self.setItem(row, self.COLUMN_PATH, item_path)

    def _create_item(self, text):
        """创建不可编辑的表格项"""
        item = QTableWidgetItem(text)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        item.setToolTip(text)
        return item

    def _get_filetype_icon(self, filepath):
        """根据文件类型获取图标"""
        filetype = self.check_filetype(filepath)
        if isinstance(filetype, FileType.Archive):
            icon_data = ICON_ARCHIVE
        elif isinstance(filetype, FileType.Folder):
            icon_data = ICON_FOLDER
        else:
            icon_data = ICON_WARNING
        return lzytools_Qt.convert_base64_image_to_pixmap(icon_data)

    def _remove_row_by_button(self, checked=False):
        """删除删除按钮所在的行"""
        button = self.sender()
        for row in range(self.rowCount()):
            if self.cellWidget(row, self.COLUMN_DELETE) is button:
                self.remove_row(row)
                return

    def _remove_rows(self, rows):
        """批量删除行，并在实际删除后通知外部"""
        removed = False
        for row in sorted(rows, reverse=True):
            if 0 <= row < self.rowCount():
                self.removeRow(row)
                removed = True
        if removed:
            self.PathsChanged.emit()

    @staticmethod
    def check_filetype(filepath):
        """检查文件类型，仅识别文件夹/压缩文件"""
        if not os.path.exists(filepath):
            return FileType.Error()
        if os.path.isdir(filepath):
            return FileType.Folder()
        if lzytools_archive.is_archive(filepath) or lzytools_archive.is_archive_by_filename(
                os.path.basename(filepath)):
            return FileType.Archive()
        return FileType.Unknown()
