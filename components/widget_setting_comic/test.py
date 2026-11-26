from PySide6.QtWidgets import QApplication

from components.widget_setting_comic.setting_comic_model import SettingComicModel
from components.widget_setting_comic.setting_comic_presenter import SettingComicPresenter
from components.widget_setting_comic.setting_comic_viewer import SettingComicViewer

app_ = QApplication()
viewer = SettingComicViewer()
model = SettingComicModel()
presenter = SettingComicPresenter(viewer, model)
viewer.show()
app_.exec()
