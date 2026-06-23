class AtomicOp:

    def __init__(self, op_name: str, async_op: bool = False):
        """
        An atomic instruction, no judgment, emits an event after execution.
        :param op_name: instruction name
        :param async_op: whether it is an asynchronous operation.
        """
        self.op_name: str = op_name
        self.async_op: bool = async_op

    def execute(self):
        """
        Execute command, raise state event if necessary
        """
        pass

    def dispose(self) -> None:
        """
        Dispose: remove event listeners.
        :return:
        """
        pass

    def stop(self) -> None:
        """
        Stop running
        """
        pass
