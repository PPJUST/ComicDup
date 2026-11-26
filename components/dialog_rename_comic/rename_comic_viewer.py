import os.path
from functools import partial

import lzytools.file
from DoujinTools import DoujinshiName
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication, QDialog

from components.dialog_rename_comic.res.ui_rename_comic import Ui_Dialog


class RenameComicViewer(QDialog):
    """重命名漫画对话框的界面组件。"""

    Rename = Signal(str, name='重命名后的新路径')

    # 字段配置：文本框名称、添加按钮名称、字段文本、DoujinshiName 中的属性名
    FIELD_CONFIG = [
        {'edit': 'lineEdit_circle', 'button': 'toolButton_add_circle',
         'name': '社团名称', 'source': 'circle_names'},
        {'edit': 'lineEdit_artist', 'button': 'toolButton_add_artist',
         'name': '作者名', 'source': 'artist_names'},
        {'edit': 'lineEdit_title', 'button': 'toolButton_add_title',
         'name': '标题', 'source': 'title'},
        {'edit': 'lineEdit_convention', 'button': 'toolButton_add_convention',
         'name': '即卖会名称', 'source': 'convention_name'},
        {'edit': 'lineEdit_parody', 'button': 'toolButton_add_parody',
         'name': '原作名', 'source': 'parody_names'},
        {'edit': 'lineEdit_language', 'button': 'toolButton_add_language',
         'name': '语言', 'source': 'language'},
        {'edit': 'lineEdit_translator', 'button': 'toolButton_add_translator',
         'name': '译者', 'source': 'translators'},
        {'edit': 'lineEdit_special_indicator', 'button': 'toolButton_add_special_indicator',
         'name': '特别标示', 'source': 'special_indicators'},
    ]

    RENAME_PATTERNS = [
        r"(即卖会名称) [社团名称 (作者名)] 标题 (原作名) [语言] [译者] [特别标示]",
        r"[社团名称 (作者名)] 标题 (原作名) (即卖会名称) [语言] [译者] [特别标示]",
        r"[社团名称 (作者名)] 标题 (即卖会名称) [语言] [译者] [特别标示]",
        r"[社团名称 (作者名)] 标题 [语言] [译者] [特别标示]",
        r"[社团名称 (作者名)] 标题 [特别标示]",
        r"[社团名称 (作者名)] 标题",
    ]

    FIELD_PATTERN_REPLACEMENTS = [
        ('即卖会名称', '(即卖会名称)'),
        ('原作名', '(原作名)'),
        ('语言', '[语言]'),
        ('译者', '[译者]'),
        ('特别标示', '[特别标示]'),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)

        self.comic_path = None  # 对应的漫画路径
        self.doujin_class = None  # 对应的漫画标题类
        self._field_pattern = []  # 手工选择的字段模板

        self._add_patterns()
        self._init_field_widgets()
        self._connect_signals()
        self._model_pattern_state()
        self._model_field_state()
        self.ui.pushButton_rename.setEnabled(False)

    def set_comic_path(self, comic_path: str):
        """设置对应的漫画路径。"""
        self.comic_path = comic_path
        self._update_field()

    def rename_comic(self):
        """重命名漫画。"""
        filetitle = self.ui.lineEdit_new_filename.text().strip()
        dirpath = os.path.dirname(self.comic_path)
        extension = self._get_extension()

        suffix = ''
        if self._has_auto_suffix():
            suffix = self.ui.lineEdit_suffix.text()

        no_dup_name = lzytools.file.create_nodup_filename_custom_suffix(
            filetitle=filetitle,
            check_dirpath=dirpath,
            add_suffix=suffix,
            filename_extension=extension,
        )
        new_path = os.path.normpath(os.path.join(dirpath, no_dup_name))
        os.rename(self.comic_path, new_path)
        self.Rename.emit(new_path)
        self.close()

    def _init_field_widgets(self):
        """将字段文本框设置为只读。"""
        for field in self.FIELD_CONFIG:
            edit = getattr(self.ui, field['edit'])
            edit.setReadOnly(True)

    def _connect_signals(self):
        """绑定界面信号。"""
        self.ui.checkBox_rename_pattern.clicked.connect(self._set_mode_pattern)
        self.ui.checkBox_rename_pattern.stateChanged.connect(self._model_pattern_state)
        self.ui.checkBox_choose_field.clicked.connect(self._set_mode_field)
        self.ui.checkBox_choose_field.stateChanged.connect(self._model_field_state)

        self.ui.lineEdit_new_filename.textChanged.connect(self._enable_rename_button)
        self.ui.checkBox_auto_dup_name.stateChanged.connect(self._enable_rename_button)
        self.ui.lineEdit_suffix.textChanged.connect(self._enable_rename_button)
        self.ui.comboBox_rename_pattern.currentTextChanged.connect(self._set_mode_pattern)

        for field in self.FIELD_CONFIG:
            button = getattr(self.ui, field['button'])
            callback = partial(self._toggle_field_pattern, field['button'], field['name'])
            button.clicked.connect(callback)

        self.ui.pushButton_rename.clicked.connect(self.rename_comic)
        self.ui.pushButton_quit.clicked.connect(self.close)

    def _add_patterns(self):
        """载入预设的命名模板。"""
        self.ui.comboBox_rename_pattern.addItems(self.RENAME_PATTERNS)

    def _get_extension(self):
        """获取漫画文件的扩展名，目录没有扩展名。"""
        if os.path.isfile(self.comic_path):
            return os.path.splitext(self.comic_path)[1]
        return ''

    def _has_auto_suffix(self):
        """判断是否启用自动添加后缀。"""
        if not self.ui.checkBox_auto_dup_name.isChecked():
            return False
        return bool(self.ui.lineEdit_suffix.text().strip())

    def _update_field(self):
        """更新字段文本。"""
        if os.path.isfile(self.comic_path):
            filetitle = os.path.splitext(os.path.basename(self.comic_path))[0]
        elif os.path.isdir(self.comic_path):
            filetitle = os.path.basename(self.comic_path)
        else:
            return

        self.ui.lineEdit_original_filename.setText(filetitle)
        self.doujin_class = DoujinshiName(filetitle)

        for field in self.FIELD_CONFIG:
            field_class = getattr(self.doujin_class, field['source'])
            values = field_class.get_processed_value()
            edit = getattr(self.ui, field['edit'])
            edit.setText(" | ".join(values))

    def _enable_rename_button(self):
        """根据新旧文件名和后缀设置重命名按钮状态。"""
        if not self.comic_path or not os.path.exists(self.comic_path):
            self.ui.pushButton_rename.setEnabled(False)
            self.ui.lineEdit_original_filename.setStyleSheet("color: red;")
            self._set_tips('文件已不存在，请检查本地文件')
            return

        old_name = self.ui.lineEdit_original_filename.text().strip().lower()
        new_name = self.ui.lineEdit_new_filename.text().strip().lower()
        if not new_name or old_name == new_name:
            self.ui.pushButton_rename.setEnabled(False)
            self._set_tips('新旧文件名一致，不需要重命名')
            return

        self.ui.pushButton_rename.setEnabled(True)
        dirpath = os.path.dirname(self.comic_path)
        guess_new_path = os.path.join(dirpath, new_name + self._get_extension())
        if not os.path.exists(guess_new_path):
            self.ui.lineEdit_new_filename.setStyleSheet("color: black;")
            self._set_tips('')
            return

        if self._has_auto_suffix():
            self.ui.lineEdit_new_filename.setStyleSheet("color: black;")
            self._set_tips('新文件名已存在，但重命名时会自动添加后缀')
        else:
            self.ui.lineEdit_new_filename.setStyleSheet("color: red;")
            self._set_tips('新文件名已存在，请重新命名或者添加后缀')
            self.ui.pushButton_rename.setEnabled(False)

    def _set_mode_pattern(self):
        """设置互斥模式选择-模板模式。"""
        if not self.ui.checkBox_rename_pattern.isChecked():
            return

        self.ui.checkBox_choose_field.setChecked(False)
        if self.doujin_class is None:
            return

        pattern = self.ui.comboBox_rename_pattern.currentText()
        new_name = self.doujin_class.get_normalized_name(pattern)
        self.ui.lineEdit_new_filename.setText(new_name)

    def _set_mode_field(self):
        """设置互斥模式选择-字段模式。"""
        if self.ui.checkBox_choose_field.isChecked():
            self.ui.checkBox_rename_pattern.setChecked(False)
            self.ui.lineEdit_new_filename.setText('')

    def _model_pattern_state(self):
        """模板模式UI状态设置。"""
        enabled = self.ui.checkBox_rename_pattern.isChecked()
        self.ui.comboBox_rename_pattern.setEnabled(enabled)

    def _model_field_state(self):
        """字段模式UI状态设置。"""
        enabled = self.ui.checkBox_choose_field.isChecked()
        for field in self.FIELD_CONFIG:
            edit = getattr(self.ui, field['edit'])
            button = getattr(self.ui, field['button'])
            edit.setEnabled(enabled)
            button.setEnabled(enabled)

    def _set_tips(self, tips: str):
        """设置提示文本。"""
        self.ui.label_tips.setText(tips)

    def _set_field_pattern(self, mode: str, field: str):
        """按已选字段生成命名模板和新文件名。"""
        if mode == 'add':
            self._field_pattern.append(field)
        elif mode == 'del':
            self._field_pattern.remove(field)

        pattern = " ".join(self._field_pattern)
        for old_text, new_text in self.FIELD_PATTERN_REPLACEMENTS:
            pattern = pattern.replace(old_text, new_text)

        if '社团名称 作者名' in pattern:
            pattern = pattern.replace('社团名称 作者名', '[社团名称 (作者名)]')
        else:
            pattern = pattern.replace('社团名称', '[社团名称]')
            pattern = pattern.replace('作者名', '[作者名]')

        if self.doujin_class is None:
            return

        new_name = self.doujin_class.get_normalized_name(pattern)
        self.ui.lineEdit_new_filename.setText(new_name)
        self.ui.label_field_pattern.setText(pattern)

    def _toggle_field_pattern(self, button_name: str, field_name: str):
        """切换某个字段是否加入命名模板。"""
        button = getattr(self.ui, button_name)
        if button.text() == '＋':
            button.setText('－')
            mode = 'add'
        else:
            button.setText('＋')
            mode = 'del'

        self._set_field_pattern(mode=mode, field=field_name)


if __name__ == "__main__":
    app_ = QApplication()
    program_ui = RenameComicViewer()
    program_ui.show()
    app_.exec()
