"""Execution context management for FlowCraft workflows.

Provides the ExecutionContext class for managing variable storage,
data passing between nodes, execution history, and snapshot/restore.
"""

import copy
import time
from typing import Any, Dict, List, Optional


class ExecutionContext:
    """Manages the execution context of a workflow run.

    Handles variable storage and resolution, inter-node data passing,
    execution history tracking, and context snapshot/restore.

    Attributes:
        workflow_id: Unique identifier for the workflow execution.
        workflow_name: Name of the workflow being executed.
    """

    def __init__(self, workflow_id: str = "", workflow_name: str = "") -> None:
        """Initialize a new ExecutionContext.

        Args:
            workflow_id: Unique identifier for this execution.
            workflow_name: Name of the workflow.
        """
        self.workflow_id: str = workflow_id
        self.workflow_name: str = workflow_name
        self._variables: Dict[str, Any] = {}
        self._node_outputs: Dict[str, Dict[str, Any]] = {}
        self._history: List[Dict[str, Any]] = []
        self._snapshots: Dict[str, Dict[str, Any]] = {}
        self._start_time: float = time.time()
        self._metadata: Dict[str, Any] = {}

    @property
    def variables(self) -> Dict[str, Any]:
        """Return a copy of all variables in the context."""
        return dict(self._variables)

    @property
    def node_outputs(self) -> Dict[str, Dict[str, Any]]:
        """Return a copy of all node outputs."""
        return dict(self._node_outputs)

    @property
    def history(self) -> List[Dict[str, Any]]:
        """Return a copy of the execution history."""
        return list(self._history)

    @property
    def elapsed_time(self) -> float:
        """Return elapsed time since context creation."""
        return time.time() - self._start_time

    def set_variable(self, name: str, value: Any) -> None:
        """Set a variable in the context.

        Args:
            name: Variable name.
            value: Variable value.
        """
        self._variables[name] = value

    def get_variable(self, name: str, default: Any = None) -> Any:
        """Get a variable value from the context.

        Args:
            name: Variable name.
            default: Default value if variable is not found.

        Returns:
            Variable value or default.
        """
        return self._variables.get(name, default)

    def resolve_variable(self, expression: str) -> Any:
        """Resolve a variable expression.

        Supports:
        - Simple variable: ${var_name}
        - Node output: ${node_id.output_key}
        - Environment variable: ${env:VAR_NAME}
        - Nested: ${node_id.output_key.sub_key}

        Args:
            expression: Variable expression string.

        Returns:
            Resolved value or the original expression if not resolvable.
        """
        if not isinstance(expression, str):
            return expression

        if not expression.startswith("${") or not expression.endswith("}"):
            return expression

        inner = expression[2:-1]

        # Environment variable reference
        if inner.startswith("env:"):
            env_name = inner[4:]
            import os
            return os.environ.get(env_name, "")

        # Node output reference
        if "." in inner:
            parts = inner.split(".", 1)
            node_id = parts[0]
            output_key = parts[1]

            if node_id in self._node_outputs:
                output = self._node_outputs[node_id]
                # Navigate nested keys
                keys = output_key.split(".")
                value = output
                for key in keys:
                    if isinstance(value, dict):
                        value = value.get(key)
                    else:
                        return None
                return value

        # Simple variable
        return self._variables.get(inner, expression)

    def resolve_all(self, data: Any) -> Any:
        """Recursively resolve all variable expressions in a data structure.

        Args:
            data: Data structure potentially containing ${} expressions.

        Returns:
            Data structure with all expressions resolved.
        """
        if isinstance(data, str):
            return self.resolve_variable(data)
        elif isinstance(data, dict):
            return {k: self.resolve_all(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self.resolve_all(item) for item in data]
        return data

    def set_node_output(self, node_id: str, output: Dict[str, Any]) -> None:
        """Store the output of a node execution.

        Args:
            node_id: ID of the node.
            output: Output data dictionary.
        """
        self._node_outputs[node_id] = dict(output)

    def get_node_output(self, node_id: str, key: Optional[str] = None) -> Any:
        """Get the output of a previously executed node.

        Args:
            node_id: ID of the node.
            key: Optional specific output key.

        Returns:
            Node output data or specific key value.
        """
        output = self._node_outputs.get(node_id)
        if output is None:
            return None
        if key:
            return output.get(key)
        return output

    def add_history_entry(
        self,
        node_id: str,
        node_type: str,
        status: str,
        duration: float = 0.0,
        error: Optional[str] = None,
        input_data: Optional[Dict] = None,
        output_data: Optional[Dict] = None,
    ) -> None:
        """Add an entry to the execution history.

        Args:
            node_id: ID of the executed node.
            node_type: Type of the node.
            status: Execution status ('success', 'error', 'skipped').
            duration: Execution duration in seconds.
            error: Error message if execution failed.
            input_data: Input data for the node.
            output_data: Output data from the node.
        """
        entry = {
            "node_id": node_id,
            "node_type": node_type,
            "status": status,
            "duration": duration,
            "timestamp": time.time(),
            "error": error,
        }
        if input_data is not None:
            entry["input"] = input_data
        if output_data is not None:
            entry["output"] = output_data
        self._history.append(entry)

    def get_history_for_node(self, node_id: str) -> List[Dict[str, Any]]:
        """Get all history entries for a specific node.

        Args:
            node_id: ID of the node.

        Returns:
            List of history entries for the node.
        """
        return [entry for entry in self._history if entry["node_id"] == node_id]

    def take_snapshot(self, name: str) -> None:
        """Take a snapshot of the current context state.

        Args:
            name: Name for the snapshot.
        """
        self._snapshots[name] = {
            "variables": copy.deepcopy(self._variables),
            "node_outputs": copy.deepcopy(self._node_outputs),
            "history_length": len(self._history),
        }

    def restore_snapshot(self, name: str) -> bool:
        """Restore a previously taken snapshot.

        Args:
            name: Name of the snapshot to restore.

        Returns:
            True if snapshot was restored, False if not found.
        """
        snapshot = self._snapshots.get(name)
        if snapshot is None:
            return False

        self._variables = copy.deepcopy(snapshot["variables"])
        self._node_outputs = copy.deepcopy(snapshot["node_outputs"])
        # Truncate history to snapshot point
        self._history = self._history[: snapshot["history_length"]]
        return True

    def list_snapshots(self) -> List[str]:
        """List all available snapshot names.

        Returns:
            List of snapshot names.
        """
        return list(self._snapshots.keys())

    def clear(self) -> None:
        """Clear all context data."""
        self._variables.clear()
        self._node_outputs.clear()
        self._history.clear()
        self._snapshots.clear()
        self._start_time = time.time()

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the execution context.

        Returns:
            Dictionary with execution summary statistics.
        """
        total_nodes = len(self._history)
        successful = sum(1 for h in self._history if h["status"] == "success")
        failed = sum(1 for h in self._history if h["status"] == "error")
        skipped = sum(1 for h in self._history if h["status"] == "skipped")
        total_duration = sum(h.get("duration", 0) for h in self._history)

        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "total_nodes": total_nodes,
            "successful": successful,
            "failed": failed,
            "skipped": skipped,
            "total_duration": total_duration,
            "elapsed_time": self.elapsed_time,
            "variables_count": len(self._variables),
            "snapshots_count": len(self._snapshots),
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the context to a dictionary.

        Returns:
            Dictionary representation of the context.
        """
        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "variables": self._variables,
            "node_outputs": self._node_outputs,
            "history": self._history,
            "summary": self.get_summary(),
        }

    def __repr__(self) -> str:
        return (
            f"ExecutionContext(id='{self.workflow_id}', "
            f"name='{self.workflow_name}', "
            f"vars={len(self._variables)}, "
            f"history={len(self._history)})"
        )
