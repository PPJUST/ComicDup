# 图片相关方法
import io
import math

import lzytools_archive
import lzytools_image
from PIL import Image

from common.class_config import TYPES_HASH_ALGORITHM


def _get_hash_type_text(hash_type):
    """将算法类、算法实例或字符串统一转换为算法名称"""
    if isinstance(hash_type, str):
        return hash_type
    return hash_type.text


def _get_hash_size(hash_length):
    """根据 hash 长度计算图片缩放尺寸"""
    if hash_length <= 20:
        return hash_length
    return int(math.sqrt(hash_length))


def _calc_hash(image_pil, hash_type, hash_length):
    """从已打开的 PIL 图片中计算指定 hash"""
    hash_type_text = _get_hash_type_text(hash_type)
    hash_size = _get_hash_size(hash_length)
    hash_dict = lzytools_image.calc_hash(image_pil, hash_type_text, hash_size)
    return hash_dict[hash_type_text.lower()]


def calc_image_hash(image_path: str, hash_type: TYPES_HASH_ALGORITHM, hash_length: int):
    """计算本地图片的 hash 值"""
    with Image.open(image_path) as image_pil:
        return _calc_hash(image_pil, hash_type, hash_length)


def calc_archive_image_hash(archive_path: str, inside_image_path: str, hash_type: TYPES_HASH_ALGORITHM,
                            hash_length: int):
    """计算本地压缩文件内图片的 hash 值"""
    image_bytes = lzytools_archive.read_image(archive_path, inside_image_path)

    with io.BytesIO(image_bytes) as bytes_io:
        with Image.open(bytes_io) as image_pil:
            return _calc_hash(image_pil, hash_type, hash_length)
