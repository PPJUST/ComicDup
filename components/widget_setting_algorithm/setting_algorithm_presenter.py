from PySide6.QtCore import QObject

from common.class_config import TYPES_HASH_ALGORITHM, TYPES_ENHANCE_ALGORITHM
from components.widget_setting_algorithm.setting_algorithm_model import SettingAlgorithmModel
from components.widget_setting_algorithm.setting_algorithm_viewer import SettingAlgorithmViewer


class SettingAlgorithmPresenter(QObject):
    """设置模块（相似算法设置项）的桥梁组件"""

    def __init__(self, viewer: SettingAlgorithmViewer, model: SettingAlgorithmModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        # 加载初始设置
        self._load_setting()

        # 绑定信号
        self._bind_signal()

    def get_base_algorithm(self) -> TYPES_HASH_ALGORITHM:
        """获取基础 Hash 算法"""
        return self.model.get_basic_algorithm()

    def get_is_enhance_algorithm(self) -> bool:
        """获取是否启用增强算法"""
        return self.model.get_is_enhance_algorithm()

    def get_enhance_algorithm(self) -> TYPES_ENHANCE_ALGORITHM:
        """获取增强算法"""
        return self.model.get_enhance_algorithm()

    def get_similar_threshold(self) -> int:
        """获取相似度阈值"""
        return self.model.get_similar_threshold()

    def get_hamming_distance(self) -> int:
        """获取汉明距离阈值"""
        return self.model.get_hamming_distance()

    def get_hash_length(self) -> int:
        """获取 Hash 长度"""
        return self.model.get_hash_length()

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        self.viewer.set_options_state(is_enable)

    def _load_setting(self):
        """加载初始设置"""
        setting_items = (
            (self.model.get_basic_algorithm_text, self.viewer.set_basic_algorithm),
            (self.model.get_is_enhance_algorithm, self.viewer.set_is_enhance_algorithm),
            (self.model.get_enhance_algorithm_text, self.viewer.set_enhance_algorithm),
            (self.model.get_similar_threshold, self.viewer.set_similar_threshold),
            (self.model.get_hash_length, self.viewer.set_hash_length),
        )
        for get_value, set_value in setting_items:
            set_value(get_value())

    def _bind_signal(self):
        """绑定信号"""
        signal_slots = (
            (self.viewer.ChangeBasicAlgorithm, self.model.set_basic_algorithm),
            (self.viewer.ChangeIsEnhanceAlgorithm, self.model.set_is_enhance_algorithm),
            (self.viewer.ChangeEnhanceAlgorithm, self.model.set_enhance_algorithm),
            (self.viewer.ChangeSimilarThreshold, self.model.set_similar_threshold),
            (self.viewer.ChangeHashLength, self.model.set_hash_length),
        )
        for signal, slot in signal_slots:
            signal.connect(slot)
