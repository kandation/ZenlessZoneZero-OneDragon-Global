from enum import Enum

from one_dragon.base.config.config_item import ConfigItem
from one_dragon.base.config.yaml_config import YamlConfig
from one_dragon.base.push.push_channel_config import PushChannelConfigField
from one_dragon.utils.i18_utils import gt


class PushProxy(Enum):

    NONE = ConfigItem(label=gt('Disabled'), value="NONE", desc="不使用代理发送")
    PERSONAL = ConfigItem(label=gt('Personal Proxy'), value="PERSONAL", desc="沿用脚本环境的个人代理发送")


class PushConfig(YamlConfig):

    def __init__(self):
        YamlConfig.__init__(self, 'push')

    @property
    def send_image(self) -> bool:
        """Whether to send images"""
        return self.get('send_image', True)

    @send_image.setter
    def send_image(self, new_value: bool) -> None:
        self.update('send_image', new_value)

    @property
    def proxy(self) -> str:
        return self.get('proxy', PushProxy.NONE.value.value)

    @proxy.setter
    def proxy(self, new_value: str) -> None:
        self.update('proxy', new_value)

    def generate_channel_fields(self, channel_config_schemas: dict[str, list[PushChannelConfigField]]) -> None:
        """
        Args:
            channel_config_schemas:
        """
        # See code.
        for channel_id, field_list in channel_config_schemas.items():
            # See code.
            for field in field_list:
                var_suffix = field.var_suffix
                prop_name = self.get_channel_config_key(channel_id, var_suffix)

                # gettersetter，prop_namedefault
                def create_getter(name: str, default_value):
                    def getter(self) -> str:
                        return self.get(name, default_value)

                    return getter

                def create_setter(name: str):
                    def setter(self, new_value: str) -> None:
                        self.update(name, new_value)

                    return setter

                # property
                prop = property(
                    create_getter(prop_name, field.default),
                    create_setter(prop_name)
                )
                setattr(PushConfig, prop_name, prop)

    def get_channel_config_value(
        self,
        channel_id: str,
        field_name: str,
        default_value: str = ''
    ) -> str:
        """
        Args:
            channel_id: ID
            field_name: 
            default_value: 

        Returns:
        """
        key = self.get_channel_config_key(channel_id, field_name)
        return self.get(key, default_value)

    def update_channel_config_value(
        self,
        channel_id: str,
        field_name: str,
        new_value: str
    ) -> None:
        """
        Args:
            channel_id: ID
            field_name: 
            new_value:
        """
        key = self.get_channel_config_key(channel_id, field_name)
        self.update(key, new_value)

    def get_channel_config_key(self, channel_id: str, field_name: str) -> str:
        """
        key

        Args:
            channel_id: ID
            field_name: 

        Returns:
            key
        """
        return f'{channel_id.lower()}_{field_name.lower()}'
