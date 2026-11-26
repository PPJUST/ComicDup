# 排序相关的类


class OrderKey:
    """排序的键

    每个嵌套类表示一种排序键，text 是界面显示的文本。
    """

    class Filesize:
        """文件大小"""
        text = '文件大小'

    class FileTime:
        """文件时间"""
        text = '文件时间'

    class Pages:
        """页数"""
        text = '页数'

    class _ImagePixel:
        """图片像素（暂不使用）"""
        text = '图片像素'

    class Filename:
        """文件名"""
        text = '文件名'

    class ParentDirpath:
        """父目录"""
        text = '父目录'

    class ComicPoint:
        """漫画质量评分"""
        text = '漫画质量评分'


class OrderDirection:
    """排序方向

    每个嵌套类表示一种排序方向，text 是界面显示的文本。
    """

    class Descending:
        """倒序"""
        text = '倒序'

    class Ascending:
        """正序"""
        text = '正序'


# 组内排序可用的全部排序键
ORDER_KEYS = [
    OrderKey.ComicPoint,
    OrderKey.Filesize,
    OrderKey.Pages,
    OrderKey.Filename,
    OrderKey.FileTime,
    OrderKey.ParentDirpath,
]

# 组间排序等简单场景使用的排序键
ORDER_KEYS_SIMPLE = [
    OrderKey.Filesize,
    OrderKey.Pages,
    OrderKey.Filename,
    OrderKey.ParentDirpath,
]

# 根据上述排序键生成界面显示文本
ORDER_KEYS_TEXT = [key.text for key in ORDER_KEYS]
ORDER_KEYS_TEXT_SIMPLE = [key.text for key in ORDER_KEYS_SIMPLE]

# 排序方向及对应的界面显示文本
ORDER_DIRECTIONS = [
    OrderDirection.Descending,
    OrderDirection.Ascending,
]
ORDER_DIRECTIONS_TEXT = [direction.text for direction in ORDER_DIRECTIONS]
