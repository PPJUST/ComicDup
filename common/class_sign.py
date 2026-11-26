# 操作状态相关的类


class SignStatus:
    """操作状态标识

    每个嵌套类表示一种操作状态，text 是界面显示的文本。
    """

    class Pending:
        """待处理"""
        text = 'Pending'

    class Completed:
        """已完成全部处理"""
        text = 'Completed'

    class Partial:
        """已部分处理"""
        text = 'Partial'


TYPE_SIGN_STATUS = (
    SignStatus.Pending,
    SignStatus.Completed,
    SignStatus.Partial,
)
