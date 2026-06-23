from one_dragon.utils.i18_utils import gt
"""
PushMe 推送渠道

提供通过 PushMe 服务发送消息的功能，支持自定义服务地址。
"""

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log


class PushMe(PushChannel):
    """PushMe push channel implementation class"""

    def __init__(self) -> None:
        """Initialize PushMe push channel configuration"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="KEY",
                title="KEY",
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter PushMe key'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="URL",
                title="URL",
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter PushMe URL'),
                required=False
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='PUSHME',
            channel_name='PushMe',
            config_schema=config_schema
        )

    def push(
        self,
        config: dict[str, str],
        title: str,
        content: str,
        image: MatLike | None = None,
        proxy_url: str | None = None,
    ) -> tuple[bool, str]:
        """
        Push message to PushMe

        Args:
            config: Configuration dict, containing KEY, URL
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether success, error message
        """
        try:
            push_key = config.get('KEY', '')
            custom_url = config.get('URL', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # See code.
            data = {
                "push_key": push_key,
                "title": title,
                "content": content,
                "date": config.get('date', ''),
                "type": config.get('type', ''),
            }

            # URL
            url = custom_url if custom_url else "https://push.i-i.me/"

            # See code.
            response = requests.post(url, data=data, timeout=15)

            # See code.
            if response.status_code == 200 and response.text == "success":
                return True, "推送成功"
            else:
                return False, f"推送失败：状态码 {response.status_code}，响应 {response.text}"

        except Exception as e:
            log.error(*log_nt('PushMe push error'), exc_info=True)
            return False, f"PushMe 推送异常：{str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate PushMe configuration

        Args:
            config: Configuration dict

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        push_key = config.get('KEY', '')

        if len(push_key) == 0:
            return False, "KEY 不能为空"

        return True, "配置验证通过"
