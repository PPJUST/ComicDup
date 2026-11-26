from PySide6.QtWidgets import QApplication

from components.widget_setting_match.setting_match_model import SettingMatchModel
from components.widget_setting_match.setting_match_presenter import SettingMatchPresenter
from components.widget_setting_match.setting_match_viewer import SettingMatchViewer

app_ = QApplication()
viewer = SettingMatchViewer()
model = SettingMatchModel()
presenter = SettingMatchPresenter(viewer, model)
viewer.show()
app_.exec()
