import os
from typing import List, Union

import DoujinTools
import lzytools
import lzytools_image
from PySide6.QtCore import QObject, Signal

from common.class_comic import ComicInfoBase, _BASE_COLOR
from common.class_sign import SignStatus, TYPE_SIGN_STATUS
from components import widget_assembler_comics_preview
from components.widget_assembler_comics_preview import AssemblerDialogComicsPreview
from components.widget_assembler_similar_result_preview import widget_comic_info, widget_comic_info_line
from components.widget_assembler_similar_result_preview.constants import VIEW_MODE_H
from components.widget_assembler_similar_result_preview.widget_comic_info import ComicInfoPresenter
from components.widget_assembler_similar_result_preview.widget_comic_info_line import ComicInfoLinePresenter
from components.widget_assembler_similar_result_preview.widget_similar_group_info.similar_group_info_model import (
    SimilarGroupInfoModel
)
from components.widget_assembler_similar_result_preview.widget_similar_group_info.similar_group_info_viewer import (
    SimilarGroupInfoViewer
)


class SimilarGroupInfoPresenter(QObject):
    """单个相似组信息模块的桥梁组件"""
    UpdateComicInfo = Signal(ComicInfoBase, name='更新数据库中的漫画信息')
    RenameComic: Signal = Signal(ComicInfoBase, ComicInfoBase, name='重命名漫画的新类')

    def __init__(self, viewer: SimilarGroupInfoViewer, model: SimilarGroupInfoModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.item_view_type = VIEW_MODE_H  # 视图类型：h 横向，v 纵向
        self.comic_info_list: List[ComicInfoBase] = []  # 内部漫画项的漫画信息类列表
        self.comics_presenter: List[Union[ComicInfoPresenter, ComicInfoLinePresenter]] = []  # 内部漫画项的桥梁组件
        self.dialog_comics_preview: AssemblerDialogComicsPreview = widget_assembler_comics_preview.get_assembler()

        # 绑定信号
        self.viewer.Preview.connect(self.preview)
        self.dialog_comics_preview.ComicDeleted.connect(self.dialog_comic_deleted)

    def set_view_mode(self, mode: str):
        """设置当前组的视图模式，h 横向视图，v 纵向视图"""
        self.item_view_type = mode

    def set_group_index(self, index: int):
        """设置当前组的编号"""
        self.viewer.set_group_index(index)

    def add_comics(self, comic_info_list: List[ComicInfoBase]):
        """批量添加内部漫画信息项"""
        self.viewer.set_view_mode(self.item_view_type)

        for comic_info in comic_info_list:
            self.add_comic(comic_info)

        self.set_item_count()
        self.set_item_size()
        self.set_similarity()
        if self.item_view_type == VIEW_MODE_H:
            self.highlight_same_comics()
        else:
            self.highlight_best_attribute()
        self.set_group_sign(SignStatus.Pending)

    def add_comic(self, comic_info: ComicInfoBase):
        """添加内部漫画信息项，跳过本地已不存在的项目"""
        filepath = comic_info.filepath
        if not os.path.exists(filepath):
            return

        self.comic_info_list.append(comic_info)
        if self.item_view_type == VIEW_MODE_H:
            comic_info_presenter = widget_comic_info.get_presenter()
        else:
            comic_info_presenter = widget_comic_info_line.get_presenter()

        comic_info_presenter.set_comic_info(comic_info)
        comic_info_presenter.ComicDeleted.connect(self.comic_deleted)
        comic_info_presenter.UpdateComicInfo.connect(self.UpdateComicInfo.emit)
        comic_info_presenter.RenameComic.connect(self.replace_comic_info_class)
        self.comics_presenter.append(comic_info_presenter)
        self.viewer.add_widget(comic_info_presenter.get_viewer())

    def replace_comic_info_class(self, old_comic_info_class: ComicInfoBase, new_comic_info_class: ComicInfoBase):
        """替换漫画信息类（重命名时使用）"""
        for index in range(len(self.comic_info_list)):
            if self.comic_info_list[index] == old_comic_info_class:
                self.comic_info_list[index] = new_comic_info_class

        self.RenameComic.emit(old_comic_info_class, new_comic_info_class)

    def preview(self):
        """预览当前组内的所有漫画"""
        for comic_info in self.comic_info_list:
            self.dialog_comics_preview.add_comic(comic_info)

        self.dialog_comics_preview.exec()
        self.dialog_comics_preview.clear()

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        for widget in self.comics_presenter:
            widget.set_is_reconfirm_before_delete(is_reconfirm)

        self.dialog_comics_preview.set_is_reconfirm_before_delete(is_reconfirm)

    def comic_deleted(self):
        """当前组中某个漫画被删除后的操作"""
        self._remove_comic_presenter(self.sender())

    def dialog_comic_deleted(self, deleted_comic_info: ComicInfoBase):
        """预览器中某个漫画被删除后的操作"""
        for widget_presenter in self.comics_presenter:
            if widget_presenter.get_comic_info() == deleted_comic_info:
                self._remove_comic_presenter(widget_presenter)
                return

        raise RuntimeError('未找到对应的控件')

    def highlight_same_comics(self):
        """以同种颜色高亮相同页码、相同文件大小的漫画项"""
        color_dict = {}
        for widget_presenter in self.comics_presenter:
            comic_info = widget_presenter.get_comic_info()
            comic_key = '{}_{}'.format(comic_info.page_count, comic_info.get_real_filesize())
            if comic_key not in color_dict:
                # 取模实现颜色循环使用
                color_dict[comic_key] = _BASE_COLOR[len(color_dict) % len(_BASE_COLOR)]
            widget_presenter.set_color(color_dict[comic_key])

    def highlight_best_attribute(self):
        """高亮每个属性中的最优项"""
        self.highlight_comic_filesize()
        self.highlight_comic_pages()
        self.highlight_filename()
        self.highlight_file_time()

    def highlight_comic_filesize(self):
        """高亮文件大小最大的漫画的文本"""
        max_filesize = self._get_max_attribute('filesize_bytes')
        for widget_presenter in self.comics_presenter:
            if widget_presenter.get_comic_info().filesize_bytes == max_filesize:
                widget_presenter.highlight_filesize()

    def highlight_comic_pages(self):
        """高亮页数最多的漫画的文本"""
        max_pages = self._get_max_attribute('page_count')
        for widget_presenter in self.comics_presenter:
            if widget_presenter.get_comic_info().page_count == max_pages:
                widget_presenter.highlight_pages()

    def highlight_file_time(self):
        """高亮文件时间最新的漫画的文本"""
        newest_time = self._get_max_attribute('modified_time')
        for widget_presenter in self.comics_presenter:
            if widget_presenter.get_comic_info().modified_time == newest_time:
                widget_presenter.highlight_file_time()

    def highlight_filename(self):
        """高亮标签数量最多的漫画的文本"""
        max_tag_count = 0
        for widget_presenter in self.comics_presenter:
            tag_count = self._get_tag_count(widget_presenter.get_comic_info())
            if tag_count > max_tag_count:
                max_tag_count = tag_count

        for widget_presenter in self.comics_presenter:
            if self._get_tag_count(widget_presenter.get_comic_info()) == max_tag_count:
                widget_presenter.highlight_filename()

    def get_viewer(self):
        """获取模块的 Viewer"""
        return self.viewer

    def set_item_count(self):
        """设置当前组内部项目的总数"""
        self.viewer.set_item_count(len(self.comic_info_list))

    def set_item_size(self):
        """设置当前组内部项目的文件大小统计"""
        size_bytes = 0
        for comic_info in self.comic_info_list:
            size_bytes += comic_info.filesize_bytes
        self.viewer.set_item_size(lzytools.file.format_bytes_size(size_bytes))

    def set_similarity(self):
        """设置当前组内部项目之间的相似度，取该项与其他各项相似度的最大值"""
        hash_groups = []
        for widget_presenter in self.comics_presenter:
            comic_info = widget_presenter.get_comic_info()
            hash_groups.append(comic_info.get_image_hashs())

        similarity_max_group = []
        for index, hash_group in enumerate(hash_groups):
            compare_hashs = self._get_compare_hashs(hash_groups, index)
            similarity = self._get_max_similarity(hash_group, compare_hashs)
            similarity_max_group.append(similarity)

        for index, widget_presenter in enumerate(self.comics_presenter):
            similarity = similarity_max_group[index]
            if similarity:
                widget_presenter.set_similarity(similarity)

    def set_group_sign(self, sign: TYPE_SIGN_STATUS):
        """设置当前组的标记"""
        self.viewer.set_group_sign(sign)

    def _update_group_sign(self):
        """更新当前组的标记"""
        if len(self.comic_info_list) <= 1:
            self.set_group_sign(SignStatus.Completed)
        else:
            self.set_group_sign(SignStatus.Partial)

    def _remove_comic_presenter(self, widget_presenter):
        """从数据和界面中移除一个漫画项"""
        comic_info = widget_presenter.get_comic_info()
        self.comic_info_list.remove(comic_info)
        self.viewer.remove_widget(widget_presenter.get_viewer())
        self.comics_presenter.remove(widget_presenter)
        widget_presenter.deleteLater()
        self._update_group_sign()

    def _get_max_attribute(self, attribute_name: str):
        """获取组内漫画某项属性的最大值"""
        max_value = 0
        for widget_presenter in self.comics_presenter:
            value = getattr(widget_presenter.get_comic_info(), attribute_name)
            if value > max_value:
                max_value = value
        return max_value

    def _get_tag_count(self, comic_info: ComicInfoBase):
        """统计漫画名中识别出的标签数量"""
        doujinshi_name = DoujinTools.DoujinshiName(comic_info.filetitle)
        tag_count = 0
        tag_count += len(doujinshi_name.convention_name.get_value())
        tag_count += len(doujinshi_name.circle_names.get_value())
        tag_count += len(doujinshi_name.artist_names.get_value())
        tag_count += len(doujinshi_name.parody_names.get_value())
        tag_count += len(doujinshi_name.language.get_value())
        tag_count += len(doujinshi_name.translators.get_value())
        tag_count += len(doujinshi_name.special_indicators.get_value())
        return tag_count

    def _get_compare_hashs(self, hash_groups, index):
        """收集除当前项之外其他所有项的图片 hash"""
        compare_hashs = []
        for other_index, other_group in enumerate(hash_groups):
            if other_index == index:
                continue
            for hash_value in other_group:
                compare_hashs.append(hash_value)
        return compare_hashs

    def _get_max_similarity(self, hash_group, compare_hashs):
        """计算最高相似度并返回百分比文本，无有效 hash 时返回 None"""
        similaritys = []
        for hash_value in hash_group:
            for compare_hash in compare_hashs:
                if hash_value and compare_hash:
                    similarity = lzytools_image.calc_hash_similar(hash_value, compare_hash)
                    if similarity:
                        similaritys.append(similarity)

        if not similaritys:
            return None
        return '{}%'.format(round(max(similaritys) * 100, 2))
