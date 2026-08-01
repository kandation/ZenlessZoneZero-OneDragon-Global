"""
Discord Bot Push Channel

Provides functions to send text and image messages via Discord bot, supporting private chat push.
"""

import json

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Discord(PushChannel):
    """Implementation class for Discord bot push channel"""

    def __init__(self) -> None:
        """Initialize Discord push channel configuration"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="API_HOST",
                title=gt(Lng.UI_K_98C186F81A),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Discord API URL (default uses official URL)'),
                required=True,
                default='https://discord.com/api/v9',
            ),
            PushChannelConfigField(
                var_suffix="BOT_TOKEN",
                title=gt(Lng.UI_K_7A4BCFD71A),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter Discord bot token'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="USER_ID",
                title=gt(Lng.UI_K_E53376FA06),
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter user ID for private message recipient'),
                required=True
            ),
        ]

        PushChannel.__init__(
            self,
            channel_id='DISCORD',
            channel_name='Discord 机器人',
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
        Push message to Discord bot

        Args:
            config: Configuration dictionary, containing BOT_TOKEN, USER_ID, API_HOST
            title: Message title
            content: Message content
            image: Image data (optional)
            proxy_url: Proxy URL

        Returns:
            tuple[bool, str]: Whether successful, error message
        """
        try:
            bot_token = config.get('BOT_TOKEN', '')
            user_id = config.get('USER_ID', '')
            api_host = config.get('API_HOST', 'https://discord.com/api/v9')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # See code.
            proxies = self.get_proxy(proxy_url)

            headers = {
                "Authorization": f"Bot {bot_token}",
                "User-Agent": "OneDragon"
            }

            # See code.
            create_dm_url = f"{api_host}/users/@me/channels"
            dm_headers = headers.copy()
            dm_headers["Content-Type"] = "application/json"
            dm_payload = json.dumps({"recipient_id": user_id})

            response = requests.post(
                create_dm_url,
                headers=dm_headers,
                data=dm_payload,
                proxies=proxies,
                timeout=15,
            )
            response.raise_for_status()

            channel_data = response.json()
            channel_id = channel_data.get("id")
            if not channel_id:
                return False, "Discord 私聊频道建立失败"

            # See code.
            message_url = f"{api_host}/channels/{channel_id}/messages"
            message_payload = self._build_message_payload(title, content, image is not None)

            files = None
            if image is not None:
                image_data = self.image_to_bytes(image)
                if image_data is not None:
                    image_data.seek(0)
                    files = {'files[0]': ('screenshot.jpg', image_data, 'image/jpeg')}
                    data = {'payload_json': json.dumps(message_payload, ensure_ascii=False)}
                    if "Content-Type" in headers:
                        del headers["Content-Type"]
                else:
                    data = json.dumps(self._build_message_payload(title, content), ensure_ascii=False)
                    headers["Content-Type"] = "application/json"
            else:
                data = json.dumps(message_payload, ensure_ascii=False)
                headers["Content-Type"] = "application/json"

            response = requests.post(message_url, headers=headers, data=data, files=files, timeout=30)
            response.raise_for_status()

            return True, "推送成功"

        except Exception as e:
            log.error(*log_nt('Discord push exception'), exc_info=True)
            return False, f"Discord 推送异常: {str(e)}"

    @staticmethod
    def _build_message_payload(title: str, content: str, with_thumbnail: bool = False) -> dict:
        if not with_thumbnail:
            return {"content": f"{title}\n{content}"}

        return {
            "embeds": [
                {
                    "title": title,
                    "description": content,
                    "thumbnail": {"url": "attachment://screenshot.jpg"},
                }
            ],
        }

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Discord configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Whether validation passed, error message
        """
        bot_token = config.get('BOT_TOKEN', '')
        user_id = config.get('USER_ID', '')

        if len(bot_token) == 0:
            return False, "机器人 Token 不能为空"

        if len(user_id) == 0:
            return False, "用户 ID 不能为空"

        return True, "配置验证通过"
