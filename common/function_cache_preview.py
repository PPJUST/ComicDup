"""
预览图缓存存储方法：
存储在缓存文件夹下的preview文件夹中的子文件夹中，
每个子文件夹设置最多缓存图片数量，
超过上限后存储到下一个子文件夹中，以此类推
"""
import os

import lzytools

from common import function_file, function_archive

CACHE_PREVIEW_DIRPATH = 'cache/preview'
CACHE_PREVIEW_MAX_COUNT = 100  # 单个文件夹内最多缓存的预览图数量


def check_cache_exist(cache_dirpath: str = CACHE_PREVIEW_DIRPATH) -> None:
    """检查缓存文件夹是否存在，不存在则创建"""
    os.makedirs(cache_dirpath, exist_ok=True)


def clear_cache(cache_dirpath: str = CACHE_PREVIEW_DIRPATH) -> None:
    """清空缓存"""
    if os.path.exists(cache_dirpath):
        lzytools.file.delete(cache_dirpath, send_to_trash=True)  # note 调试阶段，仅删除到回收站而不是直接删除


def _get_cache_child_dirs(cache_dirpath: str) -> list:
    """获取缓存文件夹下的所有子文件夹路径"""
    child_dirs = []
    for filename in os.listdir(cache_dirpath):
        filepath = os.path.normpath(os.path.join(cache_dirpath, filename))
        if os.path.isdir(filepath):
            child_dirs.append(filepath)
    return child_dirs


def _get_available_cache_dir(cache_dirpath: str) -> str:
    """选择一个未达到数量上限的子文件夹；如果都满了则新建一个"""
    child_dirs = _get_cache_child_dirs(cache_dirpath)
    for child_dir in child_dirs:
        if len(os.listdir(child_dir)) < CACHE_PREVIEW_MAX_COUNT:
            return child_dir
    # 所有子文件夹都已满，新建一个
    random_name = lzytools.common.create_random_string(16, uppercase=False)
    new_dir = os.path.normpath(os.path.join(cache_dirpath, random_name))
    os.mkdir(new_dir)
    return new_dir


def _create_preview_filepath(cache_dirpath: str) -> str:
    """生成预览图的保存路径"""
    cache_dir = _get_available_cache_dir(cache_dirpath)
    random_name = lzytools.common.create_random_string(16, uppercase=False)
    filename = f'{random_name}.jpg'
    return os.path.normpath(os.path.join(cache_dir, filename))


def _get_all_preview_paths(cache_dirpath: str) -> list:
    """获取所有缓存预览图的路径"""
    paths = []
    if not os.path.exists(cache_dirpath):
        return paths
    for child_dir in _get_cache_child_dirs(cache_dirpath):
        for filename in os.listdir(child_dir):
            paths.append(os.path.normpath(os.path.join(child_dir, filename)))
    return paths


def save_preview_image_to_cache(origin_image_path: str, cache_dirpath: str = CACHE_PREVIEW_DIRPATH,
                                height_zoom_out: int = 128) -> str:
    """保存指定图片的预览小图
    :param origin_image_path: 原图
    :param cache_dirpath: 缓存文件夹路径
    :param height_zoom_out: 缩放的图片高度"""
    check_cache_exist(cache_dirpath)
    preview_image_path = _create_preview_filepath(cache_dirpath)
    save_path = function_file.save_preview_image(origin_image_path, preview_image_path, height_zoom_out)
    return save_path


def save_preview_image_in_archive_to_cache(archive: str, image_path_inside: str,
                                           cache_dirpath: str = CACHE_PREVIEW_DIRPATH,
                                           height_zoom_out: int = 128) -> str:
    """保存解压文件中指定图片的预览小图
    :param archive: 压缩文件路径
    :param image_path_inside: 需要保存的压缩包内图片的内部路径
    :param cache_dirpath: 缓存文件夹路径
    :param height_zoom_out: 缩放的图片高度"""
    check_cache_exist(cache_dirpath)
    preview_image_path = _create_preview_filepath(cache_dirpath)
    save_path = function_archive.save_preview_image(archive, image_path_inside, preview_image_path, height_zoom_out)
    return save_path


def get_preview_image_count(cache_dirpath: str = CACHE_PREVIEW_DIRPATH) -> int:
    """统计缓存的预览图数量"""
    return len(_get_all_preview_paths(cache_dirpath))


def get_preview_image_paths(cache_dirpath: str = CACHE_PREVIEW_DIRPATH) -> list:
    """获取缓存的预览图路径"""
    return _get_all_preview_paths(cache_dirpath)


def get_preview_size(cache_dirpath: str = CACHE_PREVIEW_DIRPATH) -> int:
    """统计缓存预览图文件夹的文件大小"""
    if not os.path.exists(cache_dirpath):
        return 0
    filesize = lzytools.file.get_size(cache_dirpath)
    return filesize
