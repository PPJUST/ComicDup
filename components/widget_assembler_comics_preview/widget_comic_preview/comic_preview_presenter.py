import base64
import os

import lzytools
import lzytools_archive
import lzytools_image
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from common import function_image
from common.class_comic import ComicInfoBase
from common.class_config import FileType
from components.widget_assembler_comics_preview.widget_comic_preview.comic_preview_model import ComicPreviewModel
from components.widget_assembler_comics_preview.widget_comic_preview.comic_preview_viewer import ComicPreviewViewer
from components.widget_assembler_comics_preview.widget_comic_preview.res.icon_base64 import ICON_READ_FAILED

_HASH_TYPE = 'dhash'
_HASH_LENGTH = 144


def _is_folder(filetype):
    """判断漫画是否为文件夹类型"""
    return isinstance(filetype, FileType.Folder)


def _is_archive(filetype):
    """判断漫画是否为压缩文件类型"""
    return isinstance(filetype, FileType.Archive)


class ComicPreviewPresenter(QObject):
    """漫画预览模块的桥梁组件"""

    ComicDeleted = Signal(object, name='删除漫画')
    TurnPaged = Signal(object, name='翻页')

    def __init__(self, viewer: ComicPreviewViewer, model: ComicPreviewModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.comic_info: ComicInfoBase = None
        self.page_paths = []
        self.page_index = 1
        self.is_reconfirm_before_delete = True

        self._bind_signal()

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.is_reconfirm_before_delete = is_reconfirm

    def set_comic(self, comic_info: ComicInfoBase):
        """设置需要显示的漫画"""
        self.comic_info = comic_info
        self.page_paths = comic_info.get_page_paths()
        self.page_index = 1

        self._show_comic_info()
        self.show_page(self.page_index)

    def show_page(self, page_index: int):
        """显示指定页的图像，page_index 从 1 开始计数"""
        try:
            page_path = self.page_paths[page_index - 1]
            filetype = self.comic_info.filetype

            if _is_folder(filetype):
                if not os.path.exists(page_path):
                    raise OSError('图片不存在：' + page_path)
                self.viewer.show_image(page_path)
                return

            if _is_archive(filetype):
                image_bytes = lzytools_archive.read_image(self.comic_info.filepath, page_path)
                if not image_bytes:
                    raise ValueError('读取压缩包图片失败：' + page_path)
                self.viewer.show_bytes_image(image_bytes, page_path)
                return

            self._show_read_failed_image()
        except Exception:
            self._show_read_failed_image()

    def calc_current_image_hash(self):
        """计算当前显示图片的 hash 值"""
        if not self.page_paths:
            return ''

        filetype = self.comic_info.filetype
        page_path = self.page_paths[self.page_index - 1]

        if _is_folder(filetype):
            return function_image.calc_image_hash(page_path, _HASH_TYPE, _HASH_LENGTH)

        if _is_archive(filetype):
            return function_image.calc_archive_image_hash(
                self.comic_info.filepath, page_path, _HASH_TYPE, _HASH_LENGTH)

        return ''

    def compare_current_image_hash(self, compare_hash: str):
        """计算当前图片与指定 hash 的相似度，并显示在界面上"""
        try:
            self_hash = self.calc_current_image_hash()
            if not self_hash or not compare_hash:
                raise ValueError('图片hash值为空')
            similar = lzytools_image.calc_hash_similar(self_hash, compare_hash)
            # hash 位数不一致或计算无效时返回False，不能当作相似度0处理
            if isinstance(similar, bool):
                raise ValueError('图片hash值无效')
            similar_str = f'{int(similar * 100)}%'
            self.viewer.show_similar(similar_str)
        except Exception:
            self.viewer.show_similar('计算失败')

    def show_similar_info(self, info: str):
        """显示相似度信息"""
        self.viewer.show_similar(info)

    def clear_similar_info(self):
        """清除相似度信息"""
        self.viewer.show_similar('')

    def turn_to_previous_page(self, page_count: int = 1):
        """向前翻页"""
        self._apply_page_index(self._get_previous_page_index(page_count))

    def turn_to_next_page(self, page_count: int = 1):
        """向后翻页"""
        self._apply_page_index(self._get_next_page_index(page_count))

    def reset_page(self):
        """重置页码"""
        self._apply_page_index(1)

    def resize_image_size(self, width: int, height: int):
        """设置图片尺寸"""
        self.viewer.resize_image_size(width, height)

    def open_path(self):
        """打开漫画文件"""
        os.startfile(self.comic_info.filepath)

    def delete_comic(self):
        """删除当前漫画"""
        if self.is_reconfirm_before_delete and not self._confirm_delete():
            return

        lzytools.file.delete(self.comic_info.filepath, send_to_trash=True)
        self.ComicDeleted.emit(self)

    def get_viewer(self):
        """获取 viewer"""
        return self.viewer

    def _bind_signal(self):
        """绑定界面信号"""
        self.viewer.PreviousPage.connect(self.turn_to_previous_page)
        self.viewer.NextPage.connect(self.turn_to_next_page)
        self.viewer.OpenPath.connect(self.open_path)
        self.viewer.Delete.connect(self.delete_comic)

    def _show_comic_info(self):
        """显示漫画信息"""
        filetype = self.comic_info.filetype
        if _is_folder(filetype):
            self.viewer.set_icon_folder()
        elif _is_archive(filetype):
            self.viewer.set_icon_archive()

        filesize_str = lzytools.file.format_bytes_size(self.comic_info.filesize_bytes)
        self.viewer.set_filesize(filesize_str)
        self.viewer.set_filename(self.comic_info.filename)
        self.viewer.set_parent_dirpath(self.comic_info.parent_dirpath)
        self.viewer.set_page_count(self.comic_info.page_count)
        self.viewer.set_current_page(self.page_index)

    def _show_read_failed_image(self):
        """显示图片读取失败占位图"""
        image_bytes = base64.b64decode(ICON_READ_FAILED)
        self.viewer.show_bytes_image(image_bytes)

    def _get_previous_page_index(self, page_count: int):
        """获取向前翻页后的页码，首页继续向前时回到末页"""
        if not self.page_paths:
            return 1
        if self.page_index == 1:
            return len(self.page_paths)

        page_index = self.page_index - page_count
        if page_index < 1:
            return 1
        return page_index

    def _get_next_page_index(self, page_count: int):
        """获取向后翻页后的页码，末页继续向后时回到首页"""
        if not self.page_paths:
            return 1
        if self.page_index == len(self.page_paths):
            return 1

        page_index = self.page_index + page_count
        if page_index > len(self.page_paths):
            return len(self.page_paths)
        return page_index

    def _apply_page_index(self, page_index: int):
        """统一更新页码、图片和翻页通知"""
        self.page_index = page_index
        self.show_page(self.page_index)
        self.viewer.set_current_page(self.page_index)
        self.TurnPaged.emit(self)

    def _confirm_delete(self):
        """询问用户是否确认删除"""
        reply = QMessageBox.question(
            self.viewer,
            '确认删除',
            '是否删除本地漫画（到回收站）',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        return reply == QMessageBox.Yes
