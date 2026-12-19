# 数据库方法
import os
import sqlite3
from typing import List, Tuple, Dict

import lzytools

from common.class_config import SimilarAlgorithm, TYPES_HASH_ALGORITHM, FileType
from common.class_image import ImageInfoBase, ImageInfoFolder, ImageInfoArchive

DB_FILEPATH = 'DBImageInfo.db3'
TABLE_NAME = 'ImageInfo'
KEY_FILEPATH = 'filepath'  # 图片路径
KEY_FAKE_PATH = 'fake_path'  # 虚拟路径，组合漫画路径与图片路径，用于处理压缩文件类漫画（主键）
KEY_FILESIZE_BYTES = 'filesize_bytes'  # 文件大小（字节）
KEY_AHASH_64 = 'aHash_64'  # 均值哈希（64位）
KEY_AHASH_144 = 'aHash_144'  # 均值哈希（144位）
KEY_AHASH_256 = 'aHash_256'  # 均值哈希（256位）
KEY_PHASH_64 = 'pHash_64'  # 感知哈希（64位）
KEY_PHASH_144 = 'pHash_144'  # 感知哈希（144位）
KEY_PHASH_256 = 'pHash_256'  # 感知哈希（256位）
KEY_DHASH_64 = 'dHash_64'  # 差异哈希（64位）
KEY_DHASH_144 = 'dHash_144'  # 差异哈希（144位）
KEY_DHASH_256 = 'dHash_256'  # 差异哈希（256位）
KEY_BELONG_COMIC_PATH = 'belong_comic_path'  # 图片所属漫画的路径
KEY_BELONG_COMIC_FILETYPE = 'belong_comic_filetype'  # 图片所属漫画的文件类型
KEY_BELONG_COMIC_FINGERPRINT = 'belong_comic_fingerprint'  # 图片所属漫画的文件指纹

HASH_LENGTHS = (64, 144, 256)

# 算法类或实例对应数据库字段前缀，统一处理类与实例的传入方式
HASH_ALGORITHMS = (
    (SimilarAlgorithm.aHash, 'aHash_'),
    (SimilarAlgorithm.pHash, 'pHash_'),
    (SimilarAlgorithm.dHash, 'dHash_'),
)

HASH_COLUMNS = (
    KEY_AHASH_64, KEY_AHASH_144, KEY_AHASH_256,
    KEY_PHASH_64, KEY_PHASH_144, KEY_PHASH_256,
    KEY_DHASH_64, KEY_DHASH_144, KEY_DHASH_256,
)

DB_COLUMNS = (
                 KEY_FILEPATH,
                 KEY_FAKE_PATH,
                 KEY_FILESIZE_BYTES,
             ) + HASH_COLUMNS + (
                 KEY_BELONG_COMIC_PATH,
                 KEY_BELONG_COMIC_FILETYPE,
                 KEY_BELONG_COMIC_FINGERPRINT,
             )


class DBImageInfo:
    """图片信息数据库
    主键为虚拟图片路径"""

    def __init__(self, db_file: str = DB_FILEPATH):
        self.db_filepath = db_file
        self.check_exist(db_file)
        self.conn = sqlite3.connect(db_file, check_same_thread=False)
        self.cursor = self.conn.cursor()

    def check_exist(self, db_file: str = DB_FILEPATH):
        """检查初始数据库是否存在，不存在则建表"""
        if os.path.exists(db_file):
            return

        conn = sqlite3.connect(db_file)
        try:
            cursor = conn.cursor()
            sql = (
                f'CREATE TABLE IF NOT EXISTS {TABLE_NAME} ('
                f'{KEY_FILEPATH} TEXT, '
                f'{KEY_FAKE_PATH} TEXT PRIMARY KEY, '
                f'{KEY_FILESIZE_BYTES} INTEGER, '
                f'{KEY_AHASH_64} TEXT, '
                f'{KEY_AHASH_144} TEXT, '
                f'{KEY_AHASH_256} TEXT, '
                f'{KEY_PHASH_64} TEXT, '
                f'{KEY_PHASH_144} TEXT, '
                f'{KEY_PHASH_256} TEXT, '
                f'{KEY_DHASH_64} TEXT, '
                f'{KEY_DHASH_144} TEXT, '
                f'{KEY_DHASH_256} TEXT, '
                f'{KEY_BELONG_COMIC_PATH} TEXT, '
                f'{KEY_BELONG_COMIC_FILETYPE} TEXT, '
                f'{KEY_BELONG_COMIC_FINGERPRINT} TEXT'
                ')'
            )
            cursor.execute(sql)
            conn.commit()
            cursor.close()
        finally:
            conn.close()

    # ---------- 私有辅助方法 ----------

    @staticmethod
    def _get_hash_key(hash_type: TYPES_HASH_ALGORITHM, hash_length: int) -> str:
        """根据 hash 类型与长度获取数据库字段名"""
        for algorithm, prefix in HASH_ALGORITHMS:
            if isinstance(hash_type, algorithm) or hash_type == algorithm:
                return prefix + str(hash_length)
        raise Exception('未知的hash类型')

    @staticmethod
    def _get_fake_path(image_path: str, comic_path: str) -> str:
        """组合漫画路径与图片路径，生成虚拟路径"""
        image_path = os.path.normpath(image_path)
        comic_path = os.path.normpath(comic_path)
        return os.path.normpath(os.path.join(comic_path, image_path))

    @staticmethod
    def _get_delete_fake_path(image_path: str, comic_path: str) -> str:
        """生成删除记录时使用的虚拟路径"""
        return os.path.normpath(os.path.join(comic_path, os.path.basename(image_path)))

    @staticmethod
    def _get_image_values(image_info: ImageInfoBase, image_path: str) -> dict:
        """把图片信息对象转换为数据库字段字典"""
        values = {
            KEY_FILEPATH: image_path,
            KEY_FILESIZE_BYTES: image_info.filesize,
            KEY_BELONG_COMIC_PATH: image_info.belong_comic_path,
            KEY_BELONG_COMIC_FILETYPE: image_info.belong_comic_filetype.text,
            KEY_BELONG_COMIC_FINGERPRINT: image_info.belong_comic_fingerprint,
        }
        # 只更新存在的 hash 值，避免把已保存的 hash 覆盖为空
        for hash_length in HASH_LENGTHS:
            for algorithm, prefix in HASH_ALGORITHMS:
                key = prefix + str(hash_length)
                hash_value = image_info.get_hash(algorithm, hash_length)
                if hash_value:
                    values[key] = hash_value
        return values

    @staticmethod
    def _row_to_dict(columns, row) -> dict:
        """把查询结果行转换为字段名-字段值的字典"""
        result = {}
        for index, column in enumerate(columns):
            result[column] = row[index]
        return result

    @staticmethod
    def _build_image_info(row_dict: dict) -> ImageInfoBase:
        """根据数据库记录还原图片信息类"""
        comic_filetype = row_dict[KEY_BELONG_COMIC_FILETYPE]
        if comic_filetype == FileType.Folder.text:
            image_info = ImageInfoFolder(image_path=row_dict[KEY_FILEPATH])
        elif comic_filetype == FileType.Archive.text:
            image_info = ImageInfoArchive(image_path=row_dict[KEY_FILEPATH])
        else:
            raise Exception('漫画文件类型错误')

        image_info.update_filesize(row_dict[KEY_FILESIZE_BYTES])
        image_info.update_belong_comic_path(row_dict[KEY_BELONG_COMIC_PATH])
        image_info.update_belong_comic_fingerprint(row_dict[KEY_BELONG_COMIC_FINGERPRINT])
        for hash_length in HASH_LENGTHS:
            for algorithm, prefix in HASH_ALGORITHMS:
                key = prefix + str(hash_length)
                hash_value = row_dict[key]
                if hash_value:
                    image_info.update_hash(hash_value, algorithm, hash_length)
        return image_info

    @staticmethod
    def _get_unique_values(rows) -> list:
        """从查询结果中提取第一列并去重，保持数据库返回顺序"""
        values = []
        for row in rows:
            value = row[0]
            if value not in values:
                values.append(value)
        return values

    def _insert_fake_path(self, fake_path: str):
        """插入虚拟路径主键，已存在时忽略"""
        sql = f'INSERT OR IGNORE INTO {TABLE_NAME} ({KEY_FAKE_PATH}) VALUES (?)'
        self.cursor.execute(sql, (fake_path,))

    def _update_values(self, where_key: str, where_value: str, values: dict):
        """按指定字段更新记录"""
        set_items = []
        params = []
        for key in values:
            set_items.append(f'{key} = ?')
            params.append(values[key])
        params.append(where_value)

        set_sql = ', '.join(set_items)
        sql = f'UPDATE {TABLE_NAME} SET {set_sql} WHERE {where_key} = ?'
        self.cursor.execute(sql, params)
        self.conn.commit()

    def _get_all_hashs_dict(self, with_filesize: bool) -> Dict[str, Dict[str, str]]:
        """获取所有图片的全部 hash 值"""
        if with_filesize:
            columns = (KEY_FAKE_PATH, KEY_FILESIZE_BYTES) + HASH_COLUMNS
        else:
            columns = (KEY_FAKE_PATH,) + HASH_COLUMNS

        columns_sql = ', '.join(columns)
        self.cursor.execute(f'SELECT {columns_sql} FROM {TABLE_NAME}')

        hashs_dict = {}
        for row in self.cursor.fetchall():
            row_dict = self._row_to_dict(columns, row)
            inside_hash_dict = {}
            for key in HASH_COLUMNS:
                inside_hash_dict[key] = row_dict[key]

            if with_filesize:
                key_name = str(row_dict[KEY_FAKE_PATH]) + str(row_dict[KEY_FILESIZE_BYTES])
            else:
                key_name = row_dict[KEY_FAKE_PATH]
            hashs_dict[key_name] = inside_hash_dict
        return hashs_dict

    # ---------- 写入与更新 ----------

    def add(self, image_info: ImageInfoBase):
        """添加/更新记录"""
        image_path = os.path.normpath(image_info.image_path)
        comic_path = os.path.normpath(image_info.belong_comic_path)
        fake_path = self._get_fake_path(image_path, comic_path)

        self._insert_fake_path(fake_path)
        values = self._get_image_values(image_info, image_path)
        self._update_values(KEY_FAKE_PATH, fake_path, values)

    def update_belong_comic_moved(self, comic_fingerprint: str, old_comic_path: str, new_comic_path: str):
        """更新数据库中已移动路径的漫画对应的图片路径与虚拟路径"""
        old_comic_path = os.path.normpath(old_comic_path)
        new_comic_path = os.path.normpath(new_comic_path)

        # 先检查新的漫画路径是否已经存在且文件指纹不同，如果符合则删除
        db_fingerprints_new_path = self.get_belong_comic_fingerprint_by_belong_comic_path(new_comic_path)
        for fingerprint in db_fingerprints_new_path:
            if fingerprint != comic_fingerprint:
                delete_sql = (f'DELETE FROM {TABLE_NAME} '
                              f'WHERE {KEY_BELONG_COMIC_PATH} = ? '
                              f'AND {KEY_BELONG_COMIC_FINGERPRINT} = ?')
                self.cursor.execute(delete_sql, (new_comic_path, fingerprint))

        select_sql = (f'SELECT {KEY_FAKE_PATH}, {KEY_FILEPATH}, {KEY_BELONG_COMIC_FILETYPE} '
                      f'FROM {TABLE_NAME} '
                      f'WHERE {KEY_BELONG_COMIC_PATH} = ? '
                      f'AND {KEY_BELONG_COMIC_FINGERPRINT} = ?')
        self.cursor.execute(select_sql, (old_comic_path, comic_fingerprint))
        rows = self.cursor.fetchall()

        for fake_path, image_path, comic_filetype in rows:
            new_image_path, new_fake_path = self._get_moved_image_paths(
                image_path, comic_filetype, old_comic_path, new_comic_path)

            if new_fake_path != fake_path:
                # 目标主键已存在时先删除，避免主键冲突
                delete_conflict_sql = f'DELETE FROM {TABLE_NAME} WHERE {KEY_FAKE_PATH} = ?'
                self.cursor.execute(delete_conflict_sql, (new_fake_path,))

            update_sql = (f'UPDATE {TABLE_NAME} SET '
                          f'{KEY_FAKE_PATH} = ?, '
                          f'{KEY_FILEPATH} = ?, '
                          f'{KEY_BELONG_COMIC_PATH} = ? '
                          f'WHERE {KEY_FAKE_PATH} = ?')
            self.cursor.execute(update_sql, (new_fake_path, new_image_path, new_comic_path, fake_path))

        self.conn.commit()

    def _get_moved_image_paths(self, image_path: str, comic_filetype: str,
                               old_comic_path: str, new_comic_path: str) -> Tuple[str, str]:
        """根据移动前后的漫画路径，计算图片新的图片路径与虚拟路径"""
        image_path = os.path.normpath(image_path)
        if comic_filetype == FileType.Folder.text:
            # 文件夹类漫画的图片位于漫画目录内，按相对路径替换漫画目录
            try:
                relative_path = os.path.relpath(image_path, old_comic_path)
            except ValueError:
                relative_path = ''
            if not relative_path or relative_path == os.pardir or relative_path.startswith(os.pardir + os.sep):
                relative_path = os.path.basename(image_path)
            new_image_path = os.path.normpath(os.path.join(new_comic_path, relative_path))
            return new_image_path, self._get_fake_path(new_image_path, new_comic_path)

        # 压缩文件类漫画的图片路径为压缩包内相对路径，保持不变，仅重新生成虚拟路径
        return image_path, self._get_fake_path(image_path, new_comic_path)

    def delete(self, image_path: str, comic_path: str):
        """删除记录"""
        fake_path = self._get_delete_fake_path(image_path, comic_path)
        sql = f'DELETE FROM {TABLE_NAME} WHERE {KEY_FAKE_PATH} = ?'
        self.cursor.execute(sql, (fake_path,))
        self.conn.commit()

    def delete_useless_items(self):
        """删除无效的项目"""
        # 文件夹类漫画按图片路径判断，压缩文件类漫画按漫画路径判断
        sql = (f'SELECT {KEY_FILEPATH}, {KEY_BELONG_COMIC_PATH}, {KEY_BELONG_COMIC_FILETYPE} '
               f'FROM {TABLE_NAME}')
        self.cursor.execute(sql)
        rows = self.cursor.fetchall()

        for image_path, comic_path, comic_filetype in rows:
            if comic_filetype == FileType.Folder.text:
                if not os.path.exists(image_path):
                    self.delete(image_path, comic_path)
            elif comic_filetype == FileType.Archive.text:
                if not os.path.exists(comic_path):
                    self.delete(image_path, comic_path)

    def clear(self):
        """清空数据库"""
        self.cursor.execute(f'DELETE FROM {TABLE_NAME}')
        self.conn.commit()
        self._vacuum()

    # ---------- 查询 ----------

    def get_image_info_by_hash(self, hash_: str, hash_type: TYPES_HASH_ALGORITHM) -> List[ImageInfoBase]:
        """根据hash值获取图片信息类"""
        key_hash = self._get_hash_key(hash_type, len(hash_))
        columns_sql = ', '.join(DB_COLUMNS)
        sql = f'SELECT {columns_sql} FROM {TABLE_NAME} WHERE {key_hash} = ?'
        self.cursor.execute(sql, (hash_,))

        results_image_info = []
        for row in self.cursor.fetchall():
            row_dict = self._row_to_dict(DB_COLUMNS, row)
            results_image_info.append(self._build_image_info(row_dict))
        return results_image_info

    def get_fake_path_by_belong_comic(self, comic_path: str, comic_fingerprint: str) -> list:
        """根据所属漫画信息获取主键虚拟路径"""
        sql = (f'SELECT {KEY_FAKE_PATH} FROM {TABLE_NAME} '
               f'WHERE {KEY_BELONG_COMIC_PATH} = ? '
               f'AND {KEY_BELONG_COMIC_FINGERPRINT} = ?')
        self.cursor.execute(sql, (comic_path, comic_fingerprint))
        return self._get_unique_values(self.cursor.fetchall())

    def get_belong_comic_path_by_belong_comic_fingerprint(self, comic_fingerprint: str) -> list:
        """根据所属漫画的指纹获取数据库中对应的漫画路径"""
        sql = f'SELECT {KEY_BELONG_COMIC_PATH} FROM {TABLE_NAME} WHERE {KEY_BELONG_COMIC_FINGERPRINT} = ?'
        self.cursor.execute(sql, (comic_fingerprint,))
        return self._get_unique_values(self.cursor.fetchall())

    def get_hashs_by_belong_comic_fingerprint(self, comic_fingerprint: str, hash_algorithm: TYPES_HASH_ALGORITHM,
                                              hash_length: int) -> List[str]:
        """根据所属漫画的指纹获取数据库中对应的图片hash值"""
        key_hash = self._get_hash_key(hash_algorithm, hash_length)
        sql = f'SELECT {key_hash} FROM {TABLE_NAME} WHERE {KEY_BELONG_COMIC_FINGERPRINT} = ?'
        self.cursor.execute(sql, (comic_fingerprint,))

        hashs = []
        for row in self.cursor.fetchall():
            if row[0]:
                hashs.append(row[0])
        return hashs

    def get_belong_comic_fingerprint_by_belong_comic_path(self, comic_path: str) -> list:
        """根据所属漫画的路径获取数据库中对应的指纹"""
        sql = f'SELECT {KEY_BELONG_COMIC_FINGERPRINT} FROM {TABLE_NAME} WHERE {KEY_BELONG_COMIC_PATH} = ?'
        self.cursor.execute(sql, (comic_path,))
        return self._get_unique_values(self.cursor.fetchall())

    def get_hashs(self, hash_algorithm: TYPES_HASH_ALGORITHM, hash_length: int) -> List[str]:
        """获取所有图片的hash值"""
        key_hash = self._get_hash_key(hash_algorithm, hash_length)
        sql = f'SELECT {KEY_BELONG_COMIC_PATH}, {key_hash} FROM {TABLE_NAME}'
        self.cursor.execute(sql)

        hashs = []
        for comic_path, hash_value in self.cursor.fetchall():
            if comic_path and os.path.exists(comic_path):  # 仅获取存在的漫画数据
                hashs.append(hash_value)
        return hashs

    def get_fingerprint_hashs_all_type(self) -> Dict[str, Dict[str, str]]:
        """获取所有图片的hash值
        键为图片指纹（虚拟图片路径+文件大小bytes），值为3种图片hash*3种长度的字典"""
        return self._get_all_hashs_dict(True)

    def get_hashs_all_type(self) -> Dict[str, Dict[str, str]]:
        """获取所有图片的hash值
        键为虚拟图片路径，值为3种图片hash*3种长度的字典"""
        return self._get_all_hashs_dict(False)

    def is_image_exist(self, image_path: str, comic_path: str) -> bool:
        """检查图片记录在数据库中是否已存在"""
        fake_path = self._get_delete_fake_path(image_path, comic_path)
        sql = f'SELECT 1 FROM {TABLE_NAME} WHERE {KEY_FAKE_PATH} = ?'
        self.cursor.execute(sql, (fake_path,))
        return self.cursor.fetchone() is not None

    def get_info_item_count(self) -> int:
        """统计数据库中记录的图片数量"""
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

    def _vacuum(self):
        """手动清除空闲列表数据"""
        self.cursor.execute('VACUUM')
