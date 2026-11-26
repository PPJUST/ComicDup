import os.path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy


class LabelImagePreview(QLabel):
    """用于预览图片的 Label"""

    def __init__(self, parent=None, image_path: str = None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

        self.pixmap_original = None
        self.image_filename = None
        self.image_filesize = None

        if image_path:
            self.pixmap_original = QPixmap(image_path)
            self.image_filename = os.path.split(image_path)[1]
            self.image_filesize = os.path.getsize(image_path)

    def set_image(self, image_path: str = None):
        """从本地路径设置图片"""
        pixmap = QPixmap(image_path)
        filename = os.path.split(image_path)[1]
        filesize = os.path.getsize(image_path)
        self._set_image_data(pixmap, filename, filesize)

    def set_bytes_image(self, data: bytes, filename: str = None):
        """从字节数据设置图片"""
        pixmap = QPixmap()
        pixmap.loadFromData(data)

        image_filename = None
        if filename:
            image_filename = os.path.split(filename)[1]

        self._set_image_data(pixmap, image_filename, len(data))

    def resize_image_size(self, width: int, height: int):
        """按 Label 区域等比缩放图片"""
        if width <= 0 or height <= 0:
            return

        if self.pixmap_original and not self.pixmap_original.isNull():
            size = QSize(width, height)
            scaled_pixmap = self.pixmap_original.scaled(
                size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.setPixmap(scaled_pixmap)

    def _set_image_data(self, pixmap: QPixmap, filename: str, filesize: int):
        """保存图片信息并刷新显示"""
        self.pixmap_original = pixmap
        self.image_filename = filename
        self.image_filesize = filesize
        self.resize_image_size(self.width(), self.height())
