from PySide6.QtWidgets import QApplication

from components.widget_assembler_comics_preview.widget_comic_preview import ComicPreviewPresenter, ComicPreviewViewer
from components.widget_assembler_comics_preview.widget_comic_preview.comic_preview_model import ComicPreviewModel


def main():
    """手动查看单漫画预览界面"""
    app = QApplication([])
    viewer = ComicPreviewViewer()
    model = ComicPreviewModel()
    presenter = ComicPreviewPresenter(viewer, model)

    viewer.show()
    app.exec()


if __name__ == '__main__':
    main()
