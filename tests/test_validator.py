"""Unit tests for the WorkflowValidator module.

Tests cover structural validation, node type validation, connection
validation, variable reference validation, and best practice checks.
"""

import json
import os
import sys
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.graph import WorkflowGraph
from core.validator import WorkflowValidator, ValidationError


class TestWorkflowValidator(unittest.TestCase):
    """Tests for the WorkflowValidator class."""

    def setUp(self):
        """Set up test fixtures."""
        self.validator = WorkflowValidator()

    def _create_valid_graph(self) -> WorkflowGraph:
        """Create a valid workflow graph for testing.

        Returns:
            A valid WorkflowGraph instance.
        """
        graph = WorkflowGraph(name="test", description="Test workflow")
        graph.add_node("input", "input", {"defaults": {}})
        graph.add_node("process", "code", {"code": "result = 1"})
        graph.add_node("output", "output", {"format": "json"})
        graph.add_edge("input", "process")
        graph.add_edge("process", "output")
        return graph

    def test_valid_graph_passes(self):
        """Test that a valid graph passes validation."""
        graph = self._create_valid_graph()
        is_valid, errors = self.validator.validate(graph)

        self.assertTrue(is_valid)

    def test_empty_graph_fails(self):
        """Test that an empty graph fails validation."""
        graph = WorkflowGraph(name="empty")
        is_valid, errors = self.validator.validate(graph)

        self.assertFalse(is_valid)
        self.assertTrue(any("no nodes" in e.message.lower() for e in errors))

    def test_cycle_detection(self):
        """Test that cycles are detected."""
        graph = WorkflowGraph(name="cyclic")
        graph.add_node("a", "code", {"code": "result = 1"})
        graph.add_node("b", "code", {"code": "result = 2"})
        graph.add_node("c", "code", {"code": "result = 3"})
        graph.add_edge("a", "b")
        graph.add_edge("b", "c")
        graph.add_edge("c", "a")  # Creates cycle

        is_valid, errors = self.validator.validate(graph)
        self.assertFalse(is_valid)
        self.assertTrue(any("cycle" in e.message.lower() for e in errors))

    def test_unknown_node_type(self):
        """Test that unknown node types are flagged."""
        graph = WorkflowGraph(name="unknown_type")
        graph.add_node("a", "input")
        graph.add_node("b", "nonexistent_type")
        graph.add_edge("a", "b")

        is_valid, errors = self.validator.validate(graph)
        self.assertFalse(is_valid)
        self.assertTrue(any("nonexistent_type" in e.message for e in errors))

    def test_input_node_with_predecessors_warning(self):
        """Test warning for input node with predecessors."""
        graph = WorkflowGraph(name="input_pred")
        graph.add_node("a", "code", {"code": "result = 1"})
        graph.add_node("b", "input")
        graph.add_edge("a", "b")

        is_valid, errors = self.validator.validate(graph)
        warnings = [e for e in errors if e.level == "warning"]
        self.assertTrue(any("input" in e.message.lower() for e in warnings))

    def test_output_node_with_successors_warning(self):
        """Test warning for output node with successors."""
        graph = WorkflowGraph(name="output_succ")
        graph.add_node("a", "output")
        graph.add_node("b", "code", {"code": "result = 1"})
        graph.add_edge("a", "b")

        is_valid, errors = self.validator.validate(graph)
        warnings = [e for e in errors if e.level == "warning"]
        self.assertTrue(any("output" in e.message.lower() for e in warnings))

    def test_conditional_node_single_successor_warning(self):
        """Test warning for conditional node with only one successor."""
        graph = WorkflowGraph(name="single_branch")
        graph.add_node("a", "input")
        graph.add_node("b", "conditional", {"branches": {"yes": "true"}})
        graph.add_node("c", "output")
        graph.add_edge("a", "b")
        graph.add_edge("b", "c")

        is_valid, errors = self.validator.validate(graph)
        warnings = [e for e in errors if e.level == "warning"]
        self.assertTrue(any("conditional" in e.message.lower() for e in warnings))

    def test_disconnected_node_warning(self):
        """Test warning for disconnected nodes."""
        graph = WorkflowGraph(name="disconnected")
        graph.add_node("a", "input")
        graph.add_node("b", "code", {"code": "result = 1"})
        graph.add_node("c", "output")
        graph.add_edge("a", "c")
        # Node 'b' is disconnected

        is_valid, errors = self.validator.validate(graph)
        warnings = [e for e in errors if e.level == "warning"]
        self.assertTrue(any("disconnected" in e.message.lower() for e in warnings))

    def test_loop_without_max_iterations_warning(self):
        """Test warning for loop node without max_iterations."""
        graph = WorkflowGraph(name="loop_no_max")
        graph.add_node("a", "input")
        graph.add_node("b", "loop", {"mode": "while", "condition": "true"})
        graph.add_node("c", "output")
        graph.add_edge("a", "b")
        graph.add_edge("b", "c")

        is_valid, errors = self.validator.validate(graph)
        warnings = [e for e in errors if e.level == "warning"]
        self.assertTrue(any("max_iterations" in e.message for e in warnings))

    def test_no_input_node_info(self):
        """Test info message when no input node is present."""
        graph = WorkflowGraph(name="no_input")
        graph.add_node("a", "code", {"code": "result = 1"})
        graph.add_node("b", "output")
        graph.add_edge("a", "b")

        is_valid, errors = self.validator.validate(graph)
        infos = [e for e in errors if e.level == "info"]
        self.assertTrue(any("input" in e.message.lower() for e in infos))

    def test_no_output_node_info(self):
        """Test info message when no output node is present."""
        graph = WorkflowGraph(name="no_output")
        graph.add_node("a", "input")
        graph.add_node("b", "code", {"code": "result = 1"})
        graph.add_edge("a", "b")

        is_valid, errors = self.validator.validate(graph)
        infos = [e for e in errors if e.level == "info"]
        self.assertTrue(any("output" in e.message.lower() for e in infos))

    def test_multiple_roots_info(self):
        """Test info message for multiple root nodes."""
        graph = WorkflowGraph(name="multi_root")
        graph.add_node("a", "input")
        graph.add_node("b", "input")
        graph.add_node("c", "output")
        graph.add_edge("a", "c")
        graph.add_edge("b", "c")

        is_valid, errors = self.validator.validate(graph)
        infos = [e for e in errors if e.level == "info"]
        self.assertTrue(any("root" in e.message.lower() for e in infos))

    def test_get_errors(self):
        """Test getting errors after validation."""
        graph = WorkflowGraph(name="empty")
        self.validator.validate(graph)
        errors = self.validator.get_errors()

        self.assertTrue(len(errors) > 0)

    def test_get_errors_by_level(self):
        """Test filtering errors by level."""
        graph = self._create_valid_graph()
        self.validator.validate(graph)
        error_errors = self.validator.get_errors_by_level("error")
        warnings = self.validator.get_errors_by_level("warning")

        self.assertEqual(len(error_errors), 0)

    def test_validation_error_repr(self):
        """Test ValidationError string representation."""
        err = ValidationError("Test message", "error", "node_x")
        repr_str = repr(err)

        self.assertIn("ERROR", repr_str)
        self.assertIn("Test message", repr_str)
        self.assertIn("node_x", repr_str)

    def test_validation_error_no_location(self):
        """Test ValidationError without location."""
        err = ValidationError("Simple error", "warning")
        repr_str = repr(err)

        self.assertIn("WARNING", repr_str)
        self.assertIn("Simple error", repr_str)
        self.assertNotIn("[node_x]", repr_str)


if __name__ == "__main__":
    unittest.main()
