import os
from typing import List

import lzytools
from PySide6.QtCore import QObject, Signal

from common.class_comic import ComicInfoBase
from common.class_order import ORDER_KEYS, ORDER_DIRECTIONS
from components.widget_assembler_similar_result_preview import widget_similar_group_info
from components.widget_assembler_similar_result_preview.constants import VIEW_MODE_H, VIEW_MODE_V
from components.widget_assembler_similar_result_preview.widget_similar_group_info import SimilarGroupInfoPresenter
from components.widget_assembler_similar_result_preview.widget_similar_result_preview.similar_result_preview_model import (
    SimilarResultPreviewModel
)
from components.widget_assembler_similar_result_preview.widget_similar_result_preview.similar_result_preview_viewer import (
    SimilarResultPreviewViewer
)


class SimilarResultPreviewPresenter(QObject):
    """相似匹配结果模块的桥梁组件"""
    UpdateComicInfo = Signal(ComicInfoBase, name='更新数据库中的漫画信息')
    RenameComic = Signal(ComicInfoBase, ComicInfoBase, name='重命名漫画')

    def __init__(self, viewer: SimilarResultPreviewViewer, model: SimilarResultPreviewModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.item_view_type = VIEW_MODE_H  # 视图类型：h 横向，v 纵向
        self.comic_info_groups: List[List[ComicInfoBase]] = []  # 相似组列表
        self.comic_widgets_showed: List[SimilarGroupInfoPresenter] = []  # 当前页显示的相似组控件
        self.current_page = 1  # 当前页数
        self.total_page = 1  # 总页数
        self.show_group_count = 5  # 一页显示的组数
        self.is_reconfirm_before_delete = True  # 是否删除前再次确认

        # 绑定信号
        self.viewer.NextPage.connect(self.next_page)
        self.viewer.PreviousPage.connect(self.previous_page)
        self.viewer.ChangeShowGroupCount.connect(self.change_show_group_count)
        self.viewer.JumpPage.connect(self.jump_page)
        self.viewer.ViewModeHorizontal.connect(self._set_horizontal_view)
        self.viewer.ViewModeVertical.connect(self._set_vertical_view)

    def set_groups(self, comic_info_list_list: List[List[ComicInfoBase]]):
        """设置相似组列表"""
        self.comic_info_groups = comic_info_list_list
        self._calc_total_page()
        self._show_count_info()

    def show_page(self, show_page: int):
        """显示指定页的相似组"""
        self.viewer.clear()
        self.comic_widgets_showed = []

        index_start = (show_page - 1) * self.show_group_count
        index_end = index_start + self.show_group_count
        for index, group in enumerate(self.comic_info_groups[index_start:index_end], start=1):
            group_presenter = widget_similar_group_info.get_presenter()
            group_presenter.UpdateComicInfo.connect(self.UpdateComicInfo.emit)
            group_presenter.RenameComic.connect(self.replace_comic_info_class)
            group_presenter.set_view_mode(self.item_view_type)
            group_presenter.add_comics(group)
            group_presenter.set_group_index(index_start + index)
            group_presenter.set_is_reconfirm_before_delete(self.is_reconfirm_before_delete)

            self.comic_widgets_showed.append(group_presenter)
            self.viewer.add_similar_group(group_presenter.get_viewer())

    def previous_page(self):
        """上一页"""
        if self.current_page == 1:
            return
        self.current_page -= 1
        self.viewer.set_current_page(self.current_page)
        self.show_page(self.current_page)

    def next_page(self):
        """下一页"""
        if self.current_page == self.total_page:
            return
        self.current_page += 1
        self.viewer.set_current_page(self.current_page)
        self.show_page(self.current_page)

    def jump_page(self, page: int):
        """跳转页面"""
        self.current_page = page
        self.viewer.set_current_page(self.current_page)
        self.show_page(self.current_page)

    def sort_groups(self, sort_key: ORDER_KEYS, sort_direction: ORDER_DIRECTIONS):
        """排序相似组"""
        group_sorted = self.model.sort_groups(self.comic_info_groups, sort_key, sort_direction)
        self.set_groups(group_sorted)
        self.reload()

    def sort_groups_item(self, sort_key: ORDER_KEYS, sort_direction: ORDER_DIRECTIONS):
        """排序相似组内元素"""
        comic_info_groups_sorted = []
        for group in self.comic_info_groups:
            comic_info_groups_sorted.append(self.model.sort_item(group, sort_key, sort_direction))

        self.set_groups(comic_info_groups_sorted)
        self.reload()

    def reload(self):
        """重新加载第一页"""
        self.current_page = 1
        self.viewer.set_current_page(self.current_page)
        self.show_page(self.current_page)

    def replace_comic_info_class(self, old_comic_info_class: ComicInfoBase, new_comic_info_class: ComicInfoBase):
        """替换漫画信息类（重命名时使用）"""
        for group in self.comic_info_groups:
            for index in range(len(group)):
                if group[index] == old_comic_info_class:
                    group[index] = new_comic_info_class

        self.RenameComic.emit(old_comic_info_class, new_comic_info_class)

    def change_view_mode(self, mode: str):
        """修改视图类型，h 横向布局，v 纵向布局"""
        self.item_view_type = mode
        self.reload()

    def hide_complete_group(self):
        """隐藏已经完成处理的相似组，只保留至少两个本地文件仍存在的组"""
        similar_groups_filter = []
        for group in self.comic_info_groups:
            group_filter = []
            for comic_info in group:
                filepath = comic_info.filepath
                filesize = comic_info.filesize_bytes
                if os.path.exists(filepath) and filesize == lzytools.file.get_size(filepath):
                    group_filter.append(comic_info)

            if len(group_filter) >= 2:
                similar_groups_filter.append(group_filter)

        self.set_groups(similar_groups_filter)
        self.reload()

    def change_show_group_count(self, show_count: int):
        """修改一页显示的组数"""
        self.show_group_count = int(show_count)
        self._calc_total_page()
        self.reload()

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.is_reconfirm_before_delete = is_reconfirm
        for widget in self.comic_widgets_showed:
            widget.set_is_reconfirm_before_delete(is_reconfirm)

    def get_group_count(self):
        """获取组数"""
        return len(self.comic_info_groups)

    def get_viewer(self):
        """获取模块的 Viewer"""
        return self.viewer

    def clear(self):
        """清空结果"""
        self.viewer.clear()
        self.comic_info_groups.clear()
        self.comic_widgets_showed = []
        self.current_page = 1
        self.total_page = 1

    def _set_horizontal_view(self):
        """切换为横向视图"""
        self.change_view_mode(VIEW_MODE_H)

    def _set_vertical_view(self):
        """切换为纵向视图"""
        self.change_view_mode(VIEW_MODE_V)

    def _show_count_info(self):
        """显示统计信息"""
        items_count = 0
        filesize_count_bytes = 0
        for group in self.comic_info_groups:
            items_count += len(group)
            for comic_info in group:
                filesize_count_bytes += comic_info.filesize_bytes

        self.viewer.set_group_count(len(self.comic_info_groups))
        self.viewer.set_item_count(items_count)
        self.viewer.set_filesize_count(lzytools.file.format_bytes_size(filesize_count_bytes))

    def _calc_total_page(self):
        """计算总页数（向上整除）"""
        group_count = len(self.comic_info_groups)
        self.total_page = (group_count + self.show_group_count - 1) // self.show_group_count
        self.viewer.set_total_page(self.total_page)
