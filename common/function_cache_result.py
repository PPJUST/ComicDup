"""匹配结果的缓存读写与 Excel 导出。"""
import os
import pickle
from copy import copy
from typing import List

import lzytools
from openpyxl import Workbook
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.worksheet import Worksheet

from common.class_comic import ComicInfoBase

CACHE_MATCH_RESULT_FOLDER = 'cache/'
CACHE_MATCH_RESULT_FILE_EXTENSION = '.pkl'
BYTES_PER_MB = 1024 * 1024
FILEPATH_COLUMN = 2
HYPERLINK_COLOR = '0000FF'


def check_cache_exist(cache_dirpath: str = CACHE_MATCH_RESULT_FOLDER) -> None:
    """检查缓存文件夹是否存在，不存在则创建"""
    os.makedirs(cache_dirpath, exist_ok=True)


def _get_cache_filepath(filename: str) -> str:
    """获取匹配结果缓存文件的完整路径"""
    return os.path.normpath(os.path.join(CACHE_MATCH_RESULT_FOLDER, filename))


def save_match_result(data: List[List[ComicInfoBase]]) -> None:
    """保存匹配结果"""
    check_cache_exist(CACHE_MATCH_RESULT_FOLDER)
    time_str = lzytools.time.get_current_time(_format='match result %Y%m%d %H_%M_%S')
    filename = f'{time_str}{CACHE_MATCH_RESULT_FILE_EXTENSION}'
    cache_filepath = _get_cache_filepath(filename)
    with open(cache_filepath, 'wb') as file:
        pickle.dump(data, file)


def read_match_result(filename: str) -> List[List[ComicInfoBase]]:
    """读取匹配结果"""
    cache_filepath = _get_cache_filepath(filename)
    with open(cache_filepath, 'rb') as file:
        data = pickle.load(file)
    return data


def _write_comic_row(worksheet: Worksheet, group_index: int, comic: ComicInfoBase) -> None:
    """将一条漫画记录写入工作表，并为文件路径单元格设置超链接"""
    group_label = f'第{group_index}组'
    filepath = comic.filepath
    filetype = comic.filetype.text
    filename = comic.filename
    filesize = f'{round(comic.filesize_bytes / BYTES_PER_MB, 2)}MB'

    worksheet.append([group_label, filepath, filetype, filename, filesize])

    filepath_cell = worksheet.cell(row=worksheet.max_row, column=FILEPATH_COLUMN)
    filepath_cell.hyperlink = Hyperlink(
        ref=filepath_cell.coordinate,
        target=filepath,
        location=None,
    )
    font = copy(filepath_cell.font)
    font.color = HYPERLINK_COLOR
    font.underline = 'single'
    filepath_cell.font = font


def output_match_result_to_excel(filename_cache: str) -> None:
    """导出匹配结果为excel"""
    data = read_match_result(filename_cache)

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = '相似组'
    worksheet.append(['组索引', '文件路径', '文件类型', '文件名', '文件大小(MB)'])

    for group_index, comic_group in enumerate(data, start=1):
        for comic in comic_group:
            _write_comic_row(worksheet, group_index, comic)

    output_path = f'{filename_cache}.xlsx'
    workbook.save(output_path)
    os.startfile(output_path)
