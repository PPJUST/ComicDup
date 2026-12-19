# 主窗口
"""
子线程运行顺序：
1.主程序读取需要检索的目录，传递给 子线程-搜索漫画
2.子线程-搜索漫画 执行后得到一个漫画路径列表，将该列表传递给 子线程-分析漫画信息
3.子线程-分析漫画信息 执行后得到一个漫画信息类列表，将其保存到本地数据库中
4.分析得到的漫画信息类列表，提取其中每本漫画的N张图片路径，传递给 子线程-分析图片信息
5.子线程-分析图片信息 执行后得到一个图片信息类列表，将其保存到本地数据库中
6.分析得到的图片信息类列表，提取其中的图片hash值，传递给 子线程-对比图片hash值
7.子线程-对比图片hash值 执行后得到一个漫画相似组列表，该列表为初步筛选结果
8.如果需要使用增强算法，则将得到的漫画相似组列表传递给对应的子线程并执行，得到一个经过二次筛选的漫画相似组列表
9.提取该漫画相似组列表，并显示在UI中
"""
import os
import sys
from typing import List

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from common.class_comic import ComicInfoBase
from common.class_image import ImageInfoBase
from common.class_runtime import TYPE_RUNTIME_INFO, TypeRuntimeInfo
from components import widget_exec, widget_setting_algorithm, widget_setting_match, widget_setting_comic, \
    widget_search_list, widget_runtime_info, widget_similar_result_filter, widget_assembler_similar_result_preview, \
    dialog_match_result_cache, widget_cache_manager
from components.obeject_ import ObjectEmittingStream
from components.window.window_model import WindowModel
from components.window.window_viewer import WindowViewer
from thread.thread_analyse_comic_info import ThreadAnalyseComicInfo
from thread.thread_analyse_image_info import ThreadAnalyseImageInfo
from thread.thread_compare_comic import ThreadCompareComic
from thread.thread_refresh_comic_db import ThreadRefreshComicDB
from thread.thread_save_comic import ThreadSaveComic
from thread.thread_save_image import ThreadSaveImage
from thread.thread_search_comic import ThreadSearchComic


class WindowPresenter(QObject):
    """主窗口的桥梁组件"""
    SignalRuntimeInfo = Signal(object, str, name='运行信息')

    def __init__(self, viewer: WindowViewer, model: WindowModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        self.is_stop = False  # 是否停止
        self._comic_paths_search = []  # 检索漫画列表

        self._init_widgets()
        self._init_threads()
        self._set_thread_setting()
        self._set_thread_db()
        self._init_viewer()
        self._update_cache_info()
        self._bind_signal()
        self._bind_thread_signal()
        self._bind_model_signal()
        self._init_stderr_stream()

    def _init_widgets(self):
        """实例化控件"""
        self.widget_exec = widget_exec.get_presenter()
        self.widget_setting_algorithm = widget_setting_algorithm.get_presenter()
        self.widget_setting_match = widget_setting_match.get_presenter()
        self.widget_setting_comic = widget_setting_comic.get_presenter()
        self.widget_search_list = widget_search_list.get_presenter()
        self.widget_runtime_info = widget_runtime_info.get_presenter()
        self.widget_similar_result_filter = widget_similar_result_filter.get_presenter()
        self.assembler_similar_result_preview = widget_assembler_similar_result_preview.get_assembler()
        self.similar_result_preview = self.assembler_similar_result_preview.get_presenter()
        self.presenter_match_result_cache = dialog_match_result_cache.get_presenter()
        self.dialog_match_result_cache = self.presenter_match_result_cache.get_viewer()
        self.widget_cache_manager = widget_cache_manager.get_presenter()

    def _init_threads(self):
        """实例化子线程"""
        self.thread_search_comic = ThreadSearchComic()
        self.thread_analyse_comic_info = ThreadAnalyseComicInfo()
        self.thread_analyse_image_info = ThreadAnalyseImageInfo()
        self.thread_compare_comic = ThreadCompareComic()
        self.thread_save_comic = ThreadSaveComic()
        self.thread_save_image = ThreadSaveImage()
        self.thread_refresh_comic_db = ThreadRefreshComicDB()

    def _set_thread_db(self):
        """将数据库传递给子线程"""
        self.thread_save_comic.set_db_comic_info(self.model.get_comic_db())
        self.thread_save_comic.set_db_image_info(self.model.get_image_db())
        self.thread_save_image.set_db_image_info(self.model.get_image_db())

    def _bind_model_signal(self):
        """绑定模型信号"""
        self.model.SignalRuntimeInfo.connect(self.update_runtime_info_textline)

    def _init_stderr_stream(self):
        """打包运行时将标准错误输出显示到界面"""
        # frozen处理PyInstaller打包，_nuitka处理Nuitka打包
        is_packaged = getattr(sys, 'frozen', False)
        is_packaged = is_packaged or getattr(sys, '_nuitka', False)
        is_packaged = is_packaged or '__compiled__' in globals()
        if not is_packaged:
            return

        self.stderr_stream = ObjectEmittingStream()
        self.stderr_stream.TextWritten.connect(self._show_stderr_text)
        sys.stderr = self.stderr_stream

    def open_dialog_match_result_cache(self):
        """打开历史记录dialog"""
        self.dialog_match_result_cache.exec()

    def load_last_result(self, match_result: List[List[ComicInfoBase]]):
        """加载匹配结果"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '正在加载历史匹配结果')
        # 由于历史记录中可能存在已经被删除的项目，所以需要进行一次存在校验
        match_result_filter = self._filter_existing_comic_info_groups(match_result)
        self.load_cache_similar_result(match_result_filter)
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '完成加载历史匹配结果')

    def _filter_existing_comic_info_groups(self, comic_info_groups: List[List[ComicInfoBase]]):
        """过滤掉已经不存在的漫画信息"""
        result = []
        for group in comic_info_groups:
            group_filter = []
            for comic_info in group:
                if os.path.exists(comic_info.filepath):
                    group_filter.append(comic_info)
            result.append(group_filter)
        return result

    def open_about(self):
        """打开程序说明"""
        QMessageBox.information(self.viewer, "提示", "编写中...")

    def start(self):
        """执行查重"""
        # 开始计时
        self.widget_runtime_info.start_time()

        # 禁用相关设置选项
        self._set_options_state(False)

        # 获取需要检索的路径
        search_paths = self.widget_search_list.get_paths()
        if not search_paths:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '未选择需要检索的目录')
            self.stop()
            return

        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '执行查找重复项')

        # 切换到运行信息页
        self.viewer.turn_page_running_info()

        # 将设置项重新传递给子线程
        self._set_thread_setting()

        # 子线程启动
        self.is_stop = False
        self.start_search_comic()

    def stop(self):
        """停止查重"""
        self.is_stop = True
        self._set_options_state(True)
        self.widget_runtime_info.stop_time()
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '当前匹配任务已结束')
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '-' * 200)
        self.thread_search_comic.set_stop()
        self.thread_analyse_comic_info.set_stop()
        self.thread_save_comic.set_stop()
        self.thread_analyse_image_info.set_stop()
        self.thread_save_image.set_stop()
        self.thread_compare_comic.set_stop()
        self.thread_refresh_comic_db.set_stop()

    """子线程方法"""

    def _can_start_thread(self, name: str) -> bool:
        """检查是否可以启动子线程"""
        print('启动子线程-' + name)
        if self.is_stop:
            self.stop()
            return False
        return True

    def _can_handle_thread_finished(self, name: str) -> bool:
        """检查是否需要处理子线程结果"""
        print('子线程-' + name + '执行完毕')
        if self.is_stop:
            self.stop()
            return False
        return True

    def start_search_comic(self):
        """启动子线程-搜索漫画"""
        if not self._can_start_thread('搜索漫画'):
            return
        self.thread_search_comic.start()

    def thread_search_comic_finished(self):
        """子线程-搜索漫画执行完毕"""
        if not self._can_handle_thread_finished('搜索漫画'):
            return

        # 提取漫画路径列表
        comics_path = self.thread_search_comic.get_comics_path()
        print('提取到的漫画数量', len(comics_path))
        if not comics_path:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '未找到任何漫画')
            self.stop()
            return
        self._comic_paths_search = comics_path  # 赋值给变量，用于后续使用
        # 传递给 子线程-分析漫画信息
        self.start_thread_analyse_comic_info(comics_path)

    def start_thread_analyse_comic_info(self, comics_path: list):
        """启动子线程-分析漫画信息"""
        if not self._can_start_thread('分析漫画信息'):
            return
        self.thread_analyse_comic_info.set_comics(comics_path)
        self.thread_analyse_comic_info.start()

    def thread_analyse_comic_info_finished(self):
        """子线程-分析漫画信息执行完毕"""
        if not self._can_handle_thread_finished('分析漫画信息'):
            return

        # 提取漫画信息类字典
        comic_info_dict = self.thread_analyse_comic_info.get_comic_info_dict()
        comic_info_list = list(comic_info_dict.values())
        print('分析完成的漫画数量', len(comic_info_list))
        if not comic_info_list:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '未找到任何漫画')
            self.stop()
            return
        # 保存到本地数据库中
        self.start_save_comic_info(comic_info_list)

    def start_save_comic_info(self, comic_info_list: List[ComicInfoBase]):
        """启动子线程-保存漫画信息到数据库"""
        if not self._can_start_thread('保存漫画信息到数据库'):
            return
        self.thread_save_comic.set_comic_info_list(comic_info_list)
        self.thread_save_comic.start()

    def thread_save_comic_info_finished(self):
        """子线程-保存漫画信息到数据库执行完毕"""
        if not self._can_handle_thread_finished('保存漫画信息到数据库'):
            return
        comic_info_list = self.thread_save_comic.get_comic_info_list()
        self.start_analyse_image_info(comic_info_list)

    def start_analyse_image_info(self, comic_info_list: List[ComicInfoBase]):
        """启动子线程-分析图片信息"""
        # 保持与原有日志顺序一致
        print('启动子线程-分析图片信息')
        print('需分析图片的漫画数量', len(comic_info_list))
        if self.is_stop:
            self.stop()
            return
        self.thread_analyse_image_info.set_comic_info_list(comic_info_list)
        # 哈希值字典，键为图片指纹（虚拟图片路径+文件大小bytes），值为3种图片hash*3种长度的字典
        db_image_fingerprint_hashs_dict = self.model.get_fingerprint_hashs_all_type()
        self.thread_analyse_image_info.set_db_image_hashs_dict(db_image_fingerprint_hashs_dict)
        self.thread_analyse_image_info.start()

    def thread_analyse_image_info_finished(self):
        """子线程-分析图片信息执行完毕"""
        if not self._can_handle_thread_finished('分析图片信息'):
            return

        # 提取图片信息字典
        image_info_dict = self.thread_analyse_image_info.get_image_info_dict()
        print('分析完成的图片数量', len(image_info_dict))
        if not image_info_dict:
            self.stop()
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Warning, '未找到任何图片')
            return
        # 保存到本地数据库中
        self.start_save_image_info(image_info_dict.values())

    def start_save_image_info(self, image_info_list: List[ImageInfoBase]):
        """启动子线程-保存图片信息到数据库"""
        if not self._can_start_thread('保存图片信息到数据库'):
            return
        self.thread_save_image.set_image_info_list(image_info_list)
        self.thread_save_image.start()

    def thread_save_image_info_finished(self):
        """子线程-保存图片信息到数据库执行完毕"""
        if not self._can_handle_thread_finished('保存图片信息到数据库'):
            return

        # 提取漫画信息类列表
        comic_info_dict = self.thread_analyse_comic_info.get_comic_info_dict()
        comic_info_list = list(comic_info_dict.values())
        # 将提取的漫画信息类列表传递给子线程
        self.start_thread_compare_comic(comic_info_list)

    def start_thread_compare_comic(self, comic_info_list: List[ComicInfoBase]):
        """启动子线程-对比漫画信息"""
        if not self._can_start_thread('对比漫画信息'):
            return

        # 传递参数
        is_match_cache = self.widget_setting_match.get_is_match_cache()  # 是否匹配缓存
        if is_match_cache:
            cache_comic_info_list = self.model.get_comic_infos()  # 缓存中的漫画信息类列表
            self.thread_compare_comic.set_cache_comic_info_list(cache_comic_info_list)
        # 哈希值字典，键为虚拟图片路径，值为3种图片hash*3种长度的字典
        image_hash_dict = self.model.get_hashs_all_type()
        self.thread_compare_comic.set_image_hash_dict(image_hash_dict)

        self.thread_compare_comic.set_comic_info_list(comic_info_list)
        self.thread_compare_comic.start()

    def thread_compare_comic_finished(self):
        """子线程-对比漫画信息执行完毕"""
        if not self._can_handle_thread_finished('对比漫画信息'):
            return

        similar_groups = self.thread_compare_comic.get_similar_groups()
        # 生成组中漫画的预览图并保存到数据库中
        self.model.save_comic_preview(similar_groups)
        # 保存相似匹配结果到本地缓存
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '正在保存相似匹配结果到本地缓存')
        self.presenter_match_result_cache.save_match_result(similar_groups)
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.Notice, '完成保存相似匹配结果到本地缓存')
        # 更新缓存统计信息
        self._update_cache_info()
        # 显示匹配结果
        self.show_similar_result(similar_groups)

    def show_similar_result(self, comic_info_groups: List[List[ComicInfoBase]]):
        """显示相似匹配结果"""
        if not self.is_stop:
            self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '显示相似匹配结果')
            self.assembler_similar_result_preview.clear()
            self.assembler_similar_result_preview.set_groups(comic_info_groups)
            self.assembler_similar_result_preview.show_similar_result()
            self.order_similar_result_in_group()  # 手动进行一次排序
            self.viewer.turn_page_match_result()

        self.stop()

    def load_cache_similar_result(self, comic_info_groups: List[List[ComicInfoBase]]):
        """显示缓存中的相似匹配结果"""
        self.assembler_similar_result_preview.clear()
        self.assembler_similar_result_preview.set_groups(comic_info_groups)
        self.assembler_similar_result_preview.show_similar_result()
        self.order_similar_result_in_group()  # 手动进行一次排序
        self.viewer.turn_page_match_result()

    """缓存管理相关方法"""

    def _prepare_before_cache_thread(self):
        """缓存管理相关子线程启动前的准备操作"""
        # 开始计时
        self.widget_runtime_info.start_time()
        # 禁用相关设置选项
        self._set_options_state(False)
        # 切换到运行信息页
        self.viewer.turn_page_running_info()
        # 将设置项重新传递给子线程
        self._set_thread_setting()
        self.is_stop = False

    def refresh_cache(self):
        """刷新缓存"""
        self._prepare_before_cache_thread()
        # 刷新漫画数据库项目
        # 获取存储的漫画路径列表
        comics_path_list = self.model.get_comic_paths()
        # 传递参数
        self.thread_refresh_comic_db.set_comics_path(comics_path_list)
        self.thread_refresh_comic_db.set_comic_db(self.model.get_comic_db())
        # 重新分析漫画信息并刷新漫画数据库
        self.thread_refresh_comic_db.start()

        # note 不刷新图片数据库项目

    def thread_refresh_comic_db_finished(self):
        """子线程-刷新缓存数据执行完毕"""
        print('子线程-刷新缓存数据执行完毕')
        if self.is_stop:
            return
        self.stop()

    def delete_useless_cache(self):
        """删除无用缓存"""
        self.model.delete_useless_cache()

    def clear_cache(self):
        """清空缓存"""
        self.model.clear_cache()
        self._update_cache_info()  # 更新统计信息

    def match_cache_data_self(self):
        """漫画数据库项目自我匹配"""
        self.SignalRuntimeInfo.emit(TypeRuntimeInfo.StepInfo, '开始数据库内部匹配')
        # 跳步启动子线程
        self._prepare_before_cache_thread()
        cache_comic_info_list = self.model.get_comic_infos()  # 缓存中的漫画信息类列表
        image_hash_dict = self.model.get_hashs_all_type()  # 哈希值字典，键为虚拟图片路径，值为3种图片hash*3种长度的字典
        self.thread_compare_comic.set_image_hash_dict(image_hash_dict)
        self.thread_compare_comic.set_comic_info_list(cache_comic_info_list)
        self.thread_compare_comic.set_cache_comic_info_list(
            cache_comic_info_list)  # note 缓存变量也要赋值，防止同时勾选匹配缓存选项时缓存变量没有值的问题
        self.thread_compare_comic.start()

    """运行信息方法"""

    def _show_stderr_text(self, text: str):
        """显示运行信息-错误信息"""
        if text and text.strip():
            self.update_runtime_info_textline(TypeRuntimeInfo.Warning, f'报错信息：{text}')

    def update_runtime_info_index(self, index: int, count: int):
        """更新运行信息-步骤索引"""
        self.widget_runtime_info.update_step_index(index)
        self.widget_runtime_info.update_step_count(count)

    def update_runtime_info_title(self, title: str):
        """更新运行信息-步骤标题"""
        self.widget_runtime_info.update_step_title(title)

    def update_runtime_info_rate(self, rate: str):
        """更新运行信息-步骤内部进度"""
        self.widget_runtime_info.update_progress_current(rate)

    def update_runtime_info_textline(self, info_type: TYPE_RUNTIME_INFO, text_info: str):
        """更新运行信息-文本行信息"""
        self.widget_runtime_info.update_textline(info_type, text_info)

    def order_similar_result_in_group(self):
        """组内排序相似匹配结果"""
        order_key = self.widget_similar_result_filter.get_order_key_in_group()
        order_direction = self.widget_similar_result_filter.get_order_direction_in_group()
        self.assembler_similar_result_preview.sort_groups_item(order_key, order_direction)

    def order_similar_result_between_group(self):
        """组间排序相似匹配结果"""
        order_key = self.widget_similar_result_filter.get_order_key_between_group()
        order_direction = self.widget_similar_result_filter.get_order_direction_between_group()
        self.assembler_similar_result_preview.sort_groups(order_key, order_direction)

    def _set_thread_setting(self):
        """将设置选项传参给子线程"""
        self._set_search_comic_setting()
        self._set_analyse_comic_info_setting()
        self._set_save_comic_setting()
        self._set_analyse_image_info_setting()
        self._set_save_image_setting()
        self._set_compare_comic_setting()
        self._set_refresh_comic_db_setting()

    def _set_search_comic_setting(self):
        """设置子线程-搜索漫画"""
        self.thread_search_comic.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_search_comic.set_max_workers(thread_count)
        search_paths = self.widget_search_list.get_paths()  # 搜索路径
        self.thread_search_comic.set_search_list(search_paths)
        pages_lower_limit = self.widget_setting_comic.get_pages_lower_limit()  # 漫画页数下限
        self.thread_search_comic.set_pages_lower_limit(pages_lower_limit)
        is_analyze_archive = self.widget_setting_comic.get_is_analyze_archive()  # 是否识别压缩文件
        self.thread_search_comic.set_is_check_archive(is_analyze_archive)
        is_allow_other_filetypes = self.widget_setting_comic.get_is_allow_other_filetypes()  # 是否允许其他文件类型
        self.thread_search_comic.set_is_allow_other_filetypes(is_allow_other_filetypes)

    def _set_analyse_comic_info_setting(self):
        """设置子线程-分析漫画信息"""
        self.thread_analyse_comic_info.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_analyse_comic_info.set_max_workers(thread_count)

    def _set_save_comic_setting(self):
        """设置子线程-保存漫画信息到数据库"""
        self.thread_save_comic.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_save_comic.set_max_workers(thread_count)

    def _set_analyse_image_info_setting(self):
        """设置子线程-分析图片信息"""
        self.thread_analyse_image_info.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_analyse_image_info.set_max_workers(thread_count)
        extract_pages = self.widget_setting_match.get_extract_pages()  # 每本漫画提取的页数
        self.thread_analyse_image_info.set_extract_pages(extract_pages)
        hash_algorithm = self.widget_setting_algorithm.get_base_algorithm()  # hash算法
        self.thread_analyse_image_info.set_hash_type(hash_algorithm)
        hash_length = self.widget_setting_algorithm.get_hash_length()  # hash长度
        self.thread_analyse_image_info.set_hash_length(hash_length)

    def _set_save_image_setting(self):
        """设置子线程-保存图片信息到数据库"""
        self.thread_save_image.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_save_image.set_max_workers(thread_count)

    def _set_compare_comic_setting(self):
        """设置子线程-对比漫画信息"""
        self.thread_compare_comic.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_compare_comic.set_max_workers(thread_count)

        is_match_cache = self.widget_setting_match.get_is_match_cache()  # 是否匹配缓存
        self.thread_compare_comic.set_is_match_cache(is_match_cache)
        is_match_near_page_count = self.widget_setting_match.get_is_match_near_page_count()  # 是否仅匹配相近页数的漫画
        self.thread_compare_comic.set_is_match_near_page_count(is_match_near_page_count)

        extract_pages = self.widget_setting_match.get_extract_pages()  # 每本漫画提取的页数
        self.thread_compare_comic.set_extract_pages(extract_pages)
        hash_algorithm = self.widget_setting_algorithm.get_base_algorithm()  # hash算法
        self.thread_compare_comic.set_hash_type(hash_algorithm)
        hash_length = self.widget_setting_algorithm.get_hash_length()  # hash长度
        self.thread_compare_comic.set_hash_length(hash_length)
        hamming_distance = self.widget_setting_algorithm.get_hamming_distance()  # 汉明距离阈值
        self.thread_compare_comic.set_hamming_distance(hamming_distance)

        is_match_same_parent_dir = self.widget_setting_match.get_is_match_same_parent_folder()  # 是否仅匹配相同父目录
        self.thread_compare_comic.set_is_match_same_parent_dir(is_match_same_parent_dir)
        parent_dir_level = self.widget_setting_match.get_match_parent_folder_level()  # 父目录层级
        self.thread_compare_comic.set_parent_dir_level(parent_dir_level)

        is_enhance_algorithm = self.widget_setting_algorithm.get_is_enhance_algorithm()  # 是否使用增强算法
        self.thread_compare_comic.set_is_enhance_algorithm(is_enhance_algorithm)
        enhance_algorithm = self.widget_setting_algorithm.get_enhance_algorithm()  # 增强hash算法类型
        self.thread_compare_comic.set_enhance_algorithm(enhance_algorithm)

    def _set_refresh_comic_db_setting(self):
        """设置子线程-刷新漫画信息数据库"""
        self.thread_refresh_comic_db.initialize()
        thread_count = self.widget_setting_match.get_thread_count()  # 线程数
        self.thread_refresh_comic_db.set_max_workers(thread_count)

    def _update_cache_info(self):
        """更新缓存统计信息"""
        comic_count_info = self.model.get_comic_db_count_info()
        image_count_info = self.model.get_image_db_count_info()
        preview_image_info = self.model.get_preview_image_count_info()

        self.widget_cache_manager.set_comic_cache_count_info(comic_count_info)
        self.widget_cache_manager.set_image_cache_count_info(image_count_info)
        self.widget_cache_manager.set_preview_cache_count_info(preview_image_info)

    def _save_size(self):
        """保存窗口大小"""
        width = self.viewer.width()
        height = self.viewer.height()
        self.model.set_window_size_db(width, height)

    def _set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        if is_enable:
            self.widget_exec.set_button_state_end()
        else:
            self.widget_exec.set_button_state_start()
        self.widget_setting_algorithm.set_options_state(is_enable)
        self.widget_setting_match.set_options_state(is_enable)
        self.widget_setting_comic.set_options_state(is_enable)
        self.widget_cache_manager.set_options_state(is_enable)

    def _init_viewer(self):
        """设置viewer"""
        self.viewer.add_viewer_exec(self.widget_exec.viewer)
        self.viewer.add_viewer_setting_1(self.widget_setting_algorithm.viewer)
        self.viewer.add_viewer_setting_2(self.widget_setting_match.viewer)
        self.viewer.add_viewer_setting_3(self.widget_setting_comic.viewer)
        self.viewer.add_viewer_search_list(self.widget_search_list.viewer)
        self.viewer.add_viewer_runtime_info(self.widget_runtime_info.viewer)
        self.viewer.add_viewer_result_filter(self.widget_similar_result_filter.viewer)
        self.viewer.add_viewer_result_preview(self.similar_result_preview.viewer)
        self.viewer.add_viewer_cache_manager(self.widget_cache_manager.viewer)

        # 读取配置文件中的窗口尺寸
        width, height = self.model.get_window_size_db()
        self.viewer.resize(width, height)

    def _bind_signal(self):
        """绑定信号"""
        self.viewer.Resized.connect(self._save_size)
        self._bind_exec_signal()
        self.SignalRuntimeInfo.connect(self.update_runtime_info_textline)
        self.presenter_match_result_cache.Restore.connect(self.load_last_result)
        self._bind_similar_result_filter_signal()
        self._bind_cache_manager_signal()

        self.assembler_similar_result_preview.UpdateComicInfo.connect(
            self.thread_save_comic.save_comic_info_without_infotips)
        self.assembler_similar_result_preview.RenameComic.connect(self.on_comic_renamed)
        self.widget_search_list.JumpToRunningInfoPage.connect(self.viewer.turn_page_running_info)

    def on_comic_renamed(self, old_comic_info: ComicInfoBase, new_comic_info: ComicInfoBase):
        """重命名漫画后删除数据库中旧路径的记录"""
        old_path = os.path.normpath(old_comic_info.filepath)
        new_path = os.path.normpath(new_comic_info.filepath)
        if old_path != new_path:
            self.model.get_comic_db().delete(old_path)

    def _bind_exec_signal(self):
        """绑定功能区信号"""
        self.widget_exec.Start.connect(self.start)
        self.widget_exec.Stop.connect(self.stop)
        self.widget_exec.LoadLastResult.connect(self.open_dialog_match_result_cache)
        self.widget_exec.OpenAbout.connect(self.open_about)

    def _bind_similar_result_filter_signal(self):
        """绑定相似结果筛选器信号"""
        self.widget_similar_result_filter.ReconfirmDelete.connect(
            self.assembler_similar_result_preview.set_is_reconfirm_before_delete)
        self.widget_similar_result_filter.RefreshResult.connect(self.assembler_similar_result_preview.reload)
        self.widget_similar_result_filter.HideCompleteGroup.connect(
            self.assembler_similar_result_preview.hide_complete_group)
        self.widget_similar_result_filter.FilterSameItems.connect(
            self.assembler_similar_result_preview.show_same_item_in_group)
        self.widget_similar_result_filter.FilterSameFilesizeItems.connect(
            self.assembler_similar_result_preview.show_same_filesize_item_in_group)
        self.widget_similar_result_filter.FilterExcludeDiffPages.connect(
            self.assembler_similar_result_preview.show_similar_pages_item_in_group)
        self.widget_similar_result_filter.ChangeSortKeyInGroup.connect(self.order_similar_result_in_group)
        self.widget_similar_result_filter.ChangeSortDirectionInGroup.connect(self.order_similar_result_in_group)
        self.widget_similar_result_filter.ChangeSortKeyBetweenGroup.connect(self.order_similar_result_between_group)
        self.widget_similar_result_filter.ChangeSortDirectionBetweenGroup.connect(
            self.order_similar_result_between_group)

    def _bind_cache_manager_signal(self):
        """绑定缓存管理器信号"""
        self.widget_cache_manager.CacheRefresh.connect(self.refresh_cache)
        self.widget_cache_manager.CacheDeleteUseless.connect(self.delete_useless_cache)
        self.widget_cache_manager.CacheMatch.connect(self.match_cache_data_self)
        self.widget_cache_manager.CacheClear.connect(self.clear_cache)

    def _bind_thread_progress_signal(self, thread):
        """绑定子线程的进度和运行信息信号"""
        thread.SignalIndex.connect(self.update_runtime_info_index)
        thread.SignalInfo.connect(self.update_runtime_info_title)
        thread.SignalRate.connect(self.update_runtime_info_rate)
        thread.SignalRuntimeInfo.connect(self.update_runtime_info_textline)

    def _bind_thread_signal(self):
        """绑定子线程信号"""
        self._bind_thread_progress_signal(self.thread_search_comic)
        self.thread_search_comic.SignalFinished.connect(self.thread_search_comic_finished)

        self._bind_thread_progress_signal(self.thread_analyse_comic_info)
        self.thread_analyse_comic_info.SignalFinished.connect(self.thread_analyse_comic_info_finished)

        self._bind_thread_progress_signal(self.thread_analyse_image_info)
        self.thread_analyse_image_info.SignalFinished.connect(self.thread_analyse_image_info_finished)

        self._bind_thread_progress_signal(self.thread_compare_comic)
        self.thread_compare_comic.SignalFinished.connect(self.thread_compare_comic_finished)

        self._bind_thread_progress_signal(self.thread_save_comic)
        self.thread_save_comic.SignalFinished.connect(self.thread_save_comic_info_finished)

        self._bind_thread_progress_signal(self.thread_save_image)
        self.thread_save_image.SignalFinished.connect(self.thread_save_image_info_finished)

        self._bind_thread_progress_signal(self.thread_refresh_comic_db)
        self.thread_refresh_comic_db.SignalFinished.connect(self.thread_refresh_comic_db_finished)
