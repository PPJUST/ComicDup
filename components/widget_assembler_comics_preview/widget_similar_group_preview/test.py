from PySide6.QtWidgets import QApplication

from components.widget_assembler_comics_preview.widget_similar_group_preview import SimilarGroupPreviewPresenter
from components.widget_assembler_comics_preview.widget_similar_group_preview.similar_group_preview_model import (
    SimilarGroupPreviewModel,
)
from components.widget_assembler_comics_preview.widget_similar_group_preview.similar_group_preview_viewer import (
    SimilarGroupPreviewViewer,
)


def main():
    """手动查看相似组预览界面"""
    app = QApplication([])
    viewer = SimilarGroupPreviewViewer()
    model = SimilarGroupPreviewModel()
    presenter = SimilarGroupPreviewPresenter(viewer, model)

    viewer.show()
    app.exec()


if __name__ == '__main__':
    main()
