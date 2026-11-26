# 文件相关的函数

import os

import natsort
from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # 解除 Pillow 库的图片最大尺寸限制

IMAGE_SUFFIXES = ('.jpg', '.jpeg', '.png', '.webp')


def is_image_by_filename(filepath: str) -> bool:
    """通过文件名判断文件是否为图片"""
    suffix = os.path.splitext(filepath)[1].lower()
    return suffix in IMAGE_SUFFIXES


def get_images_in_folder(dirpath: str) -> list:
    """获取文件夹内所有图片的路径列表（仅一级子文件）"""
    images = []
    for filename in os.listdir(dirpath):
        filepath = os.path.normpath(os.path.join(dirpath, filename))
        if is_image_by_filename(filepath):
            images.append(filepath)

    # 按自然顺序排序，保证页码顺序正确
    return natsort.os_sorted(images)


def save_preview_image(origin_image_path: str, preview_image_path: str,
                       height_zoom_out: int = 128) -> str:
    """保存指定图片的预览小图
    :param origin_image_path: 需要保存的图片路径
    :param preview_image_path: 预览小图存放的路径
    :param height_zoom_out: 缩放的图片高度
    :return: 预览小图存放的路径"""
    with Image.open(origin_image_path) as origin_image:
        # 清除元数据
        origin_image.info.clear()
        # 转换图像模式，防止报错 OSError: cannot write mode P as JPEG
        with origin_image.convert('RGB') as rgb_image:
            # 按指定高度等比缩小尺寸
            width, height = rgb_image.size
            resize_width = int(height_zoom_out * width / height)
            with rgb_image.resize((resize_width, height_zoom_out), Image.LANCZOS) as preview_image:
                # 保存到本地
                preview_image.save(preview_image_path)

    return preview_image_path
