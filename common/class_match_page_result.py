# 漫画页面全量匹配的结果的类


class _MatchResultBase:
    """匹配结果基类，集中定义所有匹配结果共有的字段。"""

    text = ''

    def __init__(self):
        # 使用实例属性，避免多个结果对象共用同一个列表
        self.wrong_pages_comic_1 = []
        self.wrong_pages_comic_2 = []


class MatchResult:
    """漫画页面全量匹配的结果的类"""

    class OneToOne(_MatchResultBase):
        """完全正确匹配"""
        text = '完全正确匹配'

    class SameCountButWrongPageNumber(_MatchResultBase):
        """全部页面都被匹配，但是页面顺序错误"""
        text = '全部页面都匹配，但页面顺序存在错误'

    class SameCountButWrongPage(_MatchResultBase):
        """有页面未匹配"""
        text = '有页面未匹配'

    class LossPageComic1(_MatchResultBase):
        """漫画1有缺页，即漫画2有多余页"""
        text = '主漫画有缺页，即次漫画有多余页'

    class LossPageComic2(_MatchResultBase):
        """漫画2有缺页，即漫画1有多余页"""
        text = '次漫画有缺页，即主漫画有多余页'

    class Unknown(_MatchResultBase):
        """未知"""
        text = '未知错误'


MatchResults = [
    MatchResult.OneToOne,
    MatchResult.SameCountButWrongPageNumber,
    MatchResult.SameCountButWrongPage,
    MatchResult.LossPageComic1,
    MatchResult.LossPageComic2,
    MatchResult.Unknown,
]
