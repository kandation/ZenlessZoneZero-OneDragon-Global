import json
import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Bark(PushChannel):

    def __init__(self):
        config_schema = [
            PushChannelConfigField(
                var_suffix="PUSH",
                title=gt(Lng.UI_K_020005E248),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Enter Bark push address or Key'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="DEVICE_KEY",
                title=gt(Lng.UI_K_42861CE8C8),
                icon="PHONE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Please enter the device code')
            ),
            PushChannelConfigField(
                var_suffix="ARCHIVE",
                title=gt(Lng.UI_K_FDC5810A64),
                icon="FOLDER",
                field_type=FieldTypeEnum.COMBO,
                options=["", "1", "0"],
                default="0"
            ),
            PushChannelConfigField(
                var_suffix="GROUP",
                title=gt(Lng.UI_K_40AF36CDCE),
                icon="PEOPLE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Please enter the push group')
            ),
            PushChannelConfigField(
                var_suffix="SOUND",
                title=gt(Lng.UI_K_F1194D6206),
                icon="HEADPHONE",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Please enter the ringtone name')
            ),
            PushChannelConfigField(
                var_suffix="ICON",
                title=gt(Lng.UI_K_17B2F68591),
                icon="PHOTO",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Please enter the icon URL')
            ),
            PushChannelConfigField(
                var_suffix="LEVEL",
                title=gt(Lng.UI_K_52D2671D5E),
                icon="DATE_TIME",
                field_type=FieldTypeEnum.COMBO,
                options=["", "critical", "active", "timeSensitive", "passive"],
                default="active"
            ),
            PushChannelConfigField(
                var_suffix="URL",
                title=gt(Lng.UI_K_36F8D5215A),
                icon="LINK",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Please enter the push redirect URL')
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='BARK',
            channel_name='Bark',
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
        Push message to Bark

        Args:
            config: Configuration dictionary containing various Bark configuration items
            title: Message title
            content: Message content
            image: Image data (Bark does not support image push yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            bark_push = config.get('PUSH', '')

            if len(bark_push) == 0:
                return False, "PUSH 不能为空"

            # URLKey
            if bark_push.startswith("http"):
                url = bark_push
            else:
                url = f'https://api.day.app/{bark_push}'

            # See code.
            data = {
                "title": title,
                "body": content,
            }

            # See code.
            archive = config.get('ARCHIVE')
            if archive:
                data["isArchive"] = archive

            group = config.get('GROUP')
            if group:
                data["group"] = group

            sound = config.get('SOUND')
            if sound:
                data["sound"] = sound

            icon = config.get('ICON')
            if icon:
                data["icon"] = icon

            level = config.get('LEVEL')
            if level:
                data["level"] = level

            url_param = config.get('URL')
            if url_param:
                data["url"] = url_param

            # See code.
            headers = {"Content-Type": "application/json;charset=utf-8"}
            response = requests.post(
                url=url,
                data=json.dumps(data),
                headers=headers,
                timeout=15
            ).json()

            if response.get("code") == 200:
                return True, "推送成功"
            else:
                return False, f"Bark推送失败: {response.get('message', '未知错误')}"

        except Exception as e:
            return False, f"Bark推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Bark configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation result and error message
        """
        bark_push = config.get('PUSH', '')

        if len(bark_push) == 0:
            return False, "PUSH 不能为空"

        return True, "配置验证通过"
