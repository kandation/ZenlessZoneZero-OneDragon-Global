"""
Plugin info data model

Provides data structure definitions for plugin metadata, including:
- PluginSource: Plugin source enum (built-in/third-party)
- PluginInfo: Metadata for a single plugin
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class PluginSource(str, Enum):
    """
    Plugin source enum

    Used to distinguish plugin sources, automatically set by ApplicationFactoryManager during scanning.
    - BUILTIN: Built-in plugin, located under the application directory, maintained by the project
    - THIRD_PARTY: Third-party plugin, located under the plugins directory, installed by the user, supports relative imports
    """
    BUILTIN = 'builtin'
    THIRD_PARTY = 'third_party'


@dataclass
class PluginInfo:
    """
    Plugin info

    Stores metadata information for a single plugin, including core info, source, metadata, and directory info.

    Attributes:
        app_id: Unique application identifier
        app_name: Application display name
        default_group: Whether it belongs to the default application group
        source: Plugin source (set by scanner, not user-configurable)
        author: Author name (optional)
        homepage: Project homepage URL (optional)
        version: Version number (optional)
        description: Brief description (optional)
        plugin_dir: Plugin directory path
        factory_module: Factory module name
        const_module: Constants module name
    """

    # （ factory ）
    app_id: str
    app_name: str
    default_group: bool

    # See code.
    source: PluginSource = PluginSource.BUILTIN

    # （ const ，）
    author: str = ''
    homepage: str = ''
    version: str = ''
    description: str = ''

    # See code.
    plugin_dir: Path | None = None

    # See code.
    factory_module: str = ''
    const_module: str = ''

    @property
    def is_third_party(self) -> bool:
        """Whether it is a third-party plugin"""
        return self.source == PluginSource.THIRD_PARTY
