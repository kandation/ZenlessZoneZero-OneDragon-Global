"""
WebTracking 
 HTTP GET  SLS
"""
from typing import Dict, Any
from urllib.parse import urlencode

import requests

from one_dragon.utils.log_i18n import log_pt
from one_dragon.utils.log_utils import log


class AliyunWebTrackingClient:
    """WebTracking"""

    def __init__(self, endpoint: str):
        self.endpoint = endpoint.strip()
        if not self.endpoint:
            raise ValueError("Aliyun WebTracking endpoint is required")

    def send(self, event_name: str, properties: Dict[str, Any]) -> None:
        """Send event to Alibaba Cloud SLS"""
        try:
            payload = self._build_payload(event_name, properties)
            response = requests.get(self.endpoint, params=payload, timeout=3)
            if response.status_code != 200:
                log.debug(*log_pt('Aliyun WebTracking returned %(p0)s: %(p1)s', response.status_code, response.text))
        except Exception as exc:
            # ，
            log.debug(*log_pt('Failed to send event to Aliyun WebTracking: %(p0)s', exc))

    def _build_payload(self, event_name: str, properties: Dict[str, Any]) -> Dict[str, str]:
        """Flatten properties and convert to string"""
        payload: Dict[str, str] = {}
        payload["event_name"] = event_name

        for key, value in properties.items():
            str_key = str(key)
            str_value = self._value_to_string(value)
            payload[str_key] = str_value

        return payload

    @staticmethod
    def _value_to_string(value: Any) -> str:
        """WebTracking"""
        if value is None:
            return ""
        if isinstance(value, (str, int, float, bool)):
            return str(value)
        try:
            import json
            return json.dumps(value, ensure_ascii=False)
        except Exception:
            return str(value)
