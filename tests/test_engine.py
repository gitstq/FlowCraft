"""Unit tests for the WorkflowEngine module.

Tests cover workflow loading, execution, validation, error handling,
retry mechanisms, and result collection.
"""

import json
import os
import sys
import unittest
from unittest.mock import patch

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import WorkflowEngine, EngineError
from core.graph import WorkflowGraph


class TestWorkflowEngine(unittest.TestCase):
    """Tests for the WorkflowEngine class."""

    def setUp(self):
        """Set up test fixtures."""
        self.engine = WorkflowEngine(verbose=False)
        self.simple_workflow = {
            "name": "test_workflow",
            "description": "A simple test workflow",
            "version": "1.0.0",
            "nodes": {
                "input_node": {
                    "type": "input",
                    "config": {"defaults": {"message": "hello"}}
                },
                "output_node": {
                    "type": "output",
                    "config": {"format": "json"}
                }
            },
            "edges": [
                {"from": "input_node", "to": "output_node"}
            ]
        }

    def tearDown(self):
        """Clean up after tests."""
        self.engine.reset()

    def test_engine_initialization(self):
        """Test engine initializes with correct defaults."""
        engine = WorkflowEngine()
        self.assertIsNotNone(engine.engine_id)
        self.assertFalse(engine.verbose)
        self.assertFalse(engine.dry_run)
        self.assertIsNone(engine.graph)
        self.assertIsNone(engine.context)

    def test_engine_initialization_with_options(self):
        """Test engine initialization with custom options."""
        engine = WorkflowEngine(verbose=True, dry_run=True)
        self.assertTrue(engine.verbose)
        self.assertTrue(engine.dry_run)

    def test_load_workflow_from_string(self):
        """Test loading a workflow from a JSON string."""
        content = json.dumps(self.simple_workflow)
        graph = self.engine.load_workflow_from_string(content)

        self.assertIsNotNone(graph)
        self.assertEqual(graph.name, "test_workflow")
        self.assertEqual(graph.node_count, 2)
        self.assertEqual(graph.edge_count, 1)

    def test_load_workflow_invalid_json(self):
        """Test loading invalid JSON raises EngineError."""
        with self.assertRaises(EngineError):
            self.engine.load_workflow_from_string("not valid json {{{")

    def test_load_workflow_missing_nodes(self):
        """Test loading a workflow without nodes raises EngineError."""
        workflow = {"name": "empty", "nodes": {}}
        with self.assertRaises(EngineError):
            self.engine.load_workflow_from_string(json.dumps(workflow))

    def test_run_simple_workflow(self):
        """Test executing a simple workflow."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        result = self.engine.run()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["nodes_executed"], 2)
        self.assertGreater(result["total_duration"], 0)

    def test_run_with_input_data(self):
        """Test running a workflow with custom input data."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        result = self.engine.run(input_data={"message": "custom input"})

        self.assertEqual(result["status"], "success")

    def test_run_with_variables(self):
        """Test running a workflow with initial variables."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        result = self.engine.run(variables={"key": "value"})

        self.assertEqual(result["status"], "success")
        # Verify variable was set in context
        self.assertEqual(self.engine.context.get_variable("key"), "value")

    def test_run_dry_mode(self):
        """Test running in dry-run mode."""
        engine = WorkflowEngine(verbose=False, dry_run=True)
        content = json.dumps(self.simple_workflow)
        engine.load_workflow_from_string(content)
        result = engine.run()

        self.assertEqual(result["status"], "success")
        # In dry mode, nodes should produce dry_run output
        output = engine.get_node_result("output_node")
        self.assertIsNotNone(output)

    def test_validate_valid_workflow(self):
        """Test validating a valid workflow."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        is_valid, errors = self.engine.validate_workflow()

        self.assertTrue(is_valid)

    def test_validate_no_workflow_loaded(self):
        """Test validating when no workflow is loaded."""
        is_valid, errors = self.engine.validate_workflow()
        self.assertFalse(is_valid)

    def test_get_execution_summary(self):
        """Test getting execution summary."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        self.engine.run()

        summary = self.engine.get_execution_summary()
        self.assertEqual(summary["total_nodes"], 2)
        self.assertEqual(summary["successful"], 2)
        self.assertEqual(summary["failed"], 0)

    def test_get_node_result(self):
        """Test getting individual node results."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        self.engine.run()

        input_result = self.engine.get_node_result("input_node")
        self.assertIsNotNone(input_result)
        self.assertIn("data", input_result)

    def test_reset_engine(self):
        """Test resetting the engine state."""
        content = json.dumps(self.simple_workflow)
        self.engine.load_workflow_from_string(content)
        self.engine.run()

        self.engine.reset()
        self.assertIsNone(self.engine.graph)
        self.assertIsNone(self.engine.context)

    def test_run_without_loading_raises_error(self):
        """Test that running without loading a workflow raises EngineError."""
        with self.assertRaises(EngineError):
            self.engine.run()

    def test_progress_bar_format(self):
        """Test progress bar formatting."""
        bar = WorkflowEngine._format_progress(0, 4)
        self.assertIn("[", bar)
        self.assertIn("]", bar)
        self.assertIn("0/4", bar)

        bar = WorkflowEngine._format_progress(4, 4)
        self.assertIn("4/4", bar)

    def test_run_complex_workflow(self):
        """Test running a workflow with multiple node types."""
        workflow = {
            "name": "complex_test",
            "version": "1.0.0",
            "nodes": {
                "input": {"type": "input", "config": {"defaults": {"x": 10}}},
                "process": {
                    "type": "code",
                    "config": {
                        "code": "result = input.get('x', 0) * 2"
                    }
                },
                "output": {"type": "output", "config": {"format": "json"}}
            },
            "edges": [
                {"from": "input", "to": "process"},
                {"from": "process", "to": "output"}
            ]
        }
        content = json.dumps(workflow)
        self.engine.load_workflow_from_string(content)
        result = self.engine.run()

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["nodes_executed"], 3)

    def test_engine_repr(self):
        """Test engine string representation."""
        engine = WorkflowEngine()
        repr_str = repr(engine)
        self.assertIn("WorkflowEngine", repr_str)
        self.assertIn(engine.engine_id, repr_str)


if __name__ == "__main__":
    unittest.main()
