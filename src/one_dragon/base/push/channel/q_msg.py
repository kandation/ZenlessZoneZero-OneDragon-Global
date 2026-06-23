"""
Qmsg push channel

Provides the ability to send messages through the Qmsg service, supporting personal messages and group messages.
"""

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class QMsg(PushChannel):
    """Qmsg push channel implementation class"""

    def __init__(self) -> None:
        """Initialize Qmsg push channel configuration"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="KEY",
                title="KEY",
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter Qmsg key'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TYPE",
                title=gt(Lng.UI_K_CD82D2BB25),
                icon="PEOPLE",
                field_type=FieldTypeEnum.COMBO,
                options=["send", "group"],
                default="send",
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='QMSG',
            channel_name='Qmsg 酱',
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
        Push message to Qmsg

        Args:
            config: Configuration dict, containing KEY, TYPE
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether success, error message
        """
        try:
            key = config.get('KEY', '')
            msg_type = config.get('TYPE', 'send')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # URL
            url = f'https://qmsg.zendee.cn/{msg_type}/{key}'

            # ： ----  -，
            message_content = f"{title}\n{content}"
            message_content = message_content.replace("----", "-")
            payload = {"msg": message_content.encode("utf-8")}

            # See code.
            response = requests.post(url=url, params=payload, timeout=15)
            response.raise_for_status()
            response_json = response.json()

            # See code.
            if response_json.get("code") == 0:
                return True, "推送成功"
            else:
                reason = response_json.get("reason", "未知错误")
                return False, f"推送失败：{reason}"

        except Exception as e:
            log.error(*log_nt('Qmsg push error'), exc_info=True)
            return False, f"Qmsg 酱推送异常：{str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Qmsg configuration

        Args:
            config: Configuration dict

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        key = config.get('KEY', '')
        msg_type = config.get('TYPE', '')

        if len(key) == 0:
            return False, "KEY 不能为空"

        if len(msg_type) == 0:
            return False, "通知类型不能为空"

        if msg_type not in ["send", "group"]:
            return False, "通知类型必须是 send 或 group"

        return True, "配置验证通过"
