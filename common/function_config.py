"""配置文件的读写方法。"""
import configparser
import os
from typing import List, Tuple

from common.class_config import TYPES_HASH_ALGORITHM, SimilarAlgorithm, TYPES_ENHANCE_ALGORITHM

CONFIG_FILE = 'setting.ini'

PATH_SEPARATOR = '|'  # 路径之间、以及宽高数值之间的分隔符
GROUP_SEPARATOR = '||'  # 相似结果中组与组之间的分隔符


def check_config_exists() -> None:
    """检查配置文件是否存在，不存在则创建空文件"""
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w', encoding='utf-8'):
            pass


class _ModuleChildSetting:
    """抽象类：设置项"""

    def __init__(self, config_file: str):
        """:param config_file: 配置文件路径"""
        self.config_file = config_file
        self.config = configparser.ConfigParser()
        self.config.read(config_file, encoding='utf-8')

    def _read_key(self, section: str, key: str, default_value) -> object:
        """读取对应设置项的值，如果失败则返回默认值"""
        return self.config.get(section, key, fallback=default_value)

    def _set_value(self, section: str, key: str, value: str) -> None:
        """设置设置项"""
        # 由于设置模块分为了3个子模块，更新配置文件时需要重新读取最新的配置文件
        self._reload()
        if section not in self.config:
            self.config.add_section(section)
        self.config.set(section, key, str(value))
        with open(self.config_file, 'w', encoding='utf-8') as file:
            self.config.write(file)

    def _reload(self) -> None:
        """重新读取配置文件"""
        self.config = configparser.ConfigParser()
        self.config.read(self.config_file, encoding='utf-8')


class _ModuleChildSettingSingleEnable(_ModuleChildSetting):
    """抽象类：设置项，仅是否启用的选项模版"""

    def __init__(self, config_file: str, section: str, key: str, default_value: bool):
        super().__init__(config_file)
        self.section = section
        self.key = key
        self._default_value = default_value

    def read(self) -> bool:
        """读取设置项"""
        value = self._read_key(self.section, self.key, self._default_value)
        if isinstance(value, bool):
            return value
        if value == 'True':
            return True
        if value == 'False':
            return False
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value: bool) -> None:
        """设置设置项"""
        self._set_value(self.section, self.key, str(value))


class _ModuleChildSettingSingleInt(_ModuleChildSetting):
    """抽象类：设置项，整数值的选项模版"""

    def __init__(self, config_file: str, section: str, key: str, default_value: int):
        super().__init__(config_file)
        self.section = section
        self.key = key
        self._default_value = default_value

    def read(self) -> int:
        """读取设置项"""
        value = self._read_key(self.section, self.key, self._default_value)
        if isinstance(value, str):
            return int(value)
        if isinstance(value, int):
            return value
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value: int) -> None:
        """设置设置项"""
        self._set_value(self.section, self.key, str(value))


class _ModuleChildSettingAlgorithm(_ModuleChildSetting):
    """抽象类：设置项，算法类的选项模版"""

    def __init__(self, config_file: str, section: str, key: str, default_value, types: tuple):
        super().__init__(config_file)
        self.section = section
        self.key = key
        self._default_value = default_value
        self._types = types

    def read(self):
        """读取设置项，将文本值转换为对应的算法类"""
        value = self._read_key(self.section, self.key, self._default_value)
        if isinstance(value, self._types):
            return value
        for algorithm in self._types:
            if value == algorithm.text:
                return algorithm()
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value) -> None:
        """设置设置项"""
        if isinstance(value, str):
            value_str = value
        elif isinstance(value, self._types):
            value_str = value.text
        else:
            raise ValueError(value, '传参错误')
        self._set_value(self.section, self.key, value_str)


class _ModuleChildSettingSize(_ModuleChildSetting):
    """抽象类：设置项，宽高尺寸的选项模版"""

    def __init__(self, config_file: str, section: str):
        super().__init__(config_file)
        self.section = section
        self.key = 'width_height'
        self._default_value = (800, 600)

    def read(self) -> tuple:
        """读取设置项"""
        value = self._read_key(self.section, self.key, self._default_value)
        if not value:
            return self._default_value
        if isinstance(value, str):
            width_height = [int(i) for i in value.split(PATH_SEPARATOR)]
            return tuple(width_height)
        if isinstance(value, tuple):
            return value
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value: tuple) -> None:
        """设置设置项"""
        value_str = f'{value[0]}{PATH_SEPARATOR}{value[1]}'
        self._set_value(self.section, self.key, value_str)


class SettingBasicAlgorithm(_ModuleChildSettingAlgorithm):
    """相似算法：相似度基础算法"""

    def __init__(self, config_file: str):
        super().__init__(
            config_file,
            section='BasicAlgorithm',
            key='algorithm',
            default_value=SimilarAlgorithm.dHash(),
            types=TYPES_HASH_ALGORITHM,
        )

    def read(self) -> TYPES_HASH_ALGORITHM:
        """读取设置项"""
        return super().read()


class SettingIsEnhanceAlgorithm(_ModuleChildSettingSingleEnable):
    """相似算法：是否启用相似度增强算法"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsEnhanceAlgorithm', key='is_enable', default_value=False)


class SettingEnhanceAlgorithm(_ModuleChildSettingAlgorithm):
    """相似算法：相似度增强算法"""

    def __init__(self, config_file: str):
        super().__init__(
            config_file,
            section='EnhanceAlgorithm',
            key='algorithm',
            default_value=SimilarAlgorithm.SSIM(),
            types=TYPES_ENHANCE_ALGORITHM,
        )

    def read(self) -> TYPES_ENHANCE_ALGORITHM:
        """读取设置项"""
        return super().read()


class SettingSimilarThreshold(_ModuleChildSettingSingleInt):
    """相似算法：相似度阈值"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='SimilarThreshold', key='threshold', default_value=90)


class SettingHashLength(_ModuleChildSettingSingleInt):
    """相似算法：Hash值长度"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='HashLength', key='length', default_value=144)


class SettingExtractPages(_ModuleChildSettingSingleInt):
    """匹配选项：提取漫画页数"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='ExtractPages', key='count', default_value=2)


class SettingIsMatchCache(_ModuleChildSettingSingleEnable):
    """匹配选项：是否匹配缓存"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsMatchCache', key='is_enable', default_value=False)


class SettingIsMatchSameParentFolder(_ModuleChildSettingSingleEnable):
    """匹配选项：是否仅匹配相同父目录"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsMatchSameParentFolder', key='is_enable', default_value=False)


class SettingIsMatchNearPageCount(_ModuleChildSettingSingleEnable):
    """匹配选项：是否仅匹配相近页数的漫画"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsMatchNearPageCount', key='is_enable', default_value=False)


class SettingMatchParentFolderLevel(_ModuleChildSettingSingleInt):
    """匹配选项：匹配父目录的层级"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='MatchParentFolderLevel', key='level', default_value=1)


class SettingIsMatchSimilarFilename(_ModuleChildSettingSingleEnable):
    """匹配选项：是否仅匹配相似文件名"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsMatchSimilarFilename', key='is_enable', default_value=False)


class SettingThreadCount(_ModuleChildSettingSingleInt):
    """匹配选项：线程数"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='ThreadCount', key='count', default_value=2)


class SettingComicPagesLowerLimit(_ModuleChildSettingSingleInt):
    """漫画选项：识别为漫画的页数下限"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='ComicPagesLowerLimit', key='limit', default_value=4)


class SettingIsAnalyzeArchive(_ModuleChildSettingSingleEnable):
    """漫画选项：是否识别压缩文件"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsAnalyzeArchive', key='is_enable', default_value=True)


class SettingIsAllowOtherFiletypesInComic(_ModuleChildSettingSingleEnable):
    """漫画选项：是否允许漫画包含其他类型文件"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='IsAllowOtherFiletypesInComic', key='is_enable', default_value=False)


class SettingSimilarResult(_ModuleChildSetting):
    """相似项匹配结果"""

    def __init__(self, config_file: str):
        super().__init__(config_file)
        # 结果形式：[(c1,c2),(c3,c4,...)...]
        # 存储形式：元素之间用||间隔，元素内部用|间隔
        self.section = 'SimilarResult'
        self.key = 'paths'
        self._default_value: list = []

    def read(self) -> List[Tuple[str]]:
        """读取设置项"""
        value = self._read_key(self.section, self.key, self._default_value)
        if isinstance(value, str):
            result = []
            for group in value.split(GROUP_SEPARATOR):
                result.append(group.split(PATH_SEPARATOR))
            return result
        if isinstance(value, list):
            return value
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value: List[Tuple[str]]) -> None:
        """设置设置项"""
        groups = []
        for group in value:
            groups.append(PATH_SEPARATOR.join(group))
        value_str = GROUP_SEPARATOR.join(groups)
        self._set_value(self.section, self.key, value_str)


class SettingSearchList(_ModuleChildSetting):
    """检索路径列表"""

    def __init__(self, config_file: str):
        super().__init__(config_file)
        self.section = 'SearchList'
        self.key = 'paths'
        self._default_value: list = []

    def read(self) -> List[str]:
        """读取设置项"""
        value = self._read_key(self.section, self.key, self._default_value)
        if not value:
            return []
        if isinstance(value, str):
            return value.split(PATH_SEPARATOR)
        if isinstance(value, list):
            return value
        raise ValueError(self.section, self.key, '无效的设置项值')

    def set(self, value: List[str]) -> None:
        """设置设置项"""
        value_str = PATH_SEPARATOR.join(value)
        self._set_value(self.section, self.key, value_str)


class SettingWindowSize(_ModuleChildSettingSize):
    """窗口大小"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='WindowSize')


class SettingPreviewDialogSize(_ModuleChildSettingSize):
    """漫画预览窗口大小"""

    def __init__(self, config_file: str):
        super().__init__(config_file, section='PreviewDialogSize')
