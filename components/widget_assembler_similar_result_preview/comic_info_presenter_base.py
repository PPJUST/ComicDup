import os

import lzytools
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from common.class_comic import ComicInfoBase, ArchiveComicInfo, FolderComicInfo
from components.dialog_rename_comic import DialogRenameComic


class ComicInfoPresenterBase(QObject):
    """单个漫画信息模块的公共桥梁逻辑，卡片视图与行视图共用"""

    ComicDeleted = Signal(name='删除漫画')
    UpdateComicInfo = Signal(ComicInfoBase, name='更新数据库中的漫画信息')
    RenameComic = Signal(ComicInfoBase, ComicInfoBase, name='重命名漫画的新类')

    def __init__(self, viewer, model):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.comic_info: ComicInfoBase = None  # 当前显示的漫画信息类
        self.is_reconfirm_before_delete = True  # 删除前是否需要再次确认

        # 绑定信号
        self.viewer.OpenPath.connect(self.open_path)
        self.viewer.OpenDir.connect(self.open_dir)
        self.viewer.RefreshInfo.connect(self.refresh_info)
        self.viewer.Delete.connect(self.delete_comic)
        self.viewer.Rename.connect(self.rename_comic)

    def get_comic_path(self):
        """获取漫画路径"""
        return self.comic_info.filepath

    def get_comic_info(self):
        """获取漫画信息类"""
        return self.comic_info

    def set_comic_info(self, comic_info: ComicInfoBase):
        """设置需要显示的漫画信息类"""
        self.comic_info = comic_info
        self._show_comic_info()

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.is_reconfirm_before_delete = is_reconfirm

    def open_path(self):
        """打开漫画文件"""
        os.startfile(self.comic_info.filepath)

    def open_dir(self):
        """打开漫画所在目录并选中文件"""
        lzytools.file.open_parent_and_select(self.comic_info.filepath)

    def refresh_info(self):
        """刷新漫画信息"""
        self.comic_info.refresh()
        self.comic_info.save_preview_image()

        # 更新本地数据库并重新显示
        self.UpdateComicInfo.emit(self.comic_info)
        self.set_comic_info(self.comic_info)

    def delete_comic(self):
        """删除漫画文件，默认移至回收站"""
        if self.is_reconfirm_before_delete:
            reply = QMessageBox.question(
                self.viewer,
                '确认删除',
                '是否删除本地漫画（到回收站）',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                return

        lzytools.file.delete(self.comic_info.filepath, send_to_trash=True)
        self.ComicDeleted.emit()

    def rename_comic(self):
        """弹出重命名对话框"""
        dialog = DialogRenameComic()
        dialog.Rename.connect(self._renamed_comic)
        dialog.set_comic_path(self.comic_info.filepath)
        dialog.exec()

    def set_similarity(self, similarity: str):
        """设置相似度，参数为百分比文本，例如 90%"""
        self.viewer.set_similarity(similarity)

    def highlight_filesize(self):
        """高亮文件大小"""
        self.viewer.highlight_filesize()

    def highlight_pages(self):
        """高亮页数"""
        self.viewer.highlight_pages()

    def highlight_file_time(self):
        """高亮文件时间"""
        self.viewer.highlight_file_time()

    def highlight_filename(self):
        """高亮文件名"""
        self.viewer.highlight_filename()

    def get_viewer(self):
        """获取 viewer"""
        return self.viewer

    def _renamed_comic(self, new_comic_path: str):
        """重命名漫画后的处理"""
        old_comic_info = self.comic_info
        # 路径变更后需要生成新的漫画信息类
        if os.path.isfile(new_comic_path):
            new_comic_info = ArchiveComicInfo(new_comic_path)
        else:
            new_comic_info = FolderComicInfo(new_comic_path)

        self.comic_info = new_comic_info
        self.comic_info.save_preview_image()

        self.UpdateComicInfo.emit(self.comic_info)
        self.set_comic_info(self.comic_info)
        # 通知外部列表同步替换漫画信息类
        self.RenameComic.emit(old_comic_info, new_comic_info)

    def _show_comic_info(self):
        """将漫画信息显示到 viewer，由子类实现"""
        pass
