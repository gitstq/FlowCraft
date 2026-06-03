"""Workflow parser - parses workflow definition files into WorkflowGraph objects.

Supports JSON-format workflow definitions (with .yaml extension support).
Handles variable references, environment variable substitution, and
node input/output mapping.
"""

import json
import os
from typing import Any, Dict, List, Optional

from core.graph import WorkflowGraph, GraphError


class ParserError(Exception):
    """Exception raised for workflow parsing errors."""

    pass


class WorkflowParser:
    """Parses workflow definition files into WorkflowGraph objects.

    Supports JSON-format workflow definitions. Files with .yaml or .yml
    extensions are also supported but must contain valid JSON.

    The parser handles:
    - Node definitions with types and configurations
    - Edge definitions connecting nodes
    - Variable references (${var_name})
    - Environment variable references (${env:VAR_NAME})
    - Workflow metadata (name, description, version)
    """

    def __init__(self) -> None:
        """Initialize a new WorkflowParser."""
        self._raw_data: Dict[str, Any] = {}

    def parse_file(self, filepath: str) -> WorkflowGraph:
        """Parse a workflow definition file.

        Args:
            filepath: Path to the workflow definition file.

        Returns:
            Constructed WorkflowGraph object.

        Raises:
            ParserError: If the file cannot be read or parsed.
        """
        if not os.path.exists(filepath):
            raise ParserError(f"Workflow file not found: {filepath}")

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
        except IOError as e:
            raise ParserError(f"Failed to read workflow file: {e}")

        return self.parse_content(content)

    def parse_content(self, content: str) -> WorkflowGraph:
        """Parse workflow definition content string.

        Args:
            content: String content of the workflow definition.

        Returns:
            Constructed WorkflowGraph object.

        Raises:
            ParserError: If the content cannot be parsed.
        """
        try:
            self._raw_data = json.loads(content)
        except json.JSONDecodeError as e:
            # Try to strip comments (lines starting with #)
            try:
                lines = content.split("\n")
                cleaned = []
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith("#"):
                        continue
                    # Remove inline comments outside of strings
                    in_string = False
                    result_chars = []
                    for i, ch in enumerate(line):
                        if ch == '"' and (i == 0 or line[i-1] != '\\'):
                            in_string = not in_string
                        if ch == '#' and not in_string:
                            break
                        result_chars.append(ch)
                    cleaned.append("".join(result_chars))
                cleaned_content = "\n".join(cleaned)
                self._raw_data = json.loads(cleaned_content)
            except json.JSONDecodeError:
                raise ParserError(f"Failed to parse workflow definition: {e}")

        return self._build_graph()

    def _build_graph(self) -> WorkflowGraph:
        """Build a WorkflowGraph from the parsed data.

        Returns:
            Constructed WorkflowGraph.

        Raises:
            ParserError: If the workflow definition is invalid.
        """
        data = self._raw_data

        # Extract workflow metadata
        name = data.get("name", "unnamed_workflow")
        description = data.get("description", "")
        version = data.get("version", "1.0.0")

        graph = WorkflowGraph(name=name, description=description)
        graph._metadata["version"] = version

        # Parse and add nodes
        nodes = data.get("nodes", {})
        if not nodes:
            raise ParserError("Workflow must contain at least one node.")

        for node_id, node_def in nodes.items():
            if not isinstance(node_def, dict):
                raise ParserError(f"Node '{node_id}' definition must be a dictionary.")

            node_type = node_def.get("type")
            if not node_type:
                raise ParserError(f"Node '{node_id}' is missing required 'type' field.")

            config = node_def.get("config", {})
            # Resolve environment variables in config
            config = self._resolve_env_vars(config)

            graph.add_node(node_id, node_type, config)

        # Parse and add edges
        edges = data.get("edges", [])
        if isinstance(edges, list):
            for edge in edges:
                if isinstance(edge, dict):
                    source = edge.get("from") or edge.get("source")
                    target = edge.get("to") or edge.get("target")
                elif isinstance(edge, (list, tuple)) and len(edge) >= 2:
                    source = edge[0]
                    target = edge[1]
                else:
                    continue

                if source and target:
                    try:
                        graph.add_edge(source, target)
                    except GraphError as e:
                        raise ParserError(f"Invalid edge '{source}' -> '{target}': {e}")

        # Also support adjacency-style edge definitions
        for node_id, node_def in nodes.items():
            if isinstance(node_def, dict):
                next_nodes = node_def.get("next", [])
                if isinstance(next_nodes, str):
                    next_nodes = [next_nodes]
                for target in next_nodes:
                    try:
                        graph.add_edge(node_id, target)
                    except GraphError as e:
                        raise ParserError(f"Invalid edge '{node_id}' -> '{target}': {e}")

        return graph

    def _resolve_env_vars(self, data: Any) -> Any:
        """Recursively resolve environment variable references in data.

        Args:
            data: Data structure potentially containing ${env:VAR} references.

        Returns:
            Data with environment variables resolved.
        """
        if isinstance(data, str):
            return self._resolve_env_var_string(data)
        elif isinstance(data, dict):
            return {k: self._resolve_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._resolve_env_vars(item) for item in data]
        return data

    @staticmethod
    def _resolve_env_var_string(s: str) -> str:
        """Resolve environment variable references in a string.

        Args:
            s: String potentially containing ${env:VAR} references.

        Returns:
            String with resolved environment variables.
        """
        import re

        def _replace_env(match: Any) -> str:
            var_name = match.group(1)
            return os.environ.get(var_name, match.group(0))

        return re.sub(r"\$\{env:([^}]+)\}", _replace_env, s)

    def get_raw_data(self) -> Dict[str, Any]:
        """Return the raw parsed data.

        Returns:
            Raw workflow definition dictionary.
        """
        return dict(self._raw_data)

    def validate_syntax(self, content: str) -> List[str]:
        """Validate the syntax of a workflow definition without building the graph.

        Args:
            content: Workflow definition content string.

        Returns:
            List of validation error messages (empty if valid).
        """
        errors = []

        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            errors.append(f"JSON syntax error: {e}")
            return errors

        # Check required top-level fields
        if "nodes" not in data:
            errors.append("Missing required field 'nodes'.")
        elif not isinstance(data["nodes"], dict):
            errors.append("'nodes' must be a dictionary.")
        elif len(data["nodes"]) == 0:
            errors.append("'nodes' dictionary must not be empty.")

        # Check node definitions
        if "nodes" in data and isinstance(data["nodes"], dict):
            for node_id, node_def in data["nodes"].items():
                if not isinstance(node_def, dict):
                    errors.append(f"Node '{node_id}' must be a dictionary.")
                    continue

                if "type" not in node_def:
                    errors.append(f"Node '{node_id}' is missing 'type' field.")

        # Check edge definitions
        if "edges" in data:
            if not isinstance(data["edges"], list):
                errors.append("'edges' must be a list.")
            else:
                for i, edge in enumerate(data["edges"]):
                    if isinstance(edge, dict):
                        source = edge.get("from") or edge.get("source")
                        target = edge.get("to") or edge.get("target")
                        if not source or not target:
                            errors.append(f"Edge {i} is missing 'from'/'source' or 'to'/'target'.")
                    elif isinstance(edge, (list, tuple)):
                        if len(edge) < 2:
                            errors.append(f"Edge {i} must have at least 2 elements.")

        return errors

    @staticmethod
    def create_template(
        name: str = "template_workflow",
        description: str = "",
        nodes: Optional[Dict[str, Any]] = None,
        edges: Optional[List[Any]] = None,
    ) -> str:
        """Create a workflow template as a JSON string.

        Args:
            name: Workflow name.
            description: Workflow description.
            nodes: Node definitions dictionary.
            edges: Edge definitions list.

        Returns:
            JSON string of the workflow template.
        """
        if nodes is None:
            nodes = {
                "input": {
                    "type": "input",
                    "config": {"defaults": {"query": "Hello"}},
                },
                "output": {
                    "type": "output",
                },
            }
        if edges is None:
            edges = [{"from": "input", "to": "output"}]

        template = {
            "name": name,
            "description": description,
            "version": "1.0.0",
            "nodes": nodes,
            "edges": edges,
        }

        return json.dumps(template, indent=2, ensure_ascii=False)
