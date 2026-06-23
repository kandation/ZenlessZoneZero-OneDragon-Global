from typing import Any


class OperationDef:

    def __init__(
        self,
        data: dict[str, Any]
    ):
        self.original_data: dict[str, Any] = data
        self.op_name: str | None = data.get("op_name")  # See code.

        self.data: list[str] | None = data.get("data")  # TODO
        self.operation_template: str | None = data.get("operation_template")  # See code.

        # See code.
        self.pre_delay: float = data.get("pre_delay", 0)  # See code.
        self.post_delay: float = data.get("post_delay", 0)  # See code.

        # See code.
        self.btn_way: str | None = data.get("way")  # See code.
        self.btn_press: float | None = data.get("press")  # ()
        self.btn_repeat_times: int = data.get("repeat", 1)  # See code.

        # See code.
        self.wait_seconds: float = data.get("seconds", 0)  # See code.

        # See code.
        self.state_name: str | None = data.get("state")  # See code.
        self.state_name_list: list[str] | None = data.get("state_list")  # See code.
        self.state_seconds: float = data.get("seconds", 0)  # See code.
        self.state_seconds_add: float = data.get("seconds_add", 0)  # ()
        self.state_value: int | None = data.get("value")  # See code.
        self.state_value_add: int | None = data.get("add")  # state_value

        # TODO
        for k in data.keys():
            if k not in [
                "op_name", "data", "operation_template",
                "pre_delay", "post_delay",
                "way", "press", "repeat",
                "seconds",
                "state", "state_list", "seconds", "seconds_add", "value", "add",
                "agent_name"
            ]:
                raise ValueError(f"未知字段 {k}")
