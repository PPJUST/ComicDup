import lzytools_Qt
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget, QApplication, QFileDialog

from components.widget_search_list.res.icon_base64 import ICON_CLEAR, ICON_ADD
from components.widget_search_list.res.table_widget_filelist import TableWidgetFilelist
from components.widget_search_list.res.ui_search_list import Ui_Form


class SearchListViewer(QWidget):
    """搜索列表模块的界面组件"""
    DropFiles = Signal(object, name="拖入文件")
    PathsChanged = Signal(name="路径改变")
    JumpToRunningInfoPage = Signal(name="跳转至运行信息页")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self.setAcceptDrops(True)

        self.table_widget_filelist = TableWidgetFilelist(self)
        self.table_widget_filelist.PathsChanged.connect(self.PathsChanged.emit)
        self.ui.layout_filelist.addWidget(self.table_widget_filelist)

        self.ui.pushButton_add_files.clicked.connect(self._choose_files)
        self.ui.pushButton_add_folders.clicked.connect(self._choose_folder)
        self.ui.pushButton_delete_useless_path.clicked.connect(self.remove_useless_row)
        self.ui.pushButton_clear.clicked.connect(self.clear)
        self.ui.pushButton_jump_to_info_page.clicked.connect(self.JumpToRunningInfoPage.emit)

        self._set_button_icons()

    def add_row(self, filepath: str):
        """添加新的文件行"""
        self.table_widget_filelist.add_row(filepath)

    def add_rows(self, filepaths: list):
        """批量添加新的文件行"""
        self.table_widget_filelist.add_rows(filepaths)

    def remove_useless_row(self):
        """删除无效行"""
        self.table_widget_filelist.remove_useless_row()

    def get_paths(self) -> list:
        """获取所有文件路径"""
        return self.table_widget_filelist.get_paths()

    def clear(self):
        """清空列表"""
        self.table_widget_filelist.clear()

    def _set_button_icons(self):
        """设置按钮图标"""
        buttons_and_icons = (
            (self.ui.pushButton_add_files, ICON_ADD),
            (self.ui.pushButton_add_folders, ICON_ADD),
            (self.ui.pushButton_delete_useless_path, ICON_CLEAR),
            (self.ui.pushButton_clear, ICON_CLEAR),
        )
        for button, icon_data in buttons_and_icons:
            button.setIcon(lzytools_Qt.convert_base64_image_to_pixmap(icon_data))

    def _choose_files(self):
        """弹出文件选择框"""
        paths = QFileDialog.getOpenFileNames(self, "选择文件", "", "All Files (*)")[0]
        if paths:
            self.DropFiles.emit(paths)

    def _choose_folder(self):
        """弹出文件夹选择框"""
        path = QFileDialog.getExistingDirectory(self, "选择文件夹", "")
        if path:
            self.DropFiles.emit(path)

    def _has_urls(self, event):
        """判断拖拽数据中是否包含文件路径"""
        return event.mimeData().hasUrls()

    def dropEvent(self, event):
        if not self._has_urls(event):
            return
        paths = []
        for url in event.mimeData().urls():
            paths.append(url.toLocalFile())
        self.DropFiles.emit(paths)
        event.acceptProposedAction()

    def dragEnterEvent(self, event):
        if self._has_urls(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if self._has_urls(event):
            event.acceptProposedAction()
        else:
            event.ignore()


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = SearchListViewer()
    program_ui.show()
    app_.exec()
