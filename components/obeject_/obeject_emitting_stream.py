# 输出流相关的类
from PySide6.QtCore import QObject, Signal


class ObjectEmittingStream(QObject):
    """将写入的文本通过信号发送出去的输出流。

    打包运行时用于替换 sys.stderr，让 print 输出可以显示在界面上。
    """

    TextWritten = Signal(str, name="输出文本")

    def write(self, text: str) -> None:
        """接收 print 写入的文本，忽略空内容和换行符。"""
        if text.strip():
            self.TextWritten.emit(text)

    def flush(self) -> None:
        """刷新输出流，此处无需处理。"""
        pass
