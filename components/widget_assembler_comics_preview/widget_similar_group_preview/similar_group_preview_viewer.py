import lzytools_Qt
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget

from components.widget_assembler_comics_preview.widget_similar_group_preview.res.icon_base64 import (
    ICON_LEFT_ARROW_1,
    ICON_LEFT_ARROW_3,
    ICON_QUIT,
    ICON_REFRESH,
    ICON_RIGHT_ARROW_1,
    ICON_RIGHT_ARROW_3,
)
from components.widget_assembler_comics_preview.widget_similar_group_preview.res.ui_similar_group_preview import Ui_Form


class SimilarGroupPreviewViewer(QWidget):
    """相似组预览框架模块的界面组件"""

    PreviousPage = Signal(name='上一页')
    PreviousPage2 = Signal(int, name='上一页2')
    NextPage = Signal(name='下一页')
    NextPage2 = Signal(int, name='下一页2')
    Reset = Signal(name='重置页码')
    Quit = Signal(name='退出')
    IsShowSimilar = Signal(bool, name='是否显示图片相似度')
    FullMatchComics = Signal(name='全量对比')

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.ui.spinBox_turn_pages.setMinimum(1)
        self.ui.spinBox_turn_pages.setMaximum(10)
        self.ui.spinBox_turn_pages.setValue(5)

        self._set_icon()
        self._bind_signal()
        self._init_shortcuts()

        self.ui.checkBox_auto_image_diff.setVisible(False)

    def add_widget(self, widget: QWidget):
        """添加一个漫画预览控件"""
        self.ui.horizontalLayout_group.addWidget(widget)

    def remove_widget(self, widget: QWidget):
        """移除一个漫画预览控件"""
        self._remove_widget_from_layout(self.ui.horizontalLayout_group, widget)

    def resize_image_size(self, parent_width: int, parent_height: int):
        """设置所有漫画预览的图片尺寸"""
        header_height = self.ui.pushButton_quit.height()
        image_height = parent_height - header_height
        layout = self.ui.horizontalLayout_group

        for index in range(layout.count()):
            widget = layout.itemAt(index).widget()
            if widget:
                widget.resize_image_size(parent_width, image_height)

    def clear(self):
        """清空所有漫画预览控件"""
        layout = self.ui.horizontalLayout_group
        for index in reversed(range(layout.count())):
            widget = layout.itemAt(index).widget()
            if widget:
                self._remove_widget_from_layout(layout, widget)

    def _remove_widget_from_layout(self, layout, widget: QWidget):
        """从布局中移除并释放控件"""
        layout.removeWidget(widget)
        widget.deleteLater()

    def _init_shortcuts(self):
        """绑定快捷键"""
        shortcuts = (
            (Qt.Key_Left, self.PreviousPage),
            (Qt.Key_Up, self.PreviousPage),
            (Qt.Key_Right, self.NextPage),
            (Qt.Key_Down, self.NextPage),
            (Qt.Key_Space, self.FullMatchComics),
        )
        for key, signal in shortcuts:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(signal.emit)

    def _set_icon(self):
        """设置按钮图标"""
        icon_buttons = (
            (self.ui.toolButton_previous2, ICON_LEFT_ARROW_3),
            (self.ui.toolButton_previous, ICON_LEFT_ARROW_1),
            (self.ui.toolButton_next, ICON_RIGHT_ARROW_1),
            (self.ui.toolButton_next2, ICON_RIGHT_ARROW_3),
            (self.ui.toolButton_reset, ICON_REFRESH),
            (self.ui.pushButton_quit, ICON_QUIT),
        )
        for button, icon in icon_buttons:
            pixmap = lzytools_Qt.convert_base64_image_to_pixmap(icon)
            button.setIcon(pixmap)

    def _emit_previous_pages(self):
        """发送向前多页翻页信号"""
        pages = self.ui.spinBox_turn_pages.value()
        self.PreviousPage2.emit(pages)

    def _emit_next_pages(self):
        """发送向后多页翻页信号"""
        pages = self.ui.spinBox_turn_pages.value()
        self.NextPage2.emit(pages)

    def _bind_signal(self):
        """绑定界面信号"""
        self.ui.toolButton_previous.clicked.connect(self.PreviousPage.emit)
        self.ui.toolButton_previous2.clicked.connect(self._emit_previous_pages)
        self.ui.toolButton_next.clicked.connect(self.NextPage.emit)
        self.ui.toolButton_next2.clicked.connect(self._emit_next_pages)
        self.ui.toolButton_reset.clicked.connect(self.Reset.emit)
        self.ui.pushButton_quit.clicked.connect(self.Quit.emit)
        self.ui.checkBox_auto_calc_similar.stateChanged.connect(self.IsShowSimilar.emit)
        self.ui.pushButton_calc_diff_pages.clicked.connect(self.FullMatchComics.emit)
