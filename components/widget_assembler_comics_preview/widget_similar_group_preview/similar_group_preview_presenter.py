from PySide6.QtCore import QObject, Signal

from common.class_comic import ComicInfoBase
from components import dialog_full_match_comics
from components.widget_assembler_comics_preview import widget_comic_preview
from components.widget_assembler_comics_preview.widget_comic_preview import ComicPreviewPresenter
from components.widget_assembler_comics_preview.widget_similar_group_preview.similar_group_preview_model import (
    SimilarGroupPreviewModel,
)
from components.widget_assembler_comics_preview.widget_similar_group_preview.similar_group_preview_viewer import (
    SimilarGroupPreviewViewer,
)


class SimilarGroupPreviewPresenter(QObject):
    """相似组预览框架模块的桥梁组件"""

    Quit = Signal(name='退出')
    ComicDeleted = Signal(object, name='删除漫画对应的漫画信息类')

    def __init__(self, viewer: SimilarGroupPreviewViewer, model: SimilarGroupPreviewModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.comic_presenters = []
        self.is_reconfirm_before_delete = True
        self.is_show_similar = False
        self.base_hash = ''

        self.dialog_full_match = dialog_full_match_comics.get_presenter()

        self._bind_signal()

    def add_comic(self, comic_info: ComicInfoBase):
        """添加一本漫画到相似组预览"""
        comic_presenter = widget_comic_preview.get_presenter()
        comic_presenter.set_comic(comic_info)
        comic_presenter.set_is_reconfirm_before_delete(self.is_reconfirm_before_delete)
        comic_presenter.ComicDeleted.connect(self.comic_deleted)
        comic_presenter.TurnPaged.connect(self._child_comic_turned_page)

        self.comic_presenters.append(comic_presenter)
        self.viewer.add_widget(comic_presenter.get_viewer())

        if self.is_show_similar:
            self.show_current_page_similar()

    def set_is_show_similar(self, is_enable: bool):
        """设置是否显示相似度"""
        self.is_show_similar = is_enable
        if is_enable:
            self.show_current_page_similar()
        else:
            self.clear_similar()

    def turn_to_previous_page(self, page_count: int = 1):
        """全局向前翻页"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.turn_to_previous_page(page_count)

        self._update_similar_after_global_turn()

    def turn_to_next_page(self, page_count: int = 1):
        """全局向后翻页"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.turn_to_next_page(page_count)

        self._update_similar_after_global_turn()

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.is_reconfirm_before_delete = is_reconfirm
        for comic_presenter in self.comic_presenters:
            comic_presenter.set_is_reconfirm_before_delete(is_reconfirm)

    def reset_page_number(self):
        """重置所有漫画的页码"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.reset_page()

        self._update_similar_after_global_turn()

    def resize_image_size(self, parent_width: int, parent_height: int):
        """设置图片尺寸"""
        self.viewer.resize_image_size(parent_width, parent_height)

    def comic_deleted(self, comic_presenter: ComicPreviewPresenter):
        """处理子漫画被删除后的清理和通知"""
        deleted_comic_info = comic_presenter.comic_info
        self._remove_comic_presenter(comic_presenter)
        self.ComicDeleted.emit(deleted_comic_info)

        if self.is_show_similar:
            self.show_current_page_similar()

    def show_current_page_similar(self):
        """以第一本漫画当前页为基准，显示所有漫画的相似度"""
        if not self.comic_presenters:
            self.base_hash = ''
            return

        try:
            self.base_hash = self.comic_presenters[0].calc_current_image_hash()
        except Exception:
            self.base_hash = ''
            self.show_similar_info('计算失败')
            return

        for comic_presenter in self.comic_presenters:
            comic_presenter.compare_current_image_hash(self.base_hash)

    def show_similar_info(self, info: str):
        """显示相似度说明"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.show_similar_info(info)

    def clear_similar(self):
        """清除相似度信息"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.clear_similar_info()

    def quit(self):
        """退出预览"""
        self.clear()
        self.Quit.emit()

    def clear(self):
        """清空所有漫画"""
        for comic_presenter in self.comic_presenters:
            comic_presenter.deleteLater()

        self.comic_presenters.clear()
        self.viewer.clear()
        self.base_hash = ''

    def get_viewer(self):
        """获取 viewer"""
        return self.viewer

    def _bind_signal(self):
        """绑定界面信号"""
        self.viewer.PreviousPage.connect(self.turn_to_previous_page)
        self.viewer.PreviousPage2.connect(self.turn_to_previous_page)
        self.viewer.NextPage.connect(self.turn_to_next_page)
        self.viewer.NextPage2.connect(self.turn_to_next_page)
        self.viewer.Reset.connect(self.reset_page_number)
        self.viewer.Quit.connect(self.quit)
        self.viewer.IsShowSimilar.connect(self.set_is_show_similar)
        self.viewer.FullMatchComics.connect(self._full_match_comics)

    def _full_match_comics(self):
        """打开全量查重窗口"""
        comic_infos = []
        for comic_presenter in self.comic_presenters:
            comic_infos.append(comic_presenter.comic_info)

        self.dialog_full_match.set_comic_info_group(comic_infos)
        self.dialog_full_match.exec()

    def _child_comic_turned_page(self, comic_presenter: ComicPreviewPresenter):
        """单本漫画翻页后更新相似度"""
        if not self.is_show_similar:
            return

        if self.comic_presenters and comic_presenter is self.comic_presenters[0]:
            self.show_current_page_similar()
        else:
            comic_presenter.compare_current_image_hash(self.base_hash)

    def _update_similar_after_global_turn(self):
        """全局翻页后刷新相似度"""
        if self.is_show_similar:
            self.show_current_page_similar()

    def _remove_comic_presenter(self, comic_presenter: ComicPreviewPresenter):
        """移除单本漫画的界面和数据"""
        if comic_presenter in self.comic_presenters:
            self.comic_presenters.remove(comic_presenter)

        self.viewer.remove_widget(comic_presenter.get_viewer())
        comic_presenter.deleteLater()
