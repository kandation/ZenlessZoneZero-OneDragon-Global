from typing import Optional, List


class StateRecord:

    def __init__(self, state_name: str,
                 trigger_time: float = 0,
                 value: Optional[int] = None,
                 value_to_add: Optional[int] = None,
                 trigger_time_add: Optional[float] = None,
                 is_clear: bool = False,):
        """
        Single state record
        """
        self.state_name: str = state_name
        self.is_clear: bool = is_clear  # See code.
        self.trigger_time: float = trigger_time
        self.trigger_time_add: float = trigger_time_add  # See code.
        self.value: int = value
        self.value_add: int = value_to_add

    def __str__(self):
        return f"StateRecord(state_name='{self.state_name}', trigger_time={self.trigger_time:.2f}, value={self.value}, value_add={self.value_add})"


class StateRecorder:

    def __init__(self, state_name: str, mutex_list: Optional[List[str]] = None):
        self.state_name: str = state_name
        self.mutex_list: List[str] = mutex_list  # See code.

        self.last_record_time: float = -1  # -1 0
        self.last_value: Optional[int] = None  # See code.

    def update_state_record(self, record: StateRecord) -> None:
        """
        :param record:
        :return:
        """
        # See code.
        if record.trigger_time_add is None or record.trigger_time_add == 0:
            self.last_record_time = record.trigger_time
        else:
            if self.last_record_time != -1:  # See code.
                self.last_record_time -= record.trigger_time_add

        if self.last_value is None:
            self.last_value = 0

        if record.value is not None:
            self.last_value = record.value

        if record.value_add is not None:
            self.last_value += record.value_add

    def clear_state_record(self) -> None:
        """
        Clear when a mutually exclusive event occurs
        """
        if self.last_record_time == -1:
            # See code.
            return
        self.last_record_time = 0
        self.last_value = None

    def reset_to_initial(self) -> None:
        """
        Reset state to initial value, i.e., state that has never been triggered
        """
        self.last_record_time = -1
        self.last_value = None

    def dispose(self) -> None:
        """
        On dispose, unbind events
        :return:
        """
        self.state_name = None
        self.mutex_list = None
        self.last_value = None
        self.last_value = None
