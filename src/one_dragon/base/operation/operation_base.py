from typing import Optional, Any


class OperationResult:

    def __init__(self, success: bool, status: Optional[str] = None, data: Any = None):
        """
        :param success: 
        :param status:
        """
        self.success: bool = success
        """指令执行结果 - 框架固定"""
        self.status: str = status
        """结果状态 - 每个指令独特"""
        self.data: Any = data
        """返回数据"""


class OperationBase:

    def __init__(self):
        """
        A basic instruction framework
        """
        pass

    def execute(self) -> OperationResult:
        """
        Implemented by subclasses to complete the action of this instruction.
        :return:
        """
        return self.op_success()

    @staticmethod
    def op_success(status: str = None, data: Any = None) -> OperationResult:
        """
        :param status: 
        :param data: 
        :return:
        """
        return OperationResult(success=True, status=status, data=data)

    @staticmethod
    def op_fail(status: str = None, data: Any = None) -> OperationResult:
        """
        :param status: 
        :param data: 
        :return:
        """
        return OperationResult(success=False, status=status, data=data)
