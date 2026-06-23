"""
WePlus Bot Push Channel

Provides functionality to send messages via WePlus Bot service, with auto template selection.
"""

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class WePlusBot(PushChannel):
    """WePlusBot push channel implementation class"""

    def __init__(self) -> None:
        """Initialize WePlusBot push channel configuration"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="TOKEN",
                title=gt(Lng.UI_USER_TOKEN),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter user token'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="RECEIVER",
                title=gt(Lng.UI_MESSAGE_RECEIVER),
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter message recipient'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="VERSION",
                title=gt(Lng.UI_API_VERSION),
                icon="CLOUD",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Optional'),
                required=False
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='WE_PLUS_BOT',
            channel_name='微加机器人',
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
        Push message to WePlus Bot

        Args:
            config: Configuration dictionary containing TOKEN, RECEIVER, VERSION
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status, error message
        """
        try:
            token = config.get('TOKEN', '')
            receiver = config.get('RECEIVER', '')
            version = config.get('VERSION', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # See code.
            template = "txt"
            if len(content) > 800:
                template = "html"

            # See code.
            data = {
                "token": token,
                "title": title,
                "content": content,
                "template": template,
                "receiver": receiver,
                "version": version,
            }

            # See code.
            url = "https://www.weplusbot.com/send"
            headers = {"Content-Type": "application/json"}
            response = requests.post(url=url, json=data, headers=headers, timeout=15)
            response.raise_for_status()
            response_json = response.json()

            # See code.
            if response_json.get("code") == 200:
                return True, "推送成功"
            else:
                return False, "推送失败"

        except Exception as e:
            log.error(*log_nt('WeiJia robot push anomaly'), exc_info=True)
            return False, f"微加机器人推送异常：{str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate WePlus Bot configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation passed, error message
        """
        token = config.get('TOKEN', '')
        receiver = config.get('RECEIVER', '')

        if len(token) == 0:
            return False, "用户令牌不能为空"

        if len(receiver) == 0:
            return False, "消息接收者不能为空"

        return True, "配置验证通过"
