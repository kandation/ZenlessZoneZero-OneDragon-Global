from typing import Optional

from one_dragon.base.config.yaml_operator import YamlOperator
from one_dragon_qt.widgets.setting_card.yaml_config_adapter import YamlConfigAdapter


def get_prop_adapter(
    config: YamlOperator,
    prop: str,
    getter_convert: Optional[str] = None,
    setter_convert: Optional[str] = None,
) -> YamlConfigAdapter:
    """
    Args:
        config: 
        prop: 
        getter_convert: 
        setter_convert: 

    Returns:
    """

    return YamlConfigAdapter(
        config=config,
        field=prop,
        getter_convert=getter_convert,
        setter_convert=setter_convert,
    )
