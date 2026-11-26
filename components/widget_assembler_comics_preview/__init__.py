# 预览相似组内漫画控件的组装器，用于整合各个子部件
# 单个漫画预览控件显示在漫画组预览器内
# 控件的添加在模块内部实现，assembler 仅提供访问接口
from .assembler import AssemblerDialogComicsPreview


def get_assembler() -> AssemblerDialogComicsPreview:
    """创建漫画预览 Dialog"""
    return AssemblerDialogComicsPreview()
