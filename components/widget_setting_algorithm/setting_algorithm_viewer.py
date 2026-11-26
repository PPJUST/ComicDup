from PySide6.QtCore import Signal, QEvent
from PySide6.QtWidgets import QWidget, QApplication, QComboBox, QSpinBox

from common.class_config import TEXT_HASH_ALGORITHM, TEXT_HASH_LENGTH, TEXT_ENHANCE_ALGORITHM
from components.widget_setting_algorithm.res.ui_setting_algorithm import Ui_Form


class SettingAlgorithmViewer(QWidget):
    """设置模块（相似算法设置项）的界面组件"""
    ChangeBasicAlgorithm = Signal(str, name="修改基础算法")
    ChangeIsEnhanceAlgorithm = Signal(bool, name="修改是否启用增强算法")
    ChangeEnhanceAlgorithm = Signal(str, name="修改增强算法")
    ChangeHashLength = Signal(int, name="修改Hash长度")
    ChangeSimilarThreshold = Signal(int, name="修改相似度阈值")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self.ui.spinBox_similarity_threshold.setRange(50, 100)
        self.ui.spinBox_similarity_threshold.setSingleStep(5)

        self._load_setting()
        self._bind_signal()
        self._disable_mouse_wheel()
        self._hide_unused_options()

    def set_basic_algorithm(self, algorithm: str):
        """设置基础算法"""
        self.ui.comboBox_basic_algorithm.setCurrentText(algorithm)

    def set_is_enhance_algorithm(self, is_enable: bool):
        """设置是否启用增强算法"""
        self.ui.checkBox_enhance_algorithm.setChecked(is_enable)

    def set_enhance_algorithm(self, algorithm: str):
        """设置增强算法"""
        self.ui.comboBox_enhance_algorithm.setCurrentText(algorithm)

    def set_hash_length(self, length: int):
        """设置Hash长度"""
        self.ui.comboBox_hash_length.setCurrentText(str(length))

    def set_similar_threshold(self, threshold: int):
        """设置相似度阈值"""
        self.ui.spinBox_similarity_threshold.setValue(threshold)

    def set_options_state(self, is_enable: bool):
        """设置选项启用/禁用"""
        option_widgets = (
            self.ui.comboBox_basic_algorithm,
            self.ui.checkBox_enhance_algorithm,
            self.ui.comboBox_enhance_algorithm,
            self.ui.spinBox_similarity_threshold,
            self.ui.comboBox_hash_length,
        )
        for widget in option_widgets:
            widget.setEnabled(is_enable)

    def _load_setting(self):
        """加载下拉框的初始选项"""
        self.ui.comboBox_basic_algorithm.addItems(TEXT_HASH_ALGORITHM)
        self.ui.comboBox_enhance_algorithm.addItems(TEXT_ENHANCE_ALGORITHM)
        self.ui.comboBox_hash_length.addItems(TEXT_HASH_LENGTH)

    def _bind_signal(self):
        """绑定控件信号"""
        self.ui.comboBox_basic_algorithm.currentTextChanged.connect(self.ChangeBasicAlgorithm.emit)
        self.ui.checkBox_enhance_algorithm.toggled.connect(self.ChangeIsEnhanceAlgorithm.emit)
        self.ui.comboBox_enhance_algorithm.currentTextChanged.connect(self.ChangeEnhanceAlgorithm.emit)
        self.ui.spinBox_similarity_threshold.valueChanged.connect(self.ChangeSimilarThreshold.emit)
        self.ui.comboBox_hash_length.currentTextChanged.connect(self._on_hash_length_changed)

    def _on_hash_length_changed(self, length_text: str):
        """Hash 长度以文本显示，转换成整数后再发送信号"""
        if not length_text:
            return
        self.ChangeHashLength.emit(int(length_text))

    def _disable_mouse_wheel(self):
        """禁止通过滚轮修改选项"""
        option_widgets = (
            self.ui.comboBox_basic_algorithm,
            self.ui.comboBox_enhance_algorithm,
            self.ui.comboBox_hash_length,
            self.ui.spinBox_similarity_threshold,
        )
        for widget in option_widgets:
            widget.installEventFilter(self)

    def _hide_unused_options(self):
        """隐藏暂不开放的增强算法选项"""
        self.ui.comboBox_enhance_algorithm.setVisible(False)
        self.ui.checkBox_enhance_algorithm.setVisible(False)

    def eventFilter(self, obj, event):
        """拦截下拉框和数值框的滚轮事件"""
        if event.type() == QEvent.Wheel:
            if isinstance(obj, (QComboBox, QSpinBox)):
                return True
        return super().eventFilter(obj, event)


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = SettingAlgorithmViewer()
    program_ui.show()
    app_.exec()
