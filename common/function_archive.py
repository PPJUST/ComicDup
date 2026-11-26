# 压缩文件相关的函数

import io
import os
from typing import List

import lzytools_archive
import natsort
from PIL import Image

from common import function_file

ARCHIVE_SUFFIXES = ('.zip', '.rar')


def is_archive_by_filename(filepath: str) -> bool:
    """通过文件名判断文件是否为压缩文件"""
    suffix = os.path.splitext(filepath)[1].lower()
    return suffix in ARCHIVE_SUFFIXES


def get_images_in_archive(archive: str) -> List[str]:
    """获取压缩包文件所有图片的路径列表（仅支持zip和rar）"""
    infolist = lzytools_archive.get_infolist(archive)

    images = []
    for info in infolist:
        filename = info.filename
        if function_file.is_image_by_filename(filename):
            images.append(filename)

    return natsort.os_sorted(images)


def get_archive_real_size(archive: str) -> int:
    """获取一个压缩文件的真实大小（解压后的）"""
    infolist = lzytools_archive.get_infolist(archive)

    total_size = 0
    for info in infolist:
        total_size += info.file_size

    return total_size


def save_preview_image(archive: str, image_path_inside: str, preview_image_path: str,
                       height_zoom_out: int = 128) -> str:
    """保存解压文件中指定图片的预览小图
    :param archive: 压缩文件路径
    :param image_path_inside: 需要保存的压缩包内图片的内部路径
    :param preview_image_path: 预览小图存放的路径
    :param height_zoom_out: 缩放的图片高度"""
    image_bytes = lzytools_archive.read_image(archive, image_path_inside)
    image = Image.open(io.BytesIO(image_bytes))
    image.info.clear()
    # 转换图像模式，防止报错OSError: cannot write mode P as JPEG
    image = image.convert('RGB')

    width, height = image.size
    resize_width = int(height_zoom_out * width / height)
    image = image.resize((resize_width, height_zoom_out), Image.LANCZOS)

    image.save(preview_image_path)
    image.close()

    return preview_image_path


def get_filesize_inside(archive_path: str, filepath_inside: str) -> int:
    """获取压缩文件中指定文件的大小（解压后的，字节bytes）"""
    infolist = lzytools_archive.get_infolist(archive_path)
    for info in infolist:
        if info.filename == filepath_inside:
            return info.file_size

    return 0  # 兜底
