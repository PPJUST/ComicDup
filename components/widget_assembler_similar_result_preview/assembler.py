from typing import List

from PySide6.QtCore import Signal, QObject

from common.class_comic import ComicInfoBase
from common.class_order import ORDER_KEYS, ORDER_DIRECTIONS
from components.widget_assembler_similar_result_preview import widget_similar_result_preview


def _get_fingerprint(comic_info):
    """获取文件指纹"""
    return comic_info.fingerprint


def _get_real_filesize(comic_info):
    """获取实际文件大小"""
    return comic_info.get_real_filesize()


def _get_page_count(comic_info):
    """获取页数"""
    return comic_info.page_count


class AssemblerSimilarResultPreview(QObject):
    """相似匹配结果预览器组装器"""
    UpdateComicInfo = Signal(ComicInfoBase, name='更新数据库中的漫画信息')
    RenameComic = Signal(ComicInfoBase, ComicInfoBase, name='重命名漫画')

    def __init__(self):
        super().__init__()
        self.presenter = widget_similar_result_preview.get_presenter()
        self.similar_groups: List[List[ComicInfoBase]] = []  # 原始相似组列表
        self.presenter.UpdateComicInfo.connect(self.UpdateComicInfo.emit)
        self.presenter.RenameComic.connect(self.RenameComic.emit)

    def get_presenter(self):
        """获取 presenter"""
        return self.presenter

    def get_viewer(self):
        """获取 viewer"""
        return self.presenter.get_viewer()

    def show_similar_result(self):
        """显示相似结果"""
        self.presenter.reload()

    def sort_groups(self, sort_key: ORDER_KEYS, sort_direction: ORDER_DIRECTIONS):
        """排序相似组"""
        self.presenter.sort_groups(sort_key, sort_direction)

    def sort_groups_item(self, sort_key: ORDER_KEYS, sort_direction: ORDER_DIRECTIONS):
        """排序相似组内元素"""
        self.presenter.sort_groups_item(sort_key, sort_direction)

    def reload(self):
        """重新加载原始相似结果"""
        self._show_groups(self.similar_groups)

    def show_filter_result(self, similar_groups_filter: List[List[ComicInfoBase]]):
        """显示筛选后的相似匹配结果"""
        self._show_groups(similar_groups_filter)

    def hide_complete_group(self):
        """隐藏已经完成处理的相似组"""
        self.presenter.hide_complete_group()

    def show_same_item_in_group(self):
        """仅显示组内存在相同文件指纹的漫画项"""
        similar_groups_filter = []
        for group in self.similar_groups:
            group_filter = self._filter_by_duplicate_value(group, _get_fingerprint)
            if len(group_filter) >= 2:
                similar_groups_filter.append(group_filter)

        self.show_filter_result(similar_groups_filter)

    def show_same_filesize_item_in_group(self):
        """仅显示组内存在相同文件大小的漫画项"""
        similar_groups_filter = []
        for group in self.similar_groups:
            group_filter = self._filter_by_duplicate_value(group, _get_real_filesize, ignore_empty=True)
            if len(group_filter) >= 2:
                similar_groups_filter.append(group_filter)

        self.show_filter_result(similar_groups_filter)

    def show_similar_pages_item_in_group(self, pages_threshold: int = 30):
        """仅显示组内页数相近的漫画项"""
        similar_groups_filter = []
        for group in self.similar_groups:
            group_filter = self._filter_similar_pages(group, pages_threshold)
            if len(group_filter) >= 2:
                similar_groups_filter.append(group_filter)

        self.show_filter_result(similar_groups_filter)

    def set_groups(self, comic_info_lists: List[List[ComicInfoBase]]):
        """设置相似组列表"""
        self.similar_groups = comic_info_lists
        self.presenter.set_groups(comic_info_lists)

    def replace_comic_info_class(self, old_comic_info_class: ComicInfoBase, new_comic_info_class: ComicInfoBase):
        """替换漫画信息类（重命名时使用）"""
        for group in self.similar_groups:
            for index, comic_info in enumerate(group):
                if comic_info == old_comic_info_class:
                    group[index] = new_comic_info_class

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.presenter.set_is_reconfirm_before_delete(is_reconfirm)

    def clear(self):
        """清空结果"""
        self.presenter.clear()

    def _show_groups(self, groups: List[List[ComicInfoBase]]):
        """将指定相似组交给 presenter 显示"""
        self.presenter.set_groups(groups)
        self.presenter.reload()

    def _filter_by_duplicate_value(self, group, get_value, ignore_empty=False):
        """提取组内重复出现的漫画项，ignore_empty 为真时忽略空值"""
        values = []
        value_counts = {}
        for comic_info in group:
            value = get_value(comic_info)
            values.append(value)
            if ignore_empty and not value:
                continue
            value_counts[value] = value_counts.get(value, 0) + 1

        group_filter = []
        for index, comic_info in enumerate(group):
            if value_counts.get(values[index], 0) >= 2:
                group_filter.append(comic_info)
        return group_filter

    def _filter_similar_pages(self, group, pages_threshold):
        """提取组内与相邻项页数差异不超过阈值的漫画项"""
        group_sorted = sorted(group, key=_get_page_count)
        group_filter = []
        for index in range(len(group_sorted)):
            pages_current = group_sorted[index].page_count
            if index > 0:
                pages_previous = group_sorted[index - 1].page_count
                if abs(pages_current - pages_previous) <= pages_threshold:
                    group_filter.append(group_sorted[index])
                    continue
            if index + 1 < len(group_sorted):
                pages_next = group_sorted[index + 1].page_count
                if abs(pages_current - pages_next) <= pages_threshold:
                    group_filter.append(group_sorted[index])
        return group_filter
