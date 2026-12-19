import os
from typing import List

import lzytools.file
from PySide6.QtCore import QObject

from common import function_match_pages
from common.class_comic import ComicInfoBase
from common.class_config import FileType
from components.dialog_full_match_comics.full_match_comics_model import FullMatchComicsModel
from components.dialog_full_match_comics.full_match_comics_viewer import FullMatchComicsViewer


class FullMatchComicsPresenter(QObject):
    """全量对比模块的桥梁组件"""

    def __init__(self, viewer: FullMatchComicsViewer, model: FullMatchComicsModel):
        super().__init__()
        self.viewer = viewer
        self.model = model
        self.comic_info_group = []

        self._bind_signal()

    def set_comic_info_group(self, comic_info_group: List[ComicInfoBase]):
        """设置漫画信息组"""
        self.comic_info_group = comic_info_group
        self.viewer.clear_combobox_items()

        items = []
        for index, comic_info in enumerate(comic_info_group, start=1):
            items.append(f'{index} - {comic_info.filename}')
        self.viewer.add_combobox_items(items)

    def full_match(self):
        """执行全量对比"""
        if len(self.comic_info_group) < 2:
            self.viewer.show_simple_result('错误，漫画数量不足两本，无法进行全量对比')
            return
        comic_1_index = self.viewer.get_main_comic_index()
        comic_2_index = self.viewer.get_comp_comic_index()

        if comic_1_index == comic_2_index:
            self.viewer.show_simple_result('错误，编号相同，请重新选择')
            return

        comic_1_info = self._get_comic_info(comic_1_index, '主')
        if comic_1_info is None:
            return
        comic_2_info = self._get_comic_info(comic_2_index, '次')
        if comic_2_info is None:
            return

        page_matches = function_match_pages.match_pages(comic_1_info, comic_2_info)
        result = function_match_pages.check_match_result(comic_1_info, comic_2_info, page_matches)
        self.viewer.show_simple_result(result.text)
        self._show_page_details(comic_1_info, comic_2_info, page_matches)

    def open_main_comic_page(self, index: int):
        """打开主漫画页面"""
        self._open_comic_page(self.viewer.get_main_comic_index(), index)

    def open_comp_comic_page(self, index: int):
        """打开次漫画页面"""
        self._open_comic_page(self.viewer.get_comp_comic_index(), index)

    def exec(self):
        """显示对话框"""
        self.viewer.exec()

    def get_viewer(self):
        """获取视图组件"""
        return self.viewer

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.viewer.FullMatch, self.full_match),
            (self.viewer.OpenMainComicPage, self.open_main_comic_page),
            (self.viewer.OpenCompComicPage, self.open_comp_comic_page),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)

    def _get_comic_info(self, index: int, name: str):
        """按编号获取漫画信息；编号超出范围时提示并返回 None"""
        if index < 1 or index > len(self.comic_info_group):
            self.viewer.show_simple_result(f'错误，{name}漫画编号超出范围，请重新选择')
            return None
        return self.comic_info_group[index - 1]

    def _show_page_details(self, comic_1_info: ComicInfoBase, comic_2_info: ComicInfoBase,
                           page_matches: dict):
        """显示详细页码对应表"""
        matched_pages_2 = set(page_matches.values())
        for page_1 in range(1, comic_1_info.page_count + 1):
            self.viewer.add_index_button(page_1, page_matches.get(page_1))
        for page_2 in range(1, comic_2_info.page_count + 1):
            if page_2 not in matched_pages_2:
                self.viewer.add_index_button(None, page_2)
        self.viewer.hide_matched_pages()

    def _open_comic_page(self, comic_index: int, page_index: int):
        """打开指定漫画的指定页"""
        if comic_index < 1 or comic_index > len(self.comic_info_group):
            return
        comic_info = self.comic_info_group[comic_index - 1]
        if isinstance(comic_info.filetype, FileType.Folder):
            lzytools.file.open_parent_and_select(comic_info.page_paths[page_index - 1])
        else:
            os.startfile(comic_info.filepath)
