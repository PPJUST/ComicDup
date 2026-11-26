# 统计信息相关的自定义类


class CountInfo:
    """信息统计类

    item_count：项目数
    size_count：大小（已格式化好的文本）
    update_time：更新时间
    """

    def __init__(self, item_count: int = 0, size_count: str = '', update_time: str = ''):
        self.item_count = item_count
        self.size_count = size_count
        self.update_time = update_time
