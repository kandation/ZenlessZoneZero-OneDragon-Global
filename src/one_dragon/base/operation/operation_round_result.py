from enum import Enum
from typing import Any

from one_dragon.i18n import Lng


class OperationRoundResultEnum(Enum):
    RETRY = 0  # See code.
    SUCCESS = 1  # See code.
    WAIT = 2  # See code.
    FAIL = -1  # See code.


class OperationRoundResult:

    def __init__(self, result: OperationRoundResultEnum, status: str | None = None, data: Any = None):
        """
        :param result: 
        :param status:
        """
        self.result: OperationRoundResultEnum = result
        """单轮执行结果 - 框架固定"""
        self.status: str | None = status
        """结果状态 - 每个指令独特"""
        self.data: Any = data
        """返回数据"""

    @property
    def is_success(self) -> bool:
        return self.result == OperationRoundResultEnum.SUCCESS

    @property
    def is_fail(self) -> bool:
        return self.result == OperationRoundResultEnum.FAIL

    @property
    def status_display(self) -> str:
        if self.result == OperationRoundResultEnum.SUCCESS:
            return Lng.OP_SUCCESS
        elif self.result == OperationRoundResultEnum.RETRY:
            return 'Retry'
        elif self.result == OperationRoundResultEnum.WAIT:
            return 'Wait'
        elif self.result == OperationRoundResultEnum.FAIL:
            return Lng.OP_K_ACD5CB847A
        else:
            return Lng.OP_K_1622DC9B6B
