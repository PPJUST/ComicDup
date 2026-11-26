from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QDialog, QVBoxLayout

from common.class_comic import ComicInfoBase
from common.function_config import CONFIG_FILE, SettingPreviewDialogSize
from components.widget_assembler_comics_preview import widget_similar_group_preview

_DEFAULT_WIDTH = 800
_DEFAULT_HEIGHT = 600
_SAVE_SIZE_DELAY_MS = 1000


class AssemblerDialogComicsPreview(QDialog):
    """漫画预览 Dialog 组装器"""

    ComicDeleted = Signal(object, name='删除漫画对应的漫画信息类')

    def __init__(self):
        super().__init__()
        self.setWindowTitle('漫画预览器')
        self.setModal(True)

        self.presenter = widget_similar_group_preview.get_presenter()
        self.viewer = self.presenter.get_viewer()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.viewer)

        self._init_viewer()
        self._init_timer()
        self._bind_signal()

    def get_presenter(self):
        """获取 presenter"""
        return self.presenter

    def get_viewer(self):
        """获取 viewer"""
        return self.viewer

    def add_comic(self, comic_info: ComicInfoBase):
        """添加漫画"""
        self.presenter.add_comic(comic_info)

    def set_is_reconfirm_before_delete(self, is_reconfirm: bool):
        """设置是否删除前再次确认"""
        self.presenter.set_is_reconfirm_before_delete(is_reconfirm)

    def clear(self):
        """清空结果"""
        self.presenter.clear()

    def resizeEvent(self, event):
        """窗口尺寸变化时同步图片尺寸并延迟保存窗口大小"""
        super().resizeEvent(event)
        self.presenter.resize_image_size(self.width(), self.height())
        self.timer.start()

    def _init_viewer(self):
        """按配置初始化窗口尺寸"""
        config = SettingPreviewDialogSize(CONFIG_FILE)
        width, height = config.read()
        self.viewer.resize(width, height)
        self.resize(width, height)

    def _init_timer(self):
        """初始化延迟保存窗口尺寸的定时器"""
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(_SAVE_SIZE_DELAY_MS)
        self.timer.timeout.connect(self._save_size)

    def _bind_signal(self):
        """绑定子模块的信号"""
        self.presenter.Quit.connect(self.close)
        self.presenter.ComicDeleted.connect(self.ComicDeleted.emit)

    def _save_size(self):
        """保存窗口尺寸，默认尺寸不写入配置"""
        width = self.viewer.width()
        height = self.viewer.height()
        if width == _DEFAULT_WIDTH and height == _DEFAULT_HEIGHT:
            return

        config = SettingPreviewDialogSize(CONFIG_FILE)
        config.set((width, height))
