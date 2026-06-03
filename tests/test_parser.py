"""Unit tests for the WorkflowParser module.

Tests cover file parsing, content parsing, variable resolution,
syntax validation, and template creation.
"""

import json
import os
import sys
import tempfile
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.parser import WorkflowParser, ParserError


class TestWorkflowParser(unittest.TestCase):
    """Tests for the WorkflowParser class."""

    def setUp(self):
        """Set up test fixtures."""
        self.parser = WorkflowParser()
        self.valid_workflow = {
            "name": "test_workflow",
            "description": "Test workflow description",
            "version": "1.0.0",
            "nodes": {
                "node_a": {
                    "type": "input",
                    "config": {"defaults": {"key": "value"}}
                },
                "node_b": {
                    "type": "output",
                    "config": {"format": "json"}
                }
            },
            "edges": [
                {"from": "node_a", "to": "node_b"}
            ]
        }

    def test_parse_valid_json(self):
        """Test parsing valid JSON content."""
        content = json.dumps(self.valid_workflow)
        graph = self.parser.parse_content(content)

        self.assertEqual(graph.name, "test_workflow")
        self.assertEqual(graph.description, "Test workflow description")
        self.assertEqual(graph.node_count, 2)
        self.assertEqual(graph.edge_count, 1)

    def test_parse_file(self):
        """Test parsing from a file."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False, encoding="utf-8"
        ) as f:
            json.dump(self.valid_workflow, f)
            filepath = f.name

        try:
            graph = self.parser.parse_file(filepath)
            self.assertEqual(graph.name, "test_workflow")
            self.assertEqual(graph.node_count, 2)
        finally:
            os.unlink(filepath)

    def test_parse_nonexistent_file(self):
        """Test parsing a non-existent file raises ParserError."""
        with self.assertRaises(ParserError):
            self.parser.parse_file("/nonexistent/path/workflow.yaml")

    def test_parse_invalid_json(self):
        """Test parsing invalid JSON raises ParserError."""
        with self.assertRaises(ParserError):
            self.parser.parse_content("{invalid json content")

    def test_parse_missing_nodes(self):
        """Test parsing workflow without nodes raises ParserError."""
        workflow = {"name": "no_nodes"}
        with self.assertRaises(ParserError):
            self.parser.parse_content(json.dumps(workflow))

    def test_parse_empty_nodes(self):
        """Test parsing workflow with empty nodes raises ParserError."""
        workflow = {"name": "empty", "nodes": {}}
        with self.assertRaises(ParserError):
            self.parser.parse_content(json.dumps(workflow))

    def test_parse_node_missing_type(self):
        """Test parsing a node without type raises ParserError."""
        workflow = {
            "name": "no_type",
            "nodes": {
                "node_a": {"config": {}}
            }
        }
        with self.assertRaises(ParserError):
            self.parser.parse_content(json.dumps(workflow))

    def test_parse_edges_list_format(self):
        """Test parsing edges in list format."""
        content = json.dumps(self.valid_workflow)
        graph = self.parser.parse_content(content)

        self.assertTrue("node_b" in graph.get_successors("node_a"))

    def test_parse_edges_tuple_format(self):
        """Test parsing edges in tuple format."""
        workflow = dict(self.valid_workflow)
        workflow["edges"] = [["node_a", "node_b"]]
        content = json.dumps(workflow)
        graph = self.parser.parse_content(content)

        self.assertTrue("node_b" in graph.get_successors("node_a"))

    def test_parse_next_syntax(self):
        """Test parsing 'next' field for edges."""
        workflow = {
            "name": "next_test",
            "nodes": {
                "node_a": {"type": "input", "next": "node_b"},
                "node_b": {"type": "output"}
            }
        }
        content = json.dumps(workflow)
        graph = self.parser.parse_content(content)

        self.assertTrue("node_b" in graph.get_successors("node_a"))

    def test_parse_next_list_syntax(self):
        """Test parsing 'next' field with list of targets."""
        workflow = {
            "name": "next_list_test",
            "nodes": {
                "node_a": {"type": "input", "next": ["node_b", "node_c"]},
                "node_b": {"type": "output"},
                "node_c": {"type": "output"}
            }
        }
        content = json.dumps(workflow)
        graph = self.parser.parse_content(content)

        successors = graph.get_successors("node_a")
        self.assertIn("node_b", successors)
        self.assertIn("node_c", successors)

    def test_env_variable_resolution(self):
        """Test environment variable resolution in config."""
        os.environ["TEST_API_KEY"] = "secret123"
        try:
            workflow = {
                "name": "env_test",
                "nodes": {
                    "node_a": {
                        "type": "llm_call",
                        "config": {
                            "api_key": "${env:TEST_API_KEY}"
                        }
                    }
                }
            }
            content = json.dumps(workflow)
            graph = self.parser.parse_content(content)

            node = graph.get_node("node_a")
            self.assertEqual(node["config"]["api_key"], "secret123")
        finally:
            os.environ.pop("TEST_API_KEY", None)

    def test_validate_syntax_valid(self):
        """Test syntax validation of valid workflow."""
        content = json.dumps(self.valid_workflow)
        errors = self.parser.validate_syntax(content)
        self.assertEqual(len(errors), 0)

    def test_validate_syntax_missing_nodes(self):
        """Test syntax validation catches missing nodes field."""
        errors = self.parser.validate_syntax('{"name": "test"}')
        self.assertTrue(any("nodes" in e for e in errors))

    def test_validate_syntax_invalid_json(self):
        """Test syntax validation catches JSON errors."""
        errors = self.parser.validate_syntax("not json")
        self.assertTrue(len(errors) > 0)
        self.assertTrue(any("JSON" in e for e in errors))

    def test_validate_syntax_invalid_edge(self):
        """Test syntax validation catches invalid edge definitions."""
        workflow = {
            "name": "bad_edge",
            "nodes": {"a": {"type": "input"}},
            "edges": [{"from": "a"}]  # missing 'to'
        }
        errors = self.parser.validate_syntax(json.dumps(workflow))
        self.assertTrue(any("missing" in e.lower() for e in errors))

    def test_get_raw_data(self):
        """Test getting raw parsed data."""
        content = json.dumps(self.valid_workflow)
        self.parser.parse_content(content)
        raw = self.parser.get_raw_data()

        self.assertEqual(raw["name"], "test_workflow")
        self.assertIn("nodes", raw)

    def test_create_template(self):
        """Test template creation."""
        template_str = WorkflowParser.create_template(
            name="my_workflow",
            description="A test workflow",
        )
        template_data = json.loads(template_str)

        self.assertEqual(template_data["name"], "my_workflow")
        self.assertEqual(template_data["description"], "A test workflow")
        self.assertIn("nodes", template_data)
        self.assertIn("edges", template_data)

    def test_parse_with_comments(self):
        """Test parsing JSON with comment lines."""
        content = """{
  # This is a comment
  "name": "commented_workflow",
  "nodes": {
    "a": {"type": "input"} # inline comment
  }
}"""
        graph = self.parser.parse_content(content)
        self.assertEqual(graph.name, "commented_workflow")

    def test_parse_metadata(self):
        """Test that workflow metadata is preserved."""
        content = json.dumps(self.valid_workflow)
        graph = self.parser.parse_content(content)

        self.assertEqual(graph._metadata.get("version"), "1.0.0")


if __name__ == "__main__":
    unittest.main()
