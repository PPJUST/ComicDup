from typing import List

import natsort

from common.class_comic import ComicInfoBase
from common.class_order import ORDER_KEYS, ORDER_DIRECTIONS, OrderKey, OrderDirection


def _is_descending(sort_direction):
    """判断是否为倒序，同时兼容传入排序方向类与其实例"""
    return (isinstance(sort_direction, OrderDirection.Descending) or
            sort_direction == OrderDirection.Descending)


class SimilarResultPreviewModel:
    """相似匹配结果模块的模型组件"""

    def sort_item(self, group: List[ComicInfoBase], sort_key: ORDER_KEYS, sort_direction: ORDER_DIRECTIONS):
        """排序相似组内元素"""
        is_reverse = _is_descending(sort_direction)
        if isinstance(group, set):  # 兼容误传的集合类型
            group = list(group)

        if sort_key == OrderKey.Filesize:
            group.sort(key=self._item_filesize_key, reverse=is_reverse)
        elif sort_key == OrderKey.FileTime:
            group.sort(key=self._item_filetime_key, reverse=is_reverse)
        elif sort_key == OrderKey.Pages:
            group.sort(key=self._item_pages_key, reverse=is_reverse)
        elif sort_key == OrderKey.Filename:
            group.sort(key=self._item_filename_key, reverse=is_reverse)
        elif sort_key == OrderKey.ParentDirpath:
            group.sort(key=self._item_dirpath_key, reverse=is_reverse)
        elif sort_key == OrderKey.ComicPoint:
            group.sort(key=self._item_point_key, reverse=is_reverse)
        else:
            raise ValueError('排序键错误')

        return group

    def sort_groups(self, group_list: List[List[ComicInfoBase]], sort_key: ORDER_KEYS,
                    sort_direction: ORDER_DIRECTIONS):
        """排序相似组"""
        is_reverse = _is_descending(sort_direction)
        if isinstance(group_list, set):  # 兼容误传的集合类型
            group_list = list(group_list)

        # 文件名与父目录使用自然排序，其余按键值排序
        if sort_key == OrderKey.Filename:
            return natsort.os_sorted(group_list, key=self._group_filename_key, reverse=is_reverse)
        if sort_key == OrderKey.ParentDirpath:
            return natsort.os_sorted(group_list, key=self._group_dirpath_key, reverse=is_reverse)

        if sort_key == OrderKey.Filesize:
            group_list.sort(key=self._group_filesize_key, reverse=is_reverse)
        elif sort_key == OrderKey.Pages:
            group_list.sort(key=self._group_pages_key, reverse=is_reverse)
        else:
            raise ValueError('排序键错误')

        return group_list

    def _item_filesize_key(self, comic_info):
        if comic_info:
            return comic_info.filesize_bytes
        return 0

    def _item_filetime_key(self, comic_info):
        if comic_info:
            return comic_info.modified_time
        return 0

    def _item_pages_key(self, comic_info):
        if comic_info:
            return comic_info.page_count
        return 0

    def _item_filename_key(self, comic_info):
        if comic_info:
            return comic_info.filename
        return ''

    def _item_dirpath_key(self, comic_info):
        if comic_info:
            return comic_info.parent_dirpath
        return ''

    def _item_point_key(self, comic_info):
        if comic_info:
            return comic_info.calc_point()
        return 0

    def _group_filesize_key(self, group):
        if not group:
            return 0
        total = 0
        for comic_info in group:
            if comic_info:
                total += comic_info.filesize_bytes
        return total

    def _group_pages_key(self, group):
        if not group:
            return 0
        total = 0
        for comic_info in group:
            total += comic_info.page_count
        return total / len(group)

    def _group_filename_key(self, group):
        if not group:
            return ''
        filenames = []
        for comic_info in group:
            filenames.append(comic_info.filename)
        return natsort.os_sorted(filenames)[0]

    def _group_dirpath_key(self, group):
        if not group:
            return ''
        dirpaths = []
        for comic_info in group:
            dirpaths.append(comic_info.parent_dirpath)
        return natsort.os_sorted(dirpaths)[0]
