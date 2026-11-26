import natsort
from PySide6.QtCore import QObject, Signal

from components.widget_search_list.search_list_model import SearchListModel
from components.widget_search_list.search_list_viewer import SearchListViewer


class SearchListPresenter(QObject):
    """搜索列表模块的桥梁组件"""
    JumpToRunningInfoPage = Signal(name="跳转至运行信息页")

    def __init__(self, viewer: SearchListViewer, model: SearchListModel):
        super().__init__()
        self.viewer = viewer
        self.model = model

        # 初始化
        self._load_paths_from_config()

        # 绑定信号
        self.viewer.DropFiles.connect(self.drop_files)
        self.viewer.PathsChanged.connect(self.save_paths_to_config)
        self.viewer.JumpToRunningInfoPage.connect(self.JumpToRunningInfoPage.emit)

    def get_paths(self):
        """获取所有文件路径，去重后按自然顺序排序"""
        paths = self.viewer.get_paths()
        unique_paths = []
        for path in paths:
            if path not in unique_paths:
                unique_paths.append(path)
        return natsort.os_sorted(unique_paths)

    def drop_files(self, files: list):
        """拖入文件"""
        if isinstance(files, str):
            files = [files]
        self.viewer.add_rows(files)

    def save_paths_to_config(self):
        """保存文件路径到配置文件"""
        self.model.write_paths_to_config(self.get_paths())

    def _load_paths_from_config(self):
        """加载配置文件中的路径"""
        paths = self.model.read_paths_from_config()
        self.viewer.add_rows(paths)
