import lzytools_Qt
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QLabel, QWidget

from components.widget_assembler_comics_preview.widget_comic_preview.res.icon_base64 import (
    ICON_ARCHIVE,
    ICON_DELETE,
    ICON_FOLDER,
    ICON_JUMP_TO,
    ICON_LEFT_ARROW,
    ICON_RIGHT_ARROW,
)
from components.widget_assembler_comics_preview.widget_comic_preview.res.label_image_preview import LabelImagePreview
from components.widget_assembler_comics_preview.widget_comic_preview.res.ui_comic_preview import Ui_Form

_FLOATING_LABEL_STYLE = 'color: blue; font-weight: bold;'
_RESERVED_HEIGHT = 45


class ComicPreviewViewer(QWidget):
    """漫画预览模块的界面组件"""

    PreviousPage = Signal(name='上一页')
    NextPage = Signal(name='下一页')
    OpenPath = Signal(name='打开文件路径')
    Delete = Signal(name='删除漫画')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.label_image_preview = LabelImagePreview()
        self.ui.verticalLayout_preview.addWidget(self.label_image_preview)

        self.label_filename = lzytools_Qt.TableWidgetHiddenOverLengthText(self)
        self.ui.horizontalLayout_filename.addWidget(self.label_filename)

        self.label_floating_image_info = self._create_floating_label(5, 5, 250)
        self.label_floating_similar = self._create_floating_label(5, 25, 50)

        self._bind_signal()
        self._set_icon()
        self._set_font()

    def show_image(self, preview_path: str):
        """显示图像"""
        self.label_image_preview.set_image(preview_path)
        self._show_image_info()

    def show_bytes_image(self, data: bytes, filename: str = None):
        """显示 bytes 图像"""
        self.label_image_preview.set_bytes_image(data, filename)
        self._show_image_info()

    def resize_image_size(self, parent_width: int, parent_height: int):
        """设置图片尺寸"""
        info_height = self.label_filename.height()
        info_height += self.ui.label_parent_dirpath.height()
        info_height += self.ui.toolButton_previous.height()
        image_height = parent_height - info_height - _RESERVED_HEIGHT
        self.label_image_preview.resize_image_size(parent_width, image_height)

    def set_icon_archive(self):
        """显示压缩文件图标"""
        self.ui.label_icon.setPixmap(lzytools_Qt.convert_base64_image_to_pixmap(ICON_ARCHIVE))

    def set_icon_folder(self):
        """显示文件夹图标"""
        self.ui.label_icon.setPixmap(lzytools_Qt.convert_base64_image_to_pixmap(ICON_FOLDER))

    def set_filesize(self, filesize: str):
        """设置文件大小"""
        self.ui.label_filesize.setText(filesize)

    def set_filename(self, filename: str):
        """设置文件名"""
        self.label_filename.set_text(filename)
        self.label_filename.setToolTip(filename)

    def set_parent_dirpath(self, parent_dirpath: str):
        """设置父级路径"""
        self.ui.label_parent_dirpath.setText(parent_dirpath)
        self.ui.label_parent_dirpath.setToolTip(parent_dirpath)

    def set_current_page(self, current_page: int):
        """设置当前页码"""
        self.ui.label_current_page.setText(str(current_page))

    def set_page_count(self, page_count: int):
        """设置总页数"""
        self.ui.label_page_count.setText(str(page_count))

    def show_similar(self, similar: str):
        """显示当前图片的相似度"""
        self.label_floating_similar.setText(similar)

    def _create_floating_label(self, x: int, y: int, width: int):
        """创建悬浮在图片左上角的标签"""
        label = QLabel(self)
        label.setGeometry(x, y, width, 20)
        label.setWindowFlags(Qt.WindowType.SubWindow)
        label.setStyleSheet(_FLOATING_LABEL_STYLE)
        label.show()
        return label

    def _show_image_info(self):
        """显示当前图片的尺寸、文件名和大小"""
        size = self.label_image_preview.pixmap_original.size()
        image_size = f'{size.width()}x{size.height()}'
        image_filename = self.label_image_preview.image_filename or ''
        image_filesize_kb = round(self.label_image_preview.image_filesize / 1024, 2)
        self.label_floating_image_info.setText(
            f'{image_size} {image_filename} {image_filesize_kb}KB')

    def _bind_signal(self):
        """绑定界面信号"""
        self.ui.toolButton_previous.clicked.connect(self.PreviousPage.emit)
        self.ui.toolButton_next.clicked.connect(self.NextPage.emit)
        self.ui.toolButton_open.clicked.connect(self.OpenPath.emit)
        self.ui.toolButton_delete.clicked.connect(self.Delete.emit)

    def _set_icon(self):
        """设置按钮图标"""
        icon_buttons = (
            (self.ui.toolButton_previous, ICON_LEFT_ARROW),
            (self.ui.toolButton_next, ICON_RIGHT_ARROW),
            (self.ui.toolButton_open, ICON_JUMP_TO),
            (self.ui.toolButton_delete, ICON_DELETE),
        )
        for button, icon in icon_buttons:
            pixmap = lzytools_Qt.convert_base64_image_to_pixmap(icon)
            button.setIcon(pixmap)

    def _set_font(self):
        """设置文件大小为粗体"""
        font = QFont()
        font.setBold(True)
        self.ui.label_filesize.setFont(font)
