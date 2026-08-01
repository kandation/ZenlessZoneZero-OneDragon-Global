from __future__ import annotations

from typing import NamedTuple

from cv2.typing import MatLike


class NotifyPoolItem(NamedTuple):
    """A message in the notification pool"""
    content: str
    image: MatLike | None = None


class NotifyPool:
    """
    Notification pool, collects node notification messages during application runtime.

    Created in ApplicationRunContext, cleared and reused each time an application starts.
    Supports merge message mode, combining all node messages into a single list for output.
    Only the most recent max_images images are kept in the pool to control memory; text is always retained.

    The last_image property traverses from the end of items and is used to attach screenshots when APP-level notifications end.
    """

    DEFAULT_MAX_ITEMS: int = 200
    DEFAULT_MAX_IMAGES: int = 10

    def __init__(self) -> None:
        self.items: list[NotifyPoolItem] = []
        self.max_items: int = self.DEFAULT_MAX_ITEMS
        self.max_images: int = self.DEFAULT_MAX_IMAGES
        self._image_count: int = 0

    def add(self, content: str, image: MatLike | None = None) -> None:
        """Add a notification to the pool"""
        # ，
        if len(self.items) >= self.max_items:
            removed = self.items.pop(0)
            if removed.image is not None:
                self._image_count -= 1
        self.items.append(NotifyPoolItem(content=content, image=image))
        if image is not None:
            self._image_count += 1
            # ，
            if self._image_count > self.max_images:
                self._strip_oldest_image()

    def _strip_oldest_image(self) -> None:
        """Remove the oldest image from the pool (replace with None), keep text"""
        for i, item in enumerate(self.items):
            if item.image is not None:
                self.items[i] = NotifyPoolItem(content=item.content)
                self._image_count -= 1
                return

    def __len__(self) -> int:
        return len(self.items)

    @property
    def last_image(self) -> MatLike | None:
        """Get the last image from the pool"""
        for item in reversed(self.items):
            if item.image is not None:
                return item.image
        return None

    def clear(self) -> None:
        self.items.clear()
        self.max_items = self.DEFAULT_MAX_ITEMS
        self.max_images = self.DEFAULT_MAX_IMAGES
        self._image_count = 0
