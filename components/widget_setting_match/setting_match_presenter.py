from PySide6.QtCore import QObject

from components.widget_setting_match.setting_match_model import SettingMatchModel
from components.widget_setting_match.setting_match_viewer import SettingMatchViewer


class SettingMatchPresenter(QObject):
    """设置模块（匹配设置项）的桥梁组件"""

    def __init__(self, viewer: SettingMatchViewer, model: SettingMatchModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self._load_setting()
        self._bind_signal()

    def get_extract_pages(self) -> int:
        """获取每本漫画的提取页数"""
        return self.model.get_extract_pages()

    def get_is_match_cache(self) -> bool:
        """获取是否匹配缓存"""
        return self.model.get_is_match_cache()

    def get_is_match_near_page_count(self) -> bool:
        """获取是否仅匹配相近页数的漫画"""
        return self.model.get_is_match_near_page_count()

    def get_is_match_same_parent_folder(self) -> bool:
        """获取是否仅匹配相同父目录"""
        return self.model.get_is_match_same_parent_folder()

    def get_match_parent_folder_level(self) -> int:
        """获取匹配父目录的层级"""
        return self.model.get_match_parent_folder_level()

    def get_is_match_similar_filename(self) -> bool:
        """获取是否仅匹配相似文件名"""
        return self.model.get_is_match_similar_filename()

    def get_thread_count(self) -> int:
        """获取线程数"""
        return self.model.get_thread_count()

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        self.viewer.set_options_state(is_enable)

    def _load_setting(self):
        """加载初始设置"""
        setting_items = (
            (self.model.get_extract_pages, self.viewer.set_extract_pages),
            (self.model.get_is_match_cache, self.viewer.set_is_match_cache),
            (self.model.get_is_match_same_parent_folder, self.viewer.set_is_match_same_parent_folder),
            (self.model.get_is_match_near_page_count, self.viewer.set_is_match_near_page_count),
            (self.model.get_match_parent_folder_level, self.viewer.set_match_parent_folder_level),
            (self.model.get_is_match_similar_filename, self.viewer.set_is_match_similar_filename),
            (self.model.get_thread_count, self.viewer.set_thread_count),
        )
        for get_value, set_value in setting_items:
            set_value(get_value())

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.viewer.ChangeExtractPages, self.model.set_extract_pages),
            (self.viewer.ChangeIsMatchCache, self.model.set_is_match_cache),
            (self.viewer.ChangeIsMatchNearPageCount, self.model.set_is_match_near_page_count),
            (self.viewer.ChangeIsMatchSameParentFolder, self.model.set_is_match_same_parent_folder),
            (self.viewer.ChangeSameParentFolderLevel, self.model.set_match_parent_folder_level),
            (self.viewer.ChangeIsMatchSimilarFilename, self.model.set_is_match_similar_filename),
            (self.viewer.ChangeThreadCount, self.model.set_thread_count),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)
