"""Workflow execution engine - the core execution runtime for FlowCraft.

Provides the WorkflowEngine class that orchestrates workflow execution,
including DAG-based topological execution, conditional branching,
looping, parallel execution, error handling, and retry mechanisms.
"""

import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

from core.context import ExecutionContext
from core.graph import WorkflowGraph, GraphError
from core.nodes import BaseNode, create_node, NodeError
from core.parser import WorkflowParser, ParserError
from core.validator import WorkflowValidator, ValidationError


class EngineError(Exception):
    """Exception raised for engine-level errors."""

    pass


class WorkflowEngine:
    """Core workflow execution engine.

    Orchestrates the execution of workflow graphs, managing node execution
    order, data flow between nodes, error handling, and execution statistics.

    Attributes:
        engine_id: Unique identifier for this engine instance.
    """

    def __init__(self, verbose: bool = False, dry_run: bool = False) -> None:
        """Initialize a new WorkflowEngine.

        Args:
            verbose: Whether to output detailed execution logs.
            dry_run: If True, validates but does not execute nodes.
        """
        self.engine_id: str = str(uuid.uuid4())[:8]
        self.verbose: bool = verbose
        self.dry_run: bool = dry_run
        self._graph: Optional[WorkflowGraph] = None
        self._context: Optional[ExecutionContext] = None
        self._parser: WorkflowParser = WorkflowParser()
        self._validator: WorkflowValidator = WorkflowValidator()
        self._node_instances: Dict[str, BaseNode] = {}
        self._execution_log: List[Dict[str, Any]] = []

    @property
    def context(self) -> Optional[ExecutionContext]:
        """Return the current execution context."""
        return self._context

    @property
    def graph(self) -> Optional[WorkflowGraph]:
        """Return the loaded workflow graph."""
        return self._graph

    def load_workflow(self, filepath: str) -> WorkflowGraph:
        """Load a workflow definition from a file.

        Args:
            filepath: Path to the workflow definition file.

        Returns:
            The loaded WorkflowGraph.

        Raises:
            EngineError: If loading or parsing fails.
        """
        try:
            self._graph = self._parser.parse_file(filepath)
            self._context = ExecutionContext(
                workflow_id=self.engine_id,
                workflow_name=self._graph.name,
            )
            self._instantiate_nodes()
            if self.verbose:
                print(f"[Engine] Loaded workflow: {self._graph.name}")
                print(f"[Engine] Nodes: {self._graph.node_count}, "
                      f"Edges: {self._graph.edge_count}")
            return self._graph
        except (ParserError, GraphError, NodeError) as e:
            raise EngineError(f"Failed to load workflow: {e}")

    def load_workflow_from_string(self, content: str) -> WorkflowGraph:
        """Load a workflow definition from a content string.

        Args:
            content: Workflow definition content.

        Returns:
            The loaded WorkflowGraph.

        Raises:
            EngineError: If parsing fails.
        """
        try:
            self._graph = self._parser.parse_content(content)
            self._context = ExecutionContext(
                workflow_id=self.engine_id,
                workflow_name=self._graph.name,
            )
            self._instantiate_nodes()
            return self._graph
        except (ParserError, GraphError, NodeError) as e:
            raise EngineError(f"Failed to load workflow: {e}")

    def validate_workflow(self) -> Tuple[bool, List[ValidationError]]:
        """Validate the loaded workflow.

        Returns:
            Tuple of (is_valid, list_of_errors).
        """
        if self._graph is None:
            return False, [ValidationError("No workflow loaded.", "error")]

        return self._validator.validate(self._graph)

    def run(
        self,
        input_data: Optional[Dict[str, Any]] = None,
        variables: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute the loaded workflow.

        Args:
            input_data: Optional input data to feed into the workflow.
            variables: Optional initial variable values.

        Returns:
            Dictionary with execution results and statistics.

        Raises:
            EngineError: If no workflow is loaded or execution fails.
        """
        if self._graph is None:
            raise EngineError("No workflow loaded. Call load_workflow() first.")

        if self._context is None:
            self._context = ExecutionContext(
                workflow_id=self.engine_id,
                workflow_name=self._graph.name,
            )

        # Validate before execution
        is_valid, errors = self.validate_workflow()
        if not is_valid:
            error_msgs = [str(e) for e in errors if e.level == "error"]
            raise EngineError(
                f"Workflow validation failed: {'; '.join(error_msgs)}"
            )

        # Set initial variables
        if variables:
            for key, value in variables.items():
                self._context.set_variable(key, value)

        # Set input data
        if input_data:
            self._context.set_variable("input", input_data)

        # Reset execution state
        self._execution_log = []
        start_time = time.time()

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"  FlowCraft - Workflow Execution")
            print(f"  Name: {self._graph.name}")
            print(f"  Engine ID: {self.engine_id}")
            print(f"{'='*60}\n")

        try:
            # Get topological execution order
            execution_order = self._graph.topological_sort()

            if self.verbose:
                print(f"[Engine] Execution order: {' -> '.join(execution_order)}\n")

            # Execute nodes in topological order
            for i, node_id in enumerate(execution_order):
                self._execute_node(node_id, i, len(execution_order))

            result = {
                "status": "success",
                "workflow_name": self._graph.name,
                "engine_id": self.engine_id,
                "nodes_executed": len(self._execution_log),
                "total_duration": time.time() - start_time,
                "context": self._context.to_dict(),
                "log": list(self._execution_log),
            }

        except Exception as e:
            result = {
                "status": "error",
                "workflow_name": self._graph.name,
                "engine_id": self.engine_id,
                "error": str(e),
                "nodes_executed": len(self._execution_log),
                "total_duration": time.time() - start_time,
                "context": self._context.to_dict() if self._context else {},
                "log": list(self._execution_log),
            }

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"  Execution Complete: {result['status'].upper()}")
            print(f"  Duration: {result['total_duration']:.3f}s")
            print(f"  Nodes: {result['nodes_executed']}")
            print(f"{'='*60}\n")

        return result

    def _instantiate_nodes(self) -> None:
        """Create node instances from the graph definition.

        Raises:
            NodeError: If a node cannot be instantiated.
        """
        if self._graph is None:
            return

        self._node_instances = {}
        for node_id, node_data in self._graph.nodes.items():
            node_type = node_data.get("type", "")
            config = node_data.get("config", {})
            try:
                self._node_instances[node_id] = create_node(node_type, node_id, config)
            except NodeError as e:
                raise NodeError(f"Failed to instantiate node '{node_id}': {e}")

    def _execute_node(self, node_id: str, index: int, total: int) -> None:
        """Execute a single node with input resolution and error handling.

        Args:
            node_id: ID of the node to execute.
            index: Current execution index.
            total: Total number of nodes to execute.

        Raises:
            EngineError: If node execution fails after retries.
        """
        if self._context is None or self._graph is None:
            return

        node = self._node_instances.get(node_id)
        if node is None:
            raise EngineError(f"Node '{node_id}' not found in instances.")

        node_data = self._graph.get_node(node_id)
        node_type = node_data.get("type", "unknown") if node_data else "unknown"

        if self.verbose:
            progress = self._format_progress(index, total)
            print(f"  {progress} Executing: {node_id} ({node_type})")

        start_time = time.time()

        # Resolve input from predecessor nodes
        input_data = self._resolve_node_input(node_id)

        # Set input and execute
        node.set_input(input_data)

        retry_count = node.config.get("retry_count", 0)
        retry_delay = node.config.get("retry_delay", 1.0)
        last_error = None

        for attempt in range(retry_count + 1):
            try:
                if self.dry_run:
                    output = {"dry_run": True, "node_id": node_id}
                else:
                    output = node.execute(context=self._context.variables)

                # Store output in context
                self._context.set_node_output(node_id, output)

                # Update context variables from output
                if isinstance(output, dict):
                    for key, value in output.items():
                        self._context.set_variable(f"{node_id}.{key}", value)

                duration = time.time() - start_time
                self._context.add_history_entry(
                    node_id=node_id,
                    node_type=node_type,
                    status="success",
                    duration=duration,
                    output_data=output,
                )

                log_entry = {
                    "node_id": node_id,
                    "node_type": node_type,
                    "status": "success",
                    "duration": duration,
                    "attempt": attempt + 1,
                }
                self._execution_log.append(log_entry)

                if self.verbose:
                    print(f"  {self._format_progress(index, total)} "
                          f"Completed: {node_id} ({duration:.3f}s)")
                return

            except Exception as e:
                last_error = e
                if attempt < retry_count:
                    if self.verbose:
                        print(f"  {self._format_progress(index, total)} "
                              f"Retry {attempt + 1}/{retry_count}: "
                              f"{node_id} - {e}")
                    time.sleep(retry_delay * (attempt + 1))

        # All retries failed
        duration = time.time() - start_time
        self._context.add_history_entry(
            node_id=node_id,
            node_type=node_type,
            status="error",
            duration=duration,
            error=str(last_error),
        )

        log_entry = {
            "node_id": node_id,
            "node_type": node_type,
            "status": "error",
            "duration": duration,
            "error": str(last_error),
            "attempts": retry_count + 1,
        }
        self._execution_log.append(log_entry)

        raise EngineError(
            f"Node '{node_id}' failed after {retry_count + 1} attempts: {last_error}"
        )

    def _resolve_node_input(self, node_id: str) -> Dict[str, Any]:
        """Resolve input data for a node from its predecessors.

        Args:
            node_id: ID of the node to resolve input for.

        Returns:
            Resolved input data dictionary.
        """
        if self._graph is None or self._context is None:
            return {}

        predecessors = self._graph.get_predecessors(node_id)
        input_data: Dict[str, Any] = {}

        # Collect outputs from predecessor nodes
        for pred_id in predecessors:
            pred_output = self._context.get_node_output(pred_id)
            if pred_output:
                input_data[pred_id] = pred_output

        # Merge data from predecessors
        if len(predecessors) == 1:
            pred_output = self._context.get_node_output(list(predecessors)[0])
            if pred_output:
                input_data.update(pred_output)

        # Add context variables
        input_data["variables"] = self._context.variables

        return input_data

    @staticmethod
    def _format_progress(current: int, total: int, width: int = 30) -> str:
        """Format a progress bar string.

        Args:
            current: Current position.
            total: Total count.
            width: Width of the progress bar in characters.

        Returns:
            Formatted progress bar string.
        """
        if total == 0:
            return "[" + " " * width + "]"

        filled = int(width * current / total)
        bar = "[" + "#" * filled + "-" * (width - filled) + "]"
        pct = f"{current}/{total}"
        return f"{bar} {pct}"

    def get_execution_summary(self) -> Dict[str, Any]:
        """Get a summary of the last execution.

        Returns:
            Dictionary with execution summary statistics.
        """
        if self._context is None:
            return {"status": "no_execution"}

        return self._context.get_summary()

    def get_node_result(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Get the output of a specific node from the last execution.

        Args:
            node_id: ID of the node.

        Returns:
            Node output dictionary or None.
        """
        if self._context is None:
            return None
        return self._context.get_node_output(node_id)

    def reset(self) -> None:
        """Reset the engine state."""
        self._graph = None
        self._context = None
        self._node_instances = {}
        self._execution_log = []

    def __repr__(self) -> str:
        return (
            f"WorkflowEngine(id='{self.engine_id}', "
            f"graph={'loaded' if self._graph else 'none'}, "
            f"verbose={self.verbose})"
        )
