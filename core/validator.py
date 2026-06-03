"""Workflow validator - validates workflow definitions for correctness.

Performs structural validation (DAG legality), node connection validation,
type checking, variable reference validation, and best practice suggestions.
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from core.graph import WorkflowGraph
from core.nodes import NODE_REGISTRY


class ValidationError:
    """Represents a single validation error or warning.

    Attributes:
        message: Human-readable error description.
        level: Severity level ('error', 'warning', 'info').
        location: Optional location in the workflow (node ID, etc.).
    """

    def __init__(self, message: str, level: str = "error", location: str = "") -> None:
        """Initialize a ValidationError.

        Args:
            message: Description of the validation issue.
            level: Severity level ('error', 'warning', 'info').
            location: Optional location identifier.
        """
        self.message: str = message
        self.level: str = level
        self.location: str = location

    def __repr__(self) -> str:
        loc = f" [{self.location}]" if self.location else ""
        return f"[{self.level.upper()}]{loc} {self.message}"

    def __str__(self) -> str:
        return self.__repr__()


class WorkflowValidator:
    """Validates workflow definitions for structural and semantic correctness.

    Performs comprehensive validation including:
    - DAG structure validation (no cycles)
    - Node type validation
    - Connection validation
    - Variable reference validation
    - Best practice checks
    """

    def __init__(self) -> None:
        """Initialize a new WorkflowValidator."""
        self._errors: List[ValidationError] = []

    def validate(self, graph: WorkflowGraph) -> Tuple[bool, List[ValidationError]]:
        """Validate a workflow graph.

        Runs all validation checks and returns results.

        Args:
            graph: WorkflowGraph to validate.

        Returns:
            Tuple of (is_valid, list_of_validation_errors).
        """
        self._errors = []

        self._validate_structure(graph)
        self._validate_node_types(graph)
        self._validate_connections(graph)
        self._validate_variables(graph)
        self._validate_best_practices(graph)

        is_valid = not any(e.level == "error" for e in self._errors)
        return is_valid, list(self._errors)

    def _add_error(self, message: str, level: str = "error", location: str = "") -> None:
        """Add a validation error.

        Args:
            message: Error description.
            level: Severity level.
            location: Optional location.
        """
        self._errors.append(ValidationError(message, level, location))

    def _validate_structure(self, graph: WorkflowGraph) -> None:
        """Validate the graph structure.

        Args:
            graph: WorkflowGraph to validate.
        """
        # Check for empty graph
        if graph.node_count == 0:
            self._add_error("Workflow has no nodes.", "error")
            return

        # Check for cycles
        if graph.has_cycle():
            self._add_error("Workflow graph contains a cycle.", "error")

        # Check for disconnected nodes
        all_connected: set = set()
        for source, targets in graph.edges.items():
            all_connected.add(source)
            all_connected.update(targets)

        disconnected = set(graph.nodes.keys()) - all_connected
        if disconnected and graph.node_count > 1:
            for node_id in disconnected:
                self._add_error(
                    f"Node '{node_id}' is disconnected from the workflow.",
                    "warning",
                    node_id,
                )

        # Check for multiple root nodes
        roots = graph.get_root_nodes()
        if len(roots) > 1:
            self._add_error(
                f"Workflow has {len(roots)} root nodes: {', '.join(roots)}. "
                f"Consider having a single entry point.",
                "info",
            )

        # Check for multiple leaf nodes
        leaves = graph.get_leaf_nodes()
        if len(leaves) > 1:
            self._add_error(
                f"Workflow has {len(leaves)} leaf nodes: {', '.join(leaves)}.",
                "info",
            )

        # Check for isolated root (no successors)
        for root in roots:
            if not graph.get_successors(root):
                self._add_error(
                    f"Root node '{root}' has no outgoing connections.",
                    "warning",
                    root,
                )

    def _validate_node_types(self, graph: WorkflowGraph) -> None:
        """Validate node types are recognized.

        Args:
            graph: WorkflowGraph to validate.
        """
        for node_id, node_data in graph.nodes.items():
            node_type = node_data.get("type", "")
            if node_type not in NODE_REGISTRY:
                self._add_error(
                    f"Unknown node type '{node_type}' in node '{node_id}'. "
                    f"Available types: {', '.join(sorted(NODE_REGISTRY.keys()))}",
                    "error",
                    node_id,
                )

    def _validate_connections(self, graph: WorkflowGraph) -> None:
        """Validate node connections are valid.

        Args:
            graph: WorkflowGraph to validate.
        """
        for node_id, node_data in graph.nodes.items():
            node_type = node_data.get("type", "")
            successors = graph.get_successors(node_id)
            predecessors = graph.get_predecessors(node_id)

            # Input nodes should not have predecessors
            if node_type == "input" and predecessors:
                self._add_error(
                    f"Input node '{node_id}' should not have incoming connections.",
                    "warning",
                    node_id,
                )

            # Output nodes should not have successors
            if node_type == "output" and successors:
                self._add_error(
                    f"Output node '{node_id}' should not have outgoing connections.",
                    "warning",
                    node_id,
                )

            # Conditional nodes should have multiple successors
            if node_type == "conditional" and len(successors) < 2:
                self._add_error(
                    f"Conditional node '{node_id}' should have at least 2 "
                    f"outgoing connections (branches).",
                    "warning",
                    node_id,
                )

            # Check for nodes with no connections (except root/leaf)
            if not predecessors and not successors and graph.node_count > 1:
                self._add_error(
                    f"Node '{node_id}' has no connections.",
                    "warning",
                    node_id,
                )

    def _validate_variables(self, graph: WorkflowGraph) -> None:
        """Validate variable references in node configurations.

        Args:
            graph: WorkflowGraph to validate.
        """
        var_pattern = re.compile(r"\$\{([^}]+)\}")

        for node_id, node_data in graph.nodes.items():
            config = node_data.get("config", {})
            config_str = str(config)

            # Find all variable references
            references = var_pattern.findall(config_str)
            for ref in references:
                if ref.startswith("env:"):
                    env_name = ref[4:]
                    if not env_name:
                        self._add_error(
                            f"Empty environment variable reference in node '{node_id}'.",
                            "error",
                            node_id,
                        )
                else:
                    # Check if the referenced variable might be available
                    # (basic check - just warn about potentially undefined vars)
                    pass

    def _validate_best_practices(self, graph: WorkflowGraph) -> None:
        """Check for best practice violations.

        Args:
            graph: WorkflowGraph to validate.
        """
        # Check workflow has input and output nodes
        node_types = {nd["type"] for nd in graph.nodes.values()}
        if "input" not in node_types:
            self._add_error(
                "Workflow has no input node. Consider adding one.",
                "info",
            )
        if "output" not in node_types:
            self._add_error(
                "Workflow has no output node. Consider adding one.",
                "info",
            )

        # Check for very long chains (potential performance issue)
        layers = graph.get_execution_layers()
        if len(layers) > 20:
            self._add_error(
                f"Workflow has {len(layers)} execution layers. "
                f"Consider breaking it into smaller sub-workflows.",
                "info",
            )

        # Check for nodes with no configuration
        for node_id, node_data in graph.nodes.items():
            node_type = node_data.get("type", "")
            config = node_data.get("config", {})
            if not config and node_type not in ("input", "output"):
                self._add_error(
                    f"Node '{node_id}' ({node_type}) has no configuration.",
                    "info",
                    node_id,
                )

        # Check for potential infinite loops
        for node_id, node_data in graph.nodes.items():
            if node_data.get("type") == "loop":
                config = node_data.get("config", {})
                max_iter = config.get("max_iterations")
                if max_iter is None:
                    self._add_error(
                        f"Loop node '{node_id}' has no max_iterations set. "
                        f"This may cause infinite loops.",
                        "warning",
                        node_id,
                    )
                elif max_iter > 1000:
                    self._add_error(
                        f"Loop node '{node_id}' has a very high max_iterations "
                        f"({max_iter}). Consider a lower limit.",
                        "info",
                        node_id,
                    )

    def get_errors(self) -> List[ValidationError]:
        """Get all validation errors from the last validation run.

        Returns:
            List of ValidationError objects.
        """
        return list(self._errors)

    def get_errors_by_level(self, level: str) -> List[ValidationError]:
        """Get validation errors filtered by severity level.

        Args:
            level: Severity level to filter by.

        Returns:
            List of matching ValidationError objects.
        """
        return [e for e in self._errors if e.level == level]
