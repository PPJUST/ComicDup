# 执行模块
from .exec_model import ExecModel
from .exec_presenter import ExecPresenter
from .exec_viewer import ExecViewer


def get_presenter() -> ExecPresenter:
    """获取模块的 Presenter。"""
    viewer = ExecViewer()
    model = ExecModel()
    return ExecPresenter(viewer, model)
