import os

import DoujinTools
import lzytools

from common.class_config import FileType
from components.widget_assembler_similar_result_preview.comic_info_presenter_base import ComicInfoPresenterBase
from components.widget_assembler_similar_result_preview.widget_comic_info_line.comic_info_line_model import (
    ComicInfoLineModel
)
from components.widget_assembler_similar_result_preview.widget_comic_info_line.comic_info_line_viewer import (
    ComicInfoLineViewer
)
from components.widget_search_list.res.icon_base64 import ICON_FOLDER, ICON_ARCHIVE


class ComicInfoLinePresenter(ComicInfoPresenterBase):
    """单个漫画信息模块的桥梁组件（行视图）"""

    def __init__(self, viewer: ComicInfoLineViewer, model: ComicInfoLineModel):
        super().__init__(viewer, model)

    def get_viewer(self) -> ComicInfoLineViewer:
        """获取 viewer"""
        return self.viewer

    def _show_comic_info(self):
        """在 viewer 上显示漫画信息"""
        comic_info = self.comic_info
        filetype = comic_info.filetype

        self.viewer.set_filepath(comic_info.filepath)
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

        self.viewer.set_page_count(comic_info.page_count)
        modified_time = lzytools.time.convert_duration_to_date(comic_info.modified_time, _format="%Y-%m-%d")
        self.viewer.set_file_time(modified_time)

        self._analyse_filetitle()

    def _analyse_filetitle(self):
        """分析漫画名，识别字段"""
        doujin_name = DoujinTools.name.DoujinshiName(self.comic_info.filetitle)

        self.viewer.set_attribute_circle_name(doujin_name.circle_names.get_value())
        self.viewer.set_attribute_artist_name(doujin_name.artist_names.get_value())
        self.viewer.set_attribute_language(doujin_name.language.get_value())
        self.viewer.set_attribute_translator(doujin_name.translators.get_value())
        self.viewer.set_attribute_special_indicators(doujin_name.special_indicators.get_value())
