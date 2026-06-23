"""
Chronocat push channel

Provides the ability to send QQ personal and group messages via Chronocat, supporting multi-user and multi-group push.
"""

import json
import re
from typing import List

import requests
from cv2.typing import MatLike

from one_dragon.base.push.push_channel import PushChannel
from one_dragon.base.push.push_channel_config import PushChannelConfigField, FieldTypeEnum
from one_dragon.utils.log_i18n import log_nt, log_pt
from one_dragon.utils.log_utils import log
from one_dragon.i18n import Lng
from one_dragon.utils.i18_utils import gt


class Chronocat(PushChannel):
    """Chronocat"""

    def __init__(self) -> None:
        """Chronocat"""
        config_schema = [
            PushChannelConfigField(
                var_suffix="URL",
                title=gt(Lng.UI_K_F562F75C64),
                icon="SEND",
                field_type=FieldTypeEnum.TEXT,
                placeholder="http://127.0.0.1:16530",
                required=True
            ),
            PushChannelConfigField(
                var_suffix="TOKEN",
                title=gt(Lng.UI_K_21017CBA9E),
                icon="VPN",
                field_type=FieldTypeEnum.TEXT,
                placeholder=gt('Fill in the access key generated in CHRONOCAT file'),
                required=True
            ),
            PushChannelConfigField(
                var_suffix="QQ",
                title=gt(Lng.UI_K_D13F3E996D),
                icon="MESSAGE",
                field_type=FieldTypeEnum.TEXT,
                placeholder="user_id=xxx;group_id=yyy;group_id=zzz",
                required=True
            )
        ]

        PushChannel.__init__(
            self,
            channel_id='CHRONOCAT',
            channel_name='Chronocat',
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
        Push message to Chronocat

        Args:
            config: Configuration dictionary containing URL, TOKEN, QQ
            title: Message title
            content: Message content
            image: Image data (not supported yet)
            proxy_url: Proxy address

        Returns:
            tuple[bool, str]: Success status and error message
        """
        try:
            url = config.get('URL', '')
            token = config.get('TOKEN', '')
            qq_config = config.get('QQ', '')

            ok, msg = self.validate_config(config)
            if not ok:
                return False, msg

            # IDID
            user_ids = self._extract_user_ids(qq_config)
            group_ids = self._extract_group_ids(qq_config)

            if not user_ids and not group_ids:
                return False, "未找到有效的用户ID或群ID配置"

            # See code.
            headers = {
                "Content-Type": "application/json",
                "Authorization": f'Bearer {token}',
            }

            api_url = f'{url}/api/message/send'
            message_content = f"{title}\n{content}"
            success_count = 0
            total_count = 0

            # (chatType=1)
            for user_id in user_ids:
                total_count += 1
                data = {
                    "peer": {"chatType": 1, "peerUin": user_id},
                    "elements": [
                        {
                            "elementType": 1,
                            "textElement": {"content": message_content},
                        }
                    ],
                }

                if self._send_message(api_url, headers, data):
                    success_count += 1
                    log.info(*log_pt('Chronocat QQ private message: %(p0)s push succeeded', user_id))
                else:
                    log.error(*log_pt('Chronocat QQ private message: %(p0)s push failed', user_id))

            # (chatType=2)
            for group_id in group_ids:
                total_count += 1
                data = {
                    "peer": {"chatType": 2, "peerUin": group_id},
                    "elements": [
                        {
                            "elementType": 1,
                            "textElement": {"content": message_content},
                        }
                    ],
                }

                if self._send_message(api_url, headers, data):
                    success_count += 1
                    log.info(*log_pt('Chronocat QQ group message: %(p0)s push succeeded', group_id))
                else:
                    log.error(*log_pt('Chronocat QQ group message: %(p0)s push failed', group_id))

            if success_count == 0:
                return False, "所有消息推送失败"
            elif success_count < total_count:
                return True, f"部分推送成功 ({success_count}/{total_count})"
            else:
                return True, "推送成功"

        except Exception as e:
            log.error(*log_nt('Chronocat push exception'), exc_info=True)
            return False, f"Chronocat 推送异常: {str(e)}"

    def validate_config(self, config: dict[str, str]) -> tuple[bool, str]:
        """
        Validate Chronocat configuration

        Args:
            config: Configuration dictionary

        Returns:
            tuple[bool, str]: Validation result and error message
        """
        url = config.get('URL', '')
        token = config.get('TOKEN', '')
        qq_config = config.get('QQ', '')

        if len(url) == 0:
            return False, "服务地址不能为空"

        if len(token) == 0:
            return False, "访问令牌不能为空"

        if len(qq_config) == 0:
            return False, "QQ 配置不能为空"

        # QQ
        user_ids = self._extract_user_ids(qq_config)
        group_ids = self._extract_group_ids(qq_config)

        if not user_ids and not group_ids:
            return False, "QQ 配置格式错误，需要包含 user_id 或 group_id"

        return True, "配置验证通过"

    def _extract_user_ids(self, qq_config: str) -> List[str]:
        """
        QQ  ID

        Args:
            qq_config: QQ 

        Returns:
            List[str]:  ID
        """
        return re.findall(r"user_id=(\d+)", qq_config)

    def _extract_group_ids(self, qq_config: str) -> List[str]:
        """
        QQ  ID

        Args:
            qq_config: QQ 

        Returns:
            List[str]:  ID
        """
        return re.findall(r"group_id=(\d+)", qq_config)

    def _send_message(self, url: str, headers: dict[str, str], data: dict) -> bool:
        """
        Args:
            url: API 
            headers: 
            data: 

        Returns:
            bool:
        """
        try:
            response = requests.post(url, headers=headers, data=json.dumps(data), timeout=15)
            return response.status_code == 200
        except Exception:
            log.error(*log_nt('Chronocat push exception'), exc_info=True)
            return False
