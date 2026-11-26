from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QApplication, QMainWindow

from components.window.res.ui_window import Ui_MainWindow


class WindowViewer(QMainWindow):
    """主窗口的界面组件"""
    Resized = Signal(name='更新窗口尺寸')

    PAGE_SEARCH_LIST = 0
    PAGE_RUNNING_INFO = 1
    PAGE_MATCH_RESULT = 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self._init_timer()
        self._bind_signal()

        # 切换到默认页
        self.turn_page_search_list()

    def _init_timer(self):
        """初始化窗口尺寸延迟保存定时器"""
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.Resized.emit)

    def _bind_signal(self):
        """绑定界面信号"""
        self.ui.pushButton_back_to_search_list.clicked.connect(self.turn_page_search_list)

    def turn_page_search_list(self):
        """翻页到搜索目录页"""
        self.ui.stackedWidget.setCurrentIndex(self.PAGE_SEARCH_LIST)

    def turn_page_running_info(self):
        """翻页到运行信息页"""
        self.ui.stackedWidget.setCurrentIndex(self.PAGE_RUNNING_INFO)

    def turn_page_match_result(self):
        """翻页到结果预览页"""
        self.ui.tabWidget.setCurrentIndex(self.PAGE_MATCH_RESULT)

    def add_viewer_exec(self, widget):
        """添加功能区控件"""
        self.ui.groupBox_exec.layout().addWidget(widget)

    def add_viewer_setting_1(self, widget):
        """添加设置控件"""
        self.ui.verticalLayout_setting_1.addWidget(widget)

    def add_viewer_setting_2(self, widget):
        """添加设置控件"""
        self.ui.verticalLayout_setting_2.addWidget(widget)

    def add_viewer_setting_3(self, widget):
        """添加设置控件"""
        self.ui.verticalLayout_setting_3.addWidget(widget)

    def add_viewer_search_list(self, widget):
        """添加检索路径控件"""
        self.ui.groupBox_search_list.layout().addWidget(widget)

    def add_viewer_runtime_info(self, widget):
        """添加运行信息控件"""
        self.ui.groupBox_runtime_info.layout().addWidget(widget)

    def add_viewer_result_filter(self, widget):
        """添加结果过滤器控件"""
        self.ui.groupBox_result_filter.layout().addWidget(widget)

    def add_viewer_result_preview(self, widget):
        """添加相似结果预览控件"""
        self.ui.groupBox_result_preview.layout().addWidget(widget)

    def add_viewer_cache_manager(self, widget):
        """添加缓存管理器控件"""
        self.ui.groupBox_cache.layout().addWidget(widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.timer.start()


if __name__ == "__main__":
    app_ = QApplication()
    viewer = WindowViewer()
    viewer.show()
    app_.exec()
