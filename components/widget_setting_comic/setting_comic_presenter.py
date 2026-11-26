from PySide6.QtCore import QObject

from components.widget_setting_comic.setting_comic_model import SettingComicModel
from components.widget_setting_comic.setting_comic_viewer import SettingComicViewer


class SettingComicPresenter(QObject):
    """设置模块（漫画设置项）的桥梁组件"""

    def __init__(self, viewer: SettingComicViewer, model: SettingComicModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self._load_setting()
        self._bind_signal()

    def get_pages_lower_limit(self) -> int:
        """获取识别为漫画的页数下限"""
        return self.model.get_pages_lower_limit()

    def get_is_analyze_archive(self) -> bool:
        """获取是否识别压缩文件"""
        return self.model.get_is_analyze_archive()

    def get_is_allow_other_filetypes(self) -> bool:
        """获取是否允许漫画包含其他类型文件"""
        return self.model.get_is_allow_other_filetypes()

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        self.viewer.set_options_state(is_enable)

    def _load_setting(self):
        """加载初始设置"""
        setting_items = (
            (self.model.get_pages_lower_limit, self.viewer.set_pages_lower_limit),
            (self.model.get_is_analyze_archive, self.viewer.set_is_analyze_archive),
            (self.model.get_is_allow_other_filetypes, self.viewer.set_is_allow_other_filetypes),
        )
        for get_value, set_value in setting_items:
            set_value(get_value())

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.viewer.ChangePagesLowerLimit, self.model.set_pages_lower_limit),
            (self.viewer.ChangeIsAnalyzeArchive, self.model.set_is_analyze_archive),
            (self.viewer.ChangeIsAllowOtherFiletypes, self.model.set_is_allow_other_filetypes),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)
