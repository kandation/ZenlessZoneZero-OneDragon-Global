"""
Push channel configuration data structure definition

Defines the field configuration and channel configuration data structures for push channels, used to abstract and standardize configuration parameters for different push services.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Optional


class FieldTypeEnum(Enum):
    """Field type enum, defines supported UI component types"""
    TEXT = "text"
    COMBO = "combo"
    KEY_VALUE = "key_value"
    CODE_EDITOR = "code_editor"


@dataclass
class PushChannelConfigField:
    """
    Push channel config field

Represents metadata for a single configuration field in a push channel, including field name, type, validation rules, etc.
    """
    var_suffix: str
    title: str
    icon: str
    field_type: FieldTypeEnum = FieldTypeEnum.TEXT
    placeholder: str = ''
    required: bool = False
    options: list[str] = field(default_factory=list)
    default: str = ''
    language: Optional[str] = None  # See code.
