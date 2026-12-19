# 数据库方法
import os
import sqlite3
from typing import Union, List, Tuple

import lzytools

from common.class_comic import ComicInfoBase, FolderComicInfo, ArchiveComicInfo
from common.class_config import FileType

DB_FILEPATH = 'DBComicInfo.db3'
TABLE_NAME = 'ComicInfo'
KEY_FILEPATH = 'filepath'  # 文件路径（主键）
KEY_FILENAME = 'filename'  # 文件名（含扩展名）
KEY_FILETITLE = 'filetitle'  # 文件标题（不含扩展名）
KEY_PARENT_DIRPATH = 'parent_dirpath'  # 文件父级路径
KEY_FILESIZE_BYTES = 'filesize_bytes'  # 文件大小（字节）
KEY_EXTRACTED_FILESIZE_BYTES = 'extracted_filesize_bytes'  # 解压后的文件大小，压缩文件类漫画使用（字节）
KEY_FILETYPE = 'filetype'  # 文件类型
KEY_MODIFIED_TIME = 'modified_time'  # 文件修改时间（自纪元以来的秒数）
KEY_PAGE_PATHS = 'page_paths'  # 内部文件路径
KEY_PAGE_COUNT = 'page_count'  # 页数
KEY_PREVIEW_PATH = 'preview_path'  # 预览小图本地路径
KEY_FINGERPRINT = 'fingerprint'  # 文件指纹（格式为文件大小bytes+内部文件路径，以|间隔）

CONVERT_KEY = '|'  # 用于列表与字符串相互转换的分隔符

# 查询时固定列顺序，避免依赖数据库建表时的字段顺序
DB_COLUMNS = (
    KEY_FILEPATH,
    KEY_FILENAME,
    KEY_FILETITLE,
    KEY_PARENT_DIRPATH,
    KEY_FILESIZE_BYTES,
    KEY_EXTRACTED_FILESIZE_BYTES,
    KEY_FILETYPE,
    KEY_MODIFIED_TIME,
    KEY_PAGE_PATHS,
    KEY_PAGE_COUNT,
    KEY_PREVIEW_PATH,
    KEY_FINGERPRINT,
)
DB_COLUMNS_SQL = ', '.join(DB_COLUMNS)


def convert_list_to_str(lst: Union[list, tuple]) -> str:
    """将列表转换为字符串"""
    if not lst:
        return ''
    return CONVERT_KEY.join(lst)


def convert_str_to_list(str_: str) -> list:
    """将字符串还原为列表，空值或 NULL 返回空列表"""
    if not str_:
        return []
    return str_.split(CONVERT_KEY)


class DBComicInfo:
    """漫画信息数据库
    主键为漫画路径"""

    def __init__(self, db_file: str = DB_FILEPATH):
        self.db_filepath = db_file
        self.check_exist(db_file)
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self.cursor = self.conn.cursor()

    @staticmethod
    def check_exist(db_file: str = DB_FILEPATH):
        """检查初始数据库是否存在，不存在则建表"""
        if os.path.exists(db_file):
            return

        conn = sqlite3.connect(db_file)
        try:
            cursor = conn.cursor()
            sql = (
                f'CREATE TABLE IF NOT EXISTS {TABLE_NAME} ('
                f'{KEY_FILEPATH} TEXT PRIMARY KEY, '
                f'{KEY_FILENAME} TEXT, '
                f'{KEY_FILETITLE} TEXT, '
                f'{KEY_PARENT_DIRPATH} TEXT, '
                f'{KEY_FILESIZE_BYTES} INTEGER, '
                f'{KEY_EXTRACTED_FILESIZE_BYTES} INTEGER, '
                f'{KEY_FILETYPE} TEXT, '
                f'{KEY_MODIFIED_TIME} REAL, '
                f'{KEY_PAGE_PATHS} TEXT, '
                f'{KEY_PAGE_COUNT} INTEGER, '
                f'{KEY_PREVIEW_PATH} TEXT, '
                f'{KEY_FINGERPRINT} TEXT'
                ')'
            )
            cursor.execute(sql)
            conn.commit()
            cursor.close()
        finally:
            conn.close()

    # ---------- 私有辅助方法 ----------

    def _insert_comic_path(self, comic_path: str):
        """插入主键记录，已存在时忽略"""
        sql = f'INSERT OR IGNORE INTO {TABLE_NAME} ({KEY_FILEPATH}) VALUES (?)'
        self.cursor.execute(sql, (comic_path,))

    @staticmethod
    def _get_comic_values(comic_info: ComicInfoBase, include_preview_path: bool) -> dict:
        """把漫画信息对象转换为数据库字段字典"""
        values = {
            KEY_FILENAME: comic_info.filename,
            KEY_FILETITLE: comic_info.filetitle,
            KEY_PARENT_DIRPATH: comic_info.parent_dirpath,
            KEY_FILESIZE_BYTES: comic_info.filesize_bytes,
            KEY_EXTRACTED_FILESIZE_BYTES: comic_info.get_extracted_filesize_bytes(),
            KEY_FILETYPE: comic_info.filetype.text,
            KEY_MODIFIED_TIME: comic_info.modified_time,
            KEY_PAGE_PATHS: convert_list_to_str(comic_info.page_paths),
            KEY_PAGE_COUNT: comic_info.page_count,
            KEY_FINGERPRINT: comic_info.fingerprint,
        }
        # 新增时不写入预览图路径，预览图在找到相似组时再生成
        if include_preview_path:
            values[KEY_PREVIEW_PATH] = comic_info.preview_path
        return values

    @staticmethod
    def _row_to_dict(row) -> dict:
        """把查询结果行转换为字段名-字段值的字典"""
        result = {}
        for index, column in enumerate(DB_COLUMNS):
            result[column] = row[index]
        return result

    @staticmethod
    def _build_comic_info(row_dict: dict, comic_path: str) -> ComicInfoBase:
        """根据数据库记录还原漫画信息类"""
        filetype_str = row_dict[KEY_FILETYPE]
        if filetype_str == FileType.Folder.text:
            comic_info = FolderComicInfo(comic_path, db_model=True)
            is_archive = False
        elif filetype_str == FileType.Archive.text:
            comic_info = ArchiveComicInfo(comic_path, db_model=True)
            is_archive = True
        else:
            raise Exception('漫画文件类型错误')

        comic_info.update_filesize(row_dict[KEY_FILESIZE_BYTES] or 0)
        if is_archive:
            comic_info.update_extracted_filesize_bytes(row_dict[KEY_EXTRACTED_FILESIZE_BYTES] or 0)
        comic_info.update_modified_time(row_dict[KEY_MODIFIED_TIME])
        comic_info.update_page_paths(convert_str_to_list(row_dict[KEY_PAGE_PATHS]))
        comic_info.update_preview_path(row_dict[KEY_PREVIEW_PATH])
        comic_info.update_fingerprint(row_dict[KEY_FINGERPRINT])
        comic_info.update_filetitle(row_dict[KEY_FILETITLE])
        return comic_info

    # ---------- 写入与更新 ----------

    def add(self, comic_info: ComicInfoBase):
        """添加/更新记录"""
        comic_path = os.path.normpath(comic_info.filepath)
        print('新增漫画信息记录到数据库', comic_info, comic_path)

        self._insert_comic_path(comic_path)
        values = self._get_comic_values(comic_info, include_preview_path=False)
        self._update_comic_values(comic_path, values)

    def refresh(self, comic_info: ComicInfoBase):
        """刷新数据库项目"""
        # 该方法在刷新数据库时使用，通过文件指纹判断漫画是否有变动
        comic_path = os.path.normpath(comic_info.filepath)
        old_fingerprint = self._get_fingerprint(comic_path)
        if old_fingerprint == comic_info.fingerprint:
            return

        # 刷新方法中不会生成新的预览图，需要由调用方手动准备预览图路径
        values = self._get_comic_values(comic_info, include_preview_path=True)
        self._update_comic_values(comic_path, values)

    def update_comic_moved(self, comic_info: ComicInfoBase):
        """更新数据库中已移动路径的漫画，更新其最新路径（仅更新数据库中的第一个匹配项）
        :return: 返回在数据库中被删除的路径"""
        print('更新已移动的漫画信息记录到数据库', comic_info, comic_info.filepath)
        comic_paths_db = self.get_comic_paths_by_fingerprint(comic_info.fingerprint)

        comic_path_deleted = ''
        for path in comic_paths_db:
            if not os.path.exists(path):
                comic_path_deleted = path
                self.delete(path)
                self.add(comic_info)
                break
        return comic_path_deleted

    def update_preview_path(self, comic_path: str, preview_path: str):
        """设置漫画的预览图路径"""
        comic_path = os.path.normpath(comic_path)
        sql = f'UPDATE {TABLE_NAME} SET {KEY_PREVIEW_PATH} = ? WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (preview_path, comic_path))
        self.conn.commit()

    def delete(self, comic_path: str):
        """删除记录"""
        comic_path = os.path.normpath(comic_path)
        sql = f'DELETE FROM {TABLE_NAME} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        self.conn.commit()

    def delete_useless_items(self):
        """删除无效的项目"""
        for path in self.get_comic_paths():
            if not os.path.exists(path):
                self.delete(path)

    def clear(self):
        """清空数据库"""
        self.cursor.execute(f'DELETE FROM {TABLE_NAME}')
        self.conn.commit()
        self._vacuum()

    # ---------- 查询 ----------

    def get_comic_paths(self) -> list:
        """获取存储的所有漫画路径"""
        sql = f'SELECT {KEY_FILEPATH} FROM {TABLE_NAME}'
        self.cursor.execute(sql)
        rows = self.cursor.fetchall()
        paths = []
        for row in rows:
            paths.append(row[0])
        return paths

    def get_comic_info_by_comic_path(self, comic_path: str):
        """根据漫画文件路径获取漫画信息类"""
        comic_path = os.path.normpath(comic_path)
        sql = f'SELECT {DB_COLUMNS_SQL} FROM {TABLE_NAME} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        row = self.cursor.fetchone()
        if not row:
            print('漫画信息数据库匹配失败', comic_path)
            return None

        return self._build_comic_info(self._row_to_dict(row), comic_path)

    def get_comic_infos(self) -> list:
        """获取所有漫画信息类"""
        sql = f'SELECT {DB_COLUMNS_SQL} FROM {TABLE_NAME}'
        self.cursor.execute(sql)

        comic_infos = []
        for row in self.cursor.fetchall():
            row_dict = self._row_to_dict(row)
            comic_info = self._build_comic_info(row_dict, row_dict[KEY_FILEPATH])
            comic_infos.append(comic_info)
        return comic_infos

    def get_comic_paths_by_fingerprint(self, fingerprint: str) -> list:
        """根据文件指纹获取所有漫画路径"""
        sql = f'SELECT {KEY_FILEPATH} FROM {TABLE_NAME} WHERE {KEY_FINGERPRINT} = ?'
        self.cursor.execute(sql, (fingerprint,))

        paths = []
        for row in self.cursor.fetchall():
            path = row[0]
            if path not in paths:
                paths.append(path)
        return paths

    def get_fingerprint_list(self) -> List[str]:
        """获取所有项目的指纹"""
        sql = f'SELECT {KEY_FINGERPRINT} FROM {TABLE_NAME}'
        self.cursor.execute(sql)
        fingerprints = []
        for row in self.cursor.fetchall():
            fingerprints.append(row[0])
        return fingerprints

    def get_path_fingerprint_list(self) -> List[Tuple[str, str]]:
        """获取所有项目的(路径, 指纹)，用于判断是否已经存在"""
        sql = f'SELECT {KEY_FILEPATH}, {KEY_FINGERPRINT} FROM {TABLE_NAME}'
        self.cursor.execute(sql)
        return list(self.cursor.fetchall())

    def get_preview_paths(self) -> list:
        """获取所有预览图路径"""
        sql = f'SELECT {KEY_PREVIEW_PATH} FROM {TABLE_NAME}'
        self.cursor.execute(sql)

        paths = []
        for row in self.cursor.fetchall():
            path = row[0]
            if path not in paths:
                paths.append(path)
        return paths

    def get_preview_path(self, comic_path: str):
        """获取漫画的预览图路径"""
        comic_path = os.path.normpath(comic_path)
        sql = f'SELECT {KEY_PREVIEW_PATH} FROM {TABLE_NAME} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        row = self.cursor.fetchone()
        if not row:
            return None
        return row[0]

    def is_comic_exist(self, comic_path: str, comic_fingerprint: str) -> bool:
        """检查漫画在数据库中是否已存在，同时使用路径和文件指纹判断"""
        # 2025.10.19：不再使用该方法判断，单个查询过慢
        comic_path = os.path.normpath(comic_path)
        sql = (f'SELECT 1 FROM {TABLE_NAME} '
               f'WHERE {KEY_FILEPATH} = ? AND {KEY_FINGERPRINT} = ?')
        self.cursor.execute(sql, (comic_path, comic_fingerprint))
        return self.cursor.fetchone() is not None

    def is_comic_moved(self, comic_fingerprint: str, comic_path: str) -> bool:
        """检查已存在的漫画指纹，其对应的漫画路径是否已移动"""
        comic_path = os.path.normpath(comic_path)
        comic_paths_in_db = self.get_comic_paths_by_fingerprint(comic_fingerprint)
        return comic_path not in comic_paths_in_db

    def is_comic_path_exist(self, comic_path: str) -> bool:
        """检查漫画路径在数据库中是否已存在"""
        comic_path = os.path.normpath(comic_path)
        sql = f'SELECT 1 FROM {TABLE_NAME} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        return self.cursor.fetchone() is not None

    def is_comic_exist_by_fingerprint(self, comic_fingerprint: str) -> bool:
        """检查漫画指纹在数据库中是否已存在"""
        sql = f'SELECT 1 FROM {TABLE_NAME} WHERE {KEY_FINGERPRINT} = ?'
        self.cursor.execute(sql, (comic_fingerprint,))
        return self.cursor.fetchone() is not None

    def get_info_item_count(self) -> int:
        """统计数据库中记录的漫画数量"""
        self.cursor.execute(f'SELECT COUNT(*) FROM {TABLE_NAME}')
        result = self.cursor.fetchone()
        return result[0]

    def get_info_db_size(self) -> str:
        """获取数据库文件大小"""
        size_bytes = os.path.getsize(self.db_filepath)
        return lzytools.file.format_bytes_size(size_bytes)

    def get_info_update_time(self) -> str:
        """获取数据库文件最后修改时间"""
        modified_time = os.path.getmtime(self.db_filepath)
        return lzytools.time.convert_duration_to_date(modified_time)

    def _update_comic_values(self, comic_path: str, values: dict):
        """按主键更新漫画字段"""
        set_items = []
        params = []
        for key in values:
            set_items.append(f'{key} = ?')
            params.append(values[key])
        params.append(comic_path)

        set_sql = ', '.join(set_items)
        sql = f'UPDATE {TABLE_NAME} SET {set_sql} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, params)
        self.conn.commit()

    def _get_fingerprint(self, comic_path: str):
        """获取指定路径的文件指纹"""
        sql = f'SELECT {KEY_FINGERPRINT} FROM {TABLE_NAME} WHERE {KEY_FILEPATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        row = self.cursor.fetchone()
        if not row:
            return None
        return row[0]

    def _vacuum(self):
        """手动清除空闲列表数据"""
        self.cursor.execute('VACUUM')
