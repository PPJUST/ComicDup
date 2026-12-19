import os

import lzytools

from common.class_config import FileType
from components.widget_assembler_similar_result_preview.comic_info_presenter_base import ComicInfoPresenterBase
from components.widget_assembler_similar_result_preview.widget_comic_info.comic_info_model import ComicInfoModel
from components.widget_assembler_similar_result_preview.widget_comic_info.comic_info_viewer import ComicInfoViewer
from components.widget_search_list.res.icon_base64 import ICON_FOLDER, ICON_ARCHIVE


class ComicInfoPresenter(ComicInfoPresenterBase):
    """单个漫画信息模块的桥梁组件（卡片视图）"""

    def __init__(self, viewer: ComicInfoViewer, model: ComicInfoModel):
        super().__init__(viewer, model)

    def set_color(self, color: str):
        """为漫画项的文本添加颜色"""
        self.viewer.set_color(color)

    def get_viewer(self) -> ComicInfoViewer:
        """获取 viewer"""
        return self.viewer

    def _show_comic_info(self):
        """在 viewer 上显示漫画信息"""
        comic_info = self.comic_info
        filetype = comic_info.filetype

        self.viewer.set_filetitle(comic_info.filetitle)
        self.viewer.set_parent_dirpath(comic_info.parent_dirpath)
        self.viewer.set_page_count(comic_info.page_count)
        if not comic_info.preview_path or not os.path.exists(comic_info.preview_path):
            try:
                comic_info.fix_preview_path()
            except Exception as e:
                print(f'生成预览图失败：{e}')
        self.viewer.set_preview(comic_info.preview_path)

        # 按文件类型显示图标
        if isinstance(filetype, FileType.Folder):
            self.viewer.set_filetype_icon(ICON_FOLDER)
        elif isinstance(filetype, FileType.Archive):
            self.viewer.set_filetype_icon(ICON_ARCHIVE)
        else:
            self.viewer.set_filetype_icon('')

        # 按文件类型显示文件大小
        if isinstance(filetype, FileType.Folder) or isinstance(filetype, FileType.Archive):
            bytes_size = comic_info.filesize_bytes
        else:
            bytes_size = 0
        self.viewer.set_filesize(lzytools.file.format_bytes_size(bytes_size))
