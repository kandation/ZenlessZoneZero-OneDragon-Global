from functools import wraps

from typing import Optional

from one_dragon.base.operation.operation_node import OperationNode


class OperationEdge:

    def __init__(self, node_from: OperationNode, node_to: OperationNode,
                 success: bool = True, status: Optional[str] = None, ignore_status: bool = True):
        """Directed edge between operation nodes with optional status guard."""

        self.node_from: OperationNode = node_from
        """Source node."""

        self.node_to: OperationNode = node_to
        """Target node."""

        self.success: bool = success
        """Follow this edge only when the source round succeeded (if True)."""

        self.status: Optional[str] = status
        """Required source status (exact match, including None)."""

        self.ignore_status: bool = False if status is not None else ignore_status
        """Fallback edge when no status-specific edge matches."""


class OperationEdgeDesc:

    def __init__(
            self,
            node_from_name: str,
            node_to_name: str | None = None,
            success: bool = True,
            status: Optional[str] = None,
            ignore_status: bool = True
    ):
        """Edge metadata collected from @node_from decorators."""
        self.node_from_name: str = node_from_name
        self.node_to_name: str = node_to_name
        self.success: bool = success
        self.status: Optional[str] = status
        self.ignore_status: bool = ignore_status


def node_from(
        from_name: str,
        success: bool = True,
        status: Optional[str] = None,
        ignore_status: bool = True,
):
    """Attach OperationEdgeDesc metadata to the target handler (repeatable)."""

    def decorator(func):
        if not hasattr(func, 'operation_edge_annotation'):
            setattr(func, 'operation_edge_annotation', [])

        edge_list = getattr(func, 'operation_edge_annotation')
        edge_list.append(
            OperationEdgeDesc(
                node_from_name=from_name,
                node_to_name=None,
                success=success,
                status=status,
                ignore_status=ignore_status,
            )
        )

        return func

    return decorator
