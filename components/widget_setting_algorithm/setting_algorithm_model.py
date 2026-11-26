from common.class_config import TYPES_HASH_ALGORITHM, TYPES_ENHANCE_ALGORITHM
from common.function_config import (
    CONFIG_FILE,
    SettingBasicAlgorithm,
    SettingEnhanceAlgorithm,
    SettingHashLength,
    SettingIsEnhanceAlgorithm,
    SettingSimilarThreshold,
    check_config_exists,
)


class SettingAlgorithmModel:
    """设置模块（相似算法设置项）的模型组件"""

    def __init__(self):
        check_config_exists()

        self.setting_basic_algorithm = SettingBasicAlgorithm(CONFIG_FILE)
        self.setting_is_enhance_algorithm = SettingIsEnhanceAlgorithm(CONFIG_FILE)
        self.setting_enhance_algorithm = SettingEnhanceAlgorithm(CONFIG_FILE)
        self.setting_similar_threshold = SettingSimilarThreshold(CONFIG_FILE)
        self.setting_hash_length = SettingHashLength(CONFIG_FILE)

    def convert_percentage_to_distance(self, percentage: int, hash_length: int) -> int:
        """把相似度百分比转换为汉明距离"""
        similarity = percentage / 100.0
        max_distance = hash_length // 2

        # 相似度越高，距离越小；接近 100% 时距离下降更快。
        distance = max_distance * (1 - similarity ** 3)
        distance = int(round(distance))

        if distance < 0:
            return 0
        if distance > max_distance:
            return max_distance
        return distance

    def get_basic_algorithm(self) -> TYPES_HASH_ALGORITHM:
        return self.setting_basic_algorithm.read()

    def get_basic_algorithm_text(self) -> str:
        algorithm = self.get_basic_algorithm()
        return algorithm.text

    def set_basic_algorithm(self, algorithm: TYPES_HASH_ALGORITHM):
        self.setting_basic_algorithm.set(algorithm)

    def get_is_enhance_algorithm(self) -> bool:
        return self.setting_is_enhance_algorithm.read()

    def set_is_enhance_algorithm(self, is_enable: bool):
        self.setting_is_enhance_algorithm.set(is_enable)

    def get_enhance_algorithm(self) -> TYPES_ENHANCE_ALGORITHM:
        return self.setting_enhance_algorithm.read()

    def get_enhance_algorithm_text(self) -> str:
        algorithm = self.get_enhance_algorithm()
        return algorithm.text

    def set_enhance_algorithm(self, algorithm: TYPES_ENHANCE_ALGORITHM):
        self.setting_enhance_algorithm.set(algorithm)

    def get_similar_threshold(self) -> int:
        return self.setting_similar_threshold.read()

    def get_hamming_distance(self) -> int:
        """获取汉明距离（由相似度百分比换算）"""
        similar_percentage = self.get_similar_threshold()
        hash_length = self.get_hash_length()
        return self.convert_percentage_to_distance(similar_percentage, hash_length)

    def set_similar_threshold(self, threshold: int):
        self.setting_similar_threshold.set(threshold)

    def get_hash_length(self) -> int:
        return self.setting_hash_length.read()

    def set_hash_length(self, length: int):
        self.setting_hash_length.set(length)
