# 配置项相关的自定义类

# 约定：
# 1. 每个配置项用一个类表示，text 是界面显示文本，value 是对应的数值（仅部分项需要）。
# 2. TYPES_* 元组存放类本身，用于类型注解和 isinstance 判断。
# 3. TEXT_* 元组存放显示文本，用于下拉框等界面组件；在模块加载时生成一次，可重复使用。


def _get_texts(items):
    """把一组配置项的显示文本收集为元组"""
    texts = []
    for item in items:
        texts.append(item.text)
    return tuple(texts)


class SimilarAlgorithm:
    """相似算法"""

    class aHash:
        """平均 Hash 算法"""
        text = 'aHash'

    class pHash:
        """感知 Hash 算法"""
        text = 'pHash'

    class dHash:
        """差异 Hash 算法"""
        text = 'dHash'

    class SSIM:
        """结构相似性算法"""
        text = 'SSIM'

    class ORB:
        """ORB 特征点算法"""
        text = 'ORB'


# 基础相似算法
TYPES_HASH_ALGORITHM = (SimilarAlgorithm.aHash, SimilarAlgorithm.pHash, SimilarAlgorithm.dHash)
TEXT_HASH_ALGORITHM = _get_texts(TYPES_HASH_ALGORITHM)

# 增强相似算法
TYPES_ENHANCE_ALGORITHM = (SimilarAlgorithm.SSIM, SimilarAlgorithm.ORB)
TEXT_ENHANCE_ALGORITHM = _get_texts(TYPES_ENHANCE_ALGORITHM)


class HashLength:
    """Hash 长度"""

    class _64:
        """64 位（8 * 8）"""
        text = '64'
        value = 64

    class _144:
        """144 位（12 * 12）"""
        text = '144'
        value = 144

    class _256:
        """256 位（16 * 16）"""
        text = '256'
        value = 256


# Hash 长度
TYPES_HASH_LENGTH = (HashLength._64, HashLength._144, HashLength._256)
TEXT_HASH_LENGTH = _get_texts(TYPES_HASH_LENGTH)


class FileType:
    """文件类型"""

    class File:
        """文件"""
        text = '文件'

    class Folder:
        """文件夹"""
        text = '文件夹'

    class Archive:
        """压缩文件"""
        text = '压缩文件'

    class Unknown:
        """未知类型"""
        text = '未知类型'

    class Error:
        """错误"""
        text = '错误'


# 漫画文件类型（Error 仅用于表示识别错误，不属于可枚举的文件类型）
FileTypes = (FileType.File, FileType.Folder, FileType.Archive, FileType.Unknown)
