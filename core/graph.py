"""Workflow graph structure - Directed Acyclic Graph (DAG) implementation.

Provides the core graph data structure for representing workflows as DAGs,
with support for topological sorting, cycle detection, path finding, and
export to various graph description formats.
"""

from collections import defaultdict, deque
from typing import Any, Dict, List, Optional, Set, Tuple


class GraphError(Exception):
    """Exception raised for graph-related errors."""

    pass


class WorkflowGraph:
    """Directed Acyclic Graph (DAG) for workflow representation.

    Manages nodes and edges of a workflow, providing operations for
    building, querying, and validating the graph structure.

    Attributes:
        name: Human-readable name of the workflow graph.
        description: Optional description of the workflow.
    """

    def __init__(self, name: str = "workflow", description: str = "") -> None:
        """Initialize a new WorkflowGraph.

        Args:
            name: Name identifier for this workflow graph.
            description: Optional human-readable description.
        """
        self.name: str = name
        self.description: str = description
        self._nodes: Dict[str, Dict[str, Any]] = {}
        self._edges: Dict[str, Set[str]] = defaultdict(set)
        self._reverse_edges: Dict[str, Set[str]] = defaultdict(set)
        self._metadata: Dict[str, Any] = {}

    @property
    def nodes(self) -> Dict[str, Dict[str, Any]]:
        """Return a copy of all nodes in the graph."""
        return dict(self._nodes)

    @property
    def edges(self) -> Dict[str, Set[str]]:
        """Return a copy of all edges (node -> successors)."""
        return {k: set(v) for k, v in self._edges.items()}

    @property
    def node_count(self) -> int:
        """Return the number of nodes in the graph."""
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        """Return the number of edges in the graph."""
        return sum(len(targets) for targets in self._edges.values())

    def add_node(self, node_id: str, node_type: str, config: Optional[Dict[str, Any]] = None) -> None:
        """Add a node to the graph.

        Args:
            node_id: Unique identifier for the node.
            node_type: Type of the node (e.g., 'llm_call', 'http').
            config: Optional configuration dictionary for the node.

        Raises:
            GraphError: If a node with the same ID already exists.
        """
        if node_id in self._nodes:
            raise GraphError(f"Node '{node_id}' already exists in the graph.")
        self._nodes[node_id] = {
            "id": node_id,
            "type": node_type,
            "config": config or {},
        }

    def remove_node(self, node_id: str) -> None:
        """Remove a node and all its connected edges from the graph.

        Args:
            node_id: ID of the node to remove.

        Raises:
            GraphError: If the node does not exist.
        """
        if node_id not in self._nodes:
            raise GraphError(f"Node '{node_id}' does not exist in the graph.")

        # Remove all outgoing edges
        if node_id in self._edges:
            for target in self._edges[node_id]:
                self._reverse_edges[target].discard(node_id)
            del self._edges[node_id]

        # Remove all incoming edges
        if node_id in self._reverse_edges:
            for source in self._reverse_edges[node_id]:
                self._edges[source].discard(node_id)
            del self._reverse_edges[node_id]

        del self._nodes[node_id]

    def add_edge(self, source: str, target: str) -> None:
        """Add a directed edge from source to target.

        Args:
            source: ID of the source node.
            target: ID of the target node.

        Raises:
            GraphError: If either node does not exist or if the edge
                        would create a self-loop.
        """
        if source not in self._nodes:
            raise GraphError(f"Source node '{source}' does not exist.")
        if target not in self._nodes:
            raise GraphError(f"Target node '{target}' does not exist.")
        if source == target:
            raise GraphError(f"Self-loops are not allowed (node '{source}').")

        self._edges[source].add(target)
        self._reverse_edges[target].add(source)

    def remove_edge(self, source: str, target: str) -> None:
        """Remove a directed edge from source to target.

        Args:
            source: ID of the source node.
            target: ID of the target node.

        Raises:
            GraphError: If the edge does not exist.
        """
        if target not in self._edges.get(source, set()):
            raise GraphError(f"Edge '{source}' -> '{target}' does not exist.")

        self._edges[source].discard(target)
        self._reverse_edges[target].discard(source)

    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Get a node by its ID.

        Args:
            node_id: ID of the node to retrieve.

        Returns:
            Node dictionary or None if not found.
        """
        return self._nodes.get(node_id)

    def get_successors(self, node_id: str) -> Set[str]:
        """Get all successor (downstream) nodes of a given node.

        Args:
            node_id: ID of the node.

        Returns:
            Set of successor node IDs.
        """
        return set(self._edges.get(node_id, set()))

    def get_predecessors(self, node_id: str) -> Set[str]:
        """Get all predecessor (upstream) nodes of a given node.

        Args:
            node_id: ID of the node.

        Returns:
            Set of predecessor node IDs.
        """
        return set(self._reverse_edges.get(node_id, set()))

    def get_root_nodes(self) -> List[str]:
        """Get all root nodes (nodes with no predecessors).

        Returns:
            List of root node IDs.
        """
        return [nid for nid in self._nodes if not self._reverse_edges.get(nid)]

    def get_leaf_nodes(self) -> List[str]:
        """Get all leaf nodes (nodes with no successors).

        Returns:
            List of leaf node IDs.
        """
        return [nid for nid in self._nodes if not self._edges.get(nid)]

    def topological_sort(self) -> List[str]:
        """Perform topological sort using Kahn's algorithm.

        Returns:
            List of node IDs in topological order.

        Raises:
            GraphError: If the graph contains a cycle.
        """
        in_degree: Dict[str, int] = {nid: 0 for nid in self._nodes}
        for source, targets in self._edges.items():
            for target in targets:
                in_degree[target] = in_degree.get(target, 0) + 1

        queue: deque = deque()
        for nid, degree in in_degree.items():
            if degree == 0:
                queue.append(nid)

        result: List[str] = []
        while queue:
            node = queue.popleft()
            result.append(node)
            for successor in self._edges.get(node, set()):
                in_degree[successor] -= 1
                if in_degree[successor] == 0:
                    queue.append(successor)

        if len(result) != len(self._nodes):
            raise GraphError(
                "Graph contains a cycle. Topological sort is not possible."
            )

        return result

    def has_cycle(self) -> bool:
        """Check if the graph contains a cycle using DFS.

        Returns:
            True if the graph contains a cycle, False otherwise.
        """
        visited: Set[str] = set()
        rec_stack: Set[str] = set()

        def _dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)

            for neighbor in self._edges.get(node, set()):
                if neighbor not in visited:
                    if _dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.discard(node)
            return False

        for node in self._nodes:
            if node not in visited:
                if _dfs(node):
                    return True

        return False

    def find_path(self, source: str, target: str) -> Optional[List[str]]:
        """Find a path from source to target using BFS.

        Args:
            source: ID of the source node.
            target: ID of the target node.

        Returns:
            List of node IDs representing the path, or None if no path exists.
        """
        if source not in self._nodes or target not in self._nodes:
            return None

        visited: Set[str] = {source}
        queue: deque = deque([(source, [source])])

        while queue:
            current, path = queue.popleft()
            if current == target:
                return path

            for neighbor in self._edges.get(current, set()):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None

    def find_all_paths(self, source: str, target: str) -> List[List[str]]:
        """Find all paths from source to target using DFS.

        Args:
            source: ID of the source node.
            target: ID of the target node.

        Returns:
            List of paths, where each path is a list of node IDs.
        """
        if source not in self._nodes or target not in self._nodes:
            return []

        all_paths: List[List[str]] = []
        visited: Set[str] = set()

        def _dfs(current: str, path: List[str]) -> None:
            visited.add(current)
            path.append(current)

            if current == target:
                all_paths.append(list(path))
            else:
                for neighbor in self._edges.get(current, set()):
                    if neighbor not in visited:
                        _dfs(neighbor, path)

            path.pop()
            visited.discard(current)

        _dfs(source, [])
        return all_paths

    def get_execution_layers(self) -> List[List[str]]:
        """Group nodes into execution layers based on dependency depth.

        Nodes in the same layer can potentially be executed in parallel.

        Returns:
            List of layers, where each layer is a list of node IDs.
        """
        in_degree: Dict[str, int] = {nid: 0 for nid in self._nodes}
        for source, targets in self._edges.items():
            for target in targets:
                in_degree[target] = in_degree.get(target, 0) + 1

        layers: List[List[str]] = []
        current_layer = [nid for nid, deg in in_degree.items() if deg == 0]

        while current_layer:
            layers.append(sorted(current_layer))
            next_layer: List[str] = []
            for node in current_layer:
                for successor in self._edges.get(node, set()):
                    in_degree[successor] -= 1
                    if in_degree[successor] == 0:
                        next_layer.append(successor)
            current_layer = next_layer

        return layers

    def export_dot(self) -> str:
        """Export the graph to DOT (Graphviz) format.

        Returns:
            DOT format string representation of the graph.
        """
        lines: List[str] = [
            f'digraph "{self.name}" {{',
            f'    label="{self.name}\\n{self.description}";',
            "    rankdir=TB;",
            "    node [shape=box, style=rounded];",
            "",
        ]

        # Define node styles by type
        type_colors = {
            "input": "lightgreen",
            "output": "lightcoral",
            "llm_call": "lightyellow",
            "http": "lightblue",
            "code": "lightpink",
            "conditional": "lightgray",
            "loop": "lightyellow",
            "parallel": "lightcyan",
            "delay": "lightyellow",
        }

        for node_id, node_data in self._nodes.items():
            color = type_colors.get(node_data["type"], "white")
            label = f"{node_id}\\n({node_data['type']})"
            lines.append(f'    "{node_id}" [fillcolor="{color}", style=filled];')

        lines.append("")

        for source, targets in self._edges.items():
            for target in sorted(targets):
                lines.append(f'    "{source}" -> "{target}";')

        lines.append("}")
        return "\n".join(lines)

    def export_mermaid(self) -> str:
        """Export the graph to Mermaid flowchart format.

        Returns:
            Mermaid format string representation of the graph.
        """
        lines: List[str] = [
            f"flowchart TD",
        ]

        # Define node styles by type
        type_shapes = {
            "input": "[/]",
            "output": "[\\]",
            "conditional": "{ }",
            "loop": "[[/\\]]",
            "parallel": "[()]",
        }

        for node_id, node_data in self._nodes.items():
            shape = type_shapes.get(node_data["type"], "()")
            if shape == "()":
                lines.append(f'    {node_id}("{node_id}\\n{node_data["type"]}")')
            else:
                lines.append(f'    {node_id}{shape}("{node_id}\\n{node_data["type"]}")')

        lines.append("")

        for source, targets in self._edges.items():
            for target in sorted(targets):
                lines.append(f"    {source} --> {target}")

        return "\n".join(lines)

    def export_json(self) -> Dict[str, Any]:
        """Export the graph structure to a JSON-serializable dictionary.

        Returns:
            Dictionary representation of the graph.
        """
        edges_list: List[Dict[str, str]] = []
        for source, targets in self._edges.items():
            for target in sorted(targets):
                edges_list.append({"source": source, "target": target})

        return {
            "name": self.name,
            "description": self.description,
            "nodes": dict(self._nodes),
            "edges": edges_list,
            "metadata": self._metadata,
        }

    def to_ascii(self) -> str:
        """Generate an ASCII art representation of the workflow graph.

        Returns:
            Multi-line ASCII string showing the graph structure.
        """
        if not self._nodes:
            return "(empty graph)"

        layers = self.get_execution_layers()
        lines: List[str] = []
        lines.append(f"=== Workflow: {self.name} ===")
        if self.description:
            lines.append(f"  {self.description}")
        lines.append("")

        for i, layer in enumerate(layers):
            if i == 0:
                lines.append("  [Start]")
            else:
                lines.append("    |")
                lines.append("    v")

            node_strs = []
            for nid in layer:
                ntype = self._nodes[nid]["type"]
                node_strs.append(f"[{nid} ({ntype})]")

            lines.append("  " + "  -->  ".join(node_strs))

        if layers:
            lines.append("    |")
            lines.append("    v")
            lines.append("  [End]")

        lines.append("")
        lines.append(f"Nodes: {self.node_count} | Edges: {self.edge_count}")
        return "\n".join(lines)

    def __repr__(self) -> str:
        return (
            f"WorkflowGraph(name='{self.name}', "
            f"nodes={self.node_count}, edges={self.edge_count})"
        )

    def __len__(self) -> int:
        return self.node_count
