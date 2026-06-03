"""Unit tests for the built-in node types.

Tests cover all 14 node types: InputNode, OutputNode, LLMCallNode,
PromptNode, HTTPNode, CodeNode, TransformNode, FilterNode, MergeNode,
SplitNode, ConditionalNode, LoopNode, ParallelNode, and DelayNode.
"""

import json
import os
import sys
import unittest

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.nodes import (
    BaseNode,
    InputNode,
    OutputNode,
    LLMCallNode,
    PromptNode,
    HTTPNode,
    CodeNode,
    TransformNode,
    FilterNode,
    MergeNode,
    SplitNode,
    ConditionalNode,
    LoopNode,
    ParallelNode,
    DelayNode,
    NodeError,
    create_node,
    get_available_node_types,
    NODE_REGISTRY,
)


class TestBaseNode(unittest.TestCase):
    """Tests for the BaseNode class."""

    def test_base_node_cannot_execute(self):
        """Test that BaseNode.execute raises NotImplementedError."""
        node = BaseNode("test", {})
        with self.assertRaises(NotImplementedError):
            node.execute()

    def test_base_node_set_get_input(self):
        """Test setting and getting input data."""
        node = InputNode("test")
        node.set_input({"key": "value"})
        # Input is stored internally
        self.assertEqual(node._input_data, {"key": "value"})

    def test_base_node_repr(self):
        """Test node string representation."""
        node = InputNode("my_node")
        repr_str = repr(node)
        self.assertIn("my_node", repr_str)
        self.assertIn("InputNode", repr_str)


class TestInputNode(unittest.TestCase):
    """Tests for the InputNode class."""

    def test_input_node_execute(self):
        """Test basic input node execution."""
        node = InputNode("input", {"defaults": {"x": 10}})
        node.set_input({"y": 20})
        result = node.execute()

        self.assertIn("data", result)
        self.assertEqual(result["data"]["x"], 10)
        self.assertEqual(result["data"]["y"], 20)

    def test_input_node_defaults_only(self):
        """Test input node with only defaults."""
        node = InputNode("input", {"defaults": {"msg": "hello"}})
        result = node.execute()

        self.assertEqual(result["data"]["msg"], "hello")

    def test_input_node_empty(self):
        """Test input node with no input or defaults."""
        node = InputNode("input")
        result = node.execute()

        self.assertEqual(result["data"], {})


class TestOutputNode(unittest.TestCase):
    """Tests for the OutputNode class."""

    def test_output_node_json_format(self):
        """Test output node with JSON format."""
        node = OutputNode("output", {"format": "json"})
        node.set_input({"data": {"key": "value"}})
        result = node.execute()

        self.assertIn("result", result)
        parsed = json.loads(result["result"])
        self.assertEqual(parsed["key"], "value")

    def test_output_node_text_format(self):
        """Test output node with text format."""
        node = OutputNode("output", {"format": "text"})
        node.set_input({"data": {"key": "value"}})
        result = node.execute()

        self.assertIsInstance(result["result"], str)

    def test_output_node_raw_format(self):
        """Test output node with raw format."""
        node = OutputNode("output", {"format": "raw"})
        node.set_input({"data": {"key": "value"}})
        result = node.execute()

        self.assertEqual(result["result"], {"key": "value"})

    def test_output_node_with_filter(self):
        """Test output node with key filtering."""
        node = OutputNode("output", {"filter": ["a"]})
        node.set_input({"data": {"a": 1, "b": 2, "c": 3}})
        result = node.execute()

        self.assertEqual(result["result"], {"a": 1})


class TestLLMCallNode(unittest.TestCase):
    """Tests for the LLMCallNode class."""

    def test_llm_call_with_mock(self):
        """Test LLM call with mock response."""
        node = LLMCallNode("llm", {
            "model": "gpt-4",
            "mock_response": "Hello!"
        })
        node.set_input({"prompt": "Say hello"})
        result = node.execute()

        self.assertEqual(result["response"], "Hello!")
        self.assertEqual(result["model"], "gpt-4")

    def test_llm_call_without_mock(self):
        """Test LLM call without mock response (simulated)."""
        node = LLMCallNode("llm", {"model": "gpt-4"})
        node.set_input({"prompt": "Test prompt"})
        result = node.execute()

        self.assertIn("response", result)
        self.assertIn("Simulated", result["response"])
        self.assertIn("tokens_used", result)

    def test_llm_call_variable_substitution(self):
        """Test LLM call with variable substitution in prompt."""
        node = LLMCallNode("llm", {"mock_response": "Done"})
        node.set_input({
            "prompt": "Process ${item}",
            "variables": {"item": "data123"}
        })
        result = node.execute()

        self.assertEqual(result["response"], "Done")

    def test_llm_call_temperature_config(self):
        """Test LLM call respects temperature config."""
        node = LLMCallNode("llm", {
            "temperature": 0.0,
            "max_tokens": 500,
        })
        node.set_input({"prompt": "Test"})
        result = node.execute()

        self.assertEqual(result["metadata"]["temperature"], 0.0)
        self.assertEqual(result["metadata"]["max_tokens"], 500)


class TestPromptNode(unittest.TestCase):
    """Tests for the PromptNode class."""

    def test_prompt_template_substitution(self):
        """Test prompt template variable substitution."""
        node = PromptNode("prompt", {
            "template": "Hello ${name}, welcome to ${place}!"
        })
        node.set_input({"variables": {"name": "Alice", "place": "Wonderland"}})
        result = node.execute()

        self.assertEqual(result["prompt"], "Hello Alice, welcome to Wonderland!")

    def test_prompt_with_context(self):
        """Test prompt with additional context."""
        node = PromptNode("prompt", {
            "template": "Analyze: ${topic}",
        })
        node.set_input({
            "variables": {"topic": "AI"},
            "context": "Additional background info"
        })
        result = node.execute()

        self.assertIn("Analyze: AI", result["prompt"])
        self.assertIn("Additional background info", result["prompt"])

    def test_prompt_system_template(self):
        """Test system prompt template."""
        node = PromptNode("prompt", {
            "template": "User query",
            "system_template": "You are a ${role} assistant."
        })
        node.set_input({"variables": {"role": "helpful"}})
        result = node.execute()

        self.assertEqual(result["system_prompt"], "You are a helpful assistant.")


class TestCodeNode(unittest.TestCase):
    """Tests for the CodeNode class."""

    def test_code_execution(self):
        """Test basic code execution."""
        node = CodeNode("code", {
            "code": "result = input.get('x', 0) * 2 + input.get('y', 0)"
        })
        node.set_input({"x": 5, "y": 3})
        result = node.execute()

        self.assertEqual(result["result"], 13)

    def test_code_execution_error(self):
        """Test code execution with error."""
        node = CodeNode("code", {
            "code": "raise ValueError('test error')"
        })
        result = node.execute()

        self.assertIsNone(result["result"])
        self.assertIn("Error", result["stderr"])

    def test_code_validate_config(self):
        """Test code node config validation."""
        node = CodeNode("code", {})
        errors = node.validate_config()
        self.assertTrue(len(errors) > 0)
        self.assertIn("code", errors[0])

    def test_code_with_valid_config(self):
        """Test code node with valid config."""
        node = CodeNode("code", {"code": "result = 42"})
        errors = node.validate_config()
        self.assertEqual(len(errors), 0)


class TestTransformNode(unittest.TestCase):
    """Tests for the TransformNode class."""

    def test_transform_field_mapping(self):
        """Test field mapping transformation."""
        node = TransformNode("transform", {
            "mapping": {
                "new_name": "$.old_name",
                "static": "fixed_value"
            }
        })
        node.set_input({"data": {"old_name": "Alice", "extra": "ignored"}})
        result = node.execute()

        self.assertEqual(result["result"]["new_name"], "Alice")
        self.assertEqual(result["result"]["static"], "fixed_value")

    def test_transform_rename_operation(self):
        """Test rename operation."""
        node = TransformNode("transform", {
            "operations": [{"type": "rename", "from": "old", "to": "new"}]
        })
        node.set_input({"data": {"old": "value"}})
        result = node.execute()

        self.assertNotIn("old", result["result"])
        self.assertEqual(result["result"]["new"], "value")

    def test_transform_delete_operation(self):
        """Test delete operation."""
        node = TransformNode("transform", {
            "operations": [{"type": "delete", "keys": ["remove_me"]}]
        })
        node.set_input({"data": {"keep": "yes", "remove_me": "no"}})
        result = node.execute()

        self.assertNotIn("remove_me", result["result"])
        self.assertEqual(result["result"]["keep"], "yes")

    def test_transform_uppercase_operation(self):
        """Test uppercase operation."""
        node = TransformNode("transform", {
            "operations": [{"type": "uppercase"}]
        })
        node.set_input({"data": "hello world"})
        result = node.execute()

        self.assertEqual(result["result"], "HELLO WORLD")

    def test_transform_sort_operation(self):
        """Test sort operation."""
        node = TransformNode("transform", {
            "operations": [{"type": "sort", "key": "value", "reverse": True}]
        })
        node.set_input({"data": [
            {"value": 1}, {"value": 3}, {"value": 2}
        ]})
        result = node.execute()

        self.assertEqual(result["result"][0]["value"], 3)

    def test_transform_flatten_operation(self):
        """Test flatten operation."""
        node = TransformNode("transform", {
            "operations": [{"type": "flatten"}]
        })
        node.set_input({"data": [[1, 2], [3, 4], [5]]})
        result = node.execute()

        self.assertEqual(result["result"], [1, 2, 3, 4, 5])


class TestFilterNode(unittest.TestCase):
    """Tests for the FilterNode class."""

    def test_filter_eq(self):
        """Test equality filter."""
        node = FilterNode("filter", {
            "field": "status",
            "operator": "eq",
            "value": "active"
        })
        data = [
            {"name": "a", "status": "active"},
            {"name": "b", "status": "inactive"},
            {"name": "c", "status": "active"},
        ]
        node.set_input({"data": data})
        result = node.execute()

        self.assertEqual(result["count"], 2)
        self.assertEqual(result["matched"][0]["name"], "a")

    def test_filter_gte(self):
        """Test greater-than-or-equal filter."""
        node = FilterNode("filter", {
            "field": "score",
            "operator": "gte",
            "value": 85
        })
        data = [
            {"score": 90}, {"score": 80}, {"score": 85}
        ]
        node.set_input({"data": data})
        result = node.execute()

        self.assertEqual(result["count"], 2)

    def test_filter_contains(self):
        """Test contains filter."""
        node = FilterNode("filter", {
            "field": "name",
            "operator": "contains",
            "value": "ice"
        })
        data = [
            {"name": "Alice"}, {"name": "Bob"}, {"name": "Justice"}
        ]
        node.set_input({"data": data})
        result = node.execute()

        self.assertEqual(result["count"], 2)

    def test_filter_non_list_input(self):
        """Test filter with non-list input (auto-wraps)."""
        node = FilterNode("filter", {
            "operator": "eq",
            "value": "hello"
        })
        node.set_input({"data": "hello"})
        result = node.execute()

        self.assertEqual(result["count"], 1)


class TestMergeNode(unittest.TestCase):
    """Tests for the MergeNode class."""

    def test_merge_concat(self):
        """Test concat merge strategy."""
        node = MergeNode("merge", {"strategy": "concat"})
        node.set_input({"sources": [[1, 2], [3, 4], [5]]})
        result = node.execute()

        self.assertEqual(result["result"], [1, 2, 3, 4, 5])

    def test_merge_deep_merge(self):
        """Test deep merge strategy."""
        node = MergeNode("merge", {"strategy": "deep_merge"})
        node.set_input({"sources": [
            {"a": 1, "b": 2},
            {"b": 3, "c": 4},
        ]})
        result = node.execute()

        self.assertEqual(result["result"]["a"], 1)
        self.assertEqual(result["result"]["b"], 3)
        self.assertEqual(result["result"]["c"], 4)

    def test_merge_zip(self):
        """Test zip merge strategy."""
        node = MergeNode("merge", {"strategy": "zip"})
        node.set_input({"sources": [[1, 2, 3], ["a", "b", "c"]]})
        result = node.execute()

        self.assertEqual(len(result["result"]), 3)
        self.assertEqual(result["result"][0]["source_0"], 1)
        self.assertEqual(result["result"][0]["source_1"], "a")

    def test_merge_empty_sources(self):
        """Test merge with no sources."""
        node = MergeNode("merge", {"strategy": "concat"})
        node.set_input({"sources": []})
        result = node.execute()

        self.assertIsNone(result["result"])


class TestSplitNode(unittest.TestCase):
    """Tests for the SplitNode class."""

    def test_split_chunk(self):
        """Test chunk split strategy."""
        node = SplitNode("split", {"strategy": "chunk", "size": 2})
        node.set_input({"data": [1, 2, 3, 4, 5]})
        result = node.execute()

        self.assertEqual(result["count"], 3)
        self.assertEqual(result["parts"][0], [1, 2])
        self.assertEqual(result["parts"][1], [3, 4])
        self.assertEqual(result["parts"][2], [5])

    def test_split_separator(self):
        """Test separator split strategy."""
        node = SplitNode("split", {"strategy": "separator", "separator": ","})
        node.set_input({"data": "a,b,c,d"})
        result = node.execute()

        self.assertEqual(result["parts"], ["a", "b", "c", "d"])

    def test_split_parts(self):
        """Test parts split strategy."""
        node = SplitNode("split", {"strategy": "parts", "parts": 3})
        node.set_input({"data": list(range(10))})
        result = node.execute()

        self.assertTrue(result["count"] >= 3)


class TestConditionalNode(unittest.TestCase):
    """Tests for the ConditionalNode class."""

    def test_conditional_true_branch(self):
        """Test conditional with true condition."""
        node = ConditionalNode("cond", {
            "branches": {
                "positive": "score >= 90",
                "negative": "score < 50"
            },
            "default": "neutral"
        })
        node.set_input({"data": {"score": 95}})
        result = node.execute()

        self.assertEqual(result["branch"], "positive")
        self.assertTrue(result["condition_result"])

    def test_conditional_default_branch(self):
        """Test conditional falling to default."""
        node = ConditionalNode("cond", {
            "branches": {
                "high": "value >= 100",
                "low": "value <= 0"
            },
            "default": "normal"
        })
        node.set_input({"data": {"value": 50}})
        result = node.execute()

        self.assertEqual(result["branch"], "normal")
        self.assertFalse(result["condition_result"])

    def test_conditional_bool_condition(self):
        """Test conditional with boolean condition."""
        node = ConditionalNode("cond", {
            "branches": {
                "yes": True,
            },
            "default": "no"
        })
        result = node.execute()

        self.assertEqual(result["branch"], "yes")

    def test_conditional_with_context(self):
        """Test conditional with context variables."""
        node = ConditionalNode("cond", {
            "branches": {
                "pass": "status == active"
            },
            "default": "fail"
        })
        node.set_input({"data": {}})
        result = node.execute(context={"status": "active"})

        self.assertEqual(result["branch"], "pass")


class TestLoopNode(unittest.TestCase):
    """Tests for the LoopNode class."""

    def test_loop_for_each(self):
        """Test for-each loop mode."""
        node = LoopNode("loop", {"mode": "for_each"})
        node.set_input({"data": ["a", "b", "c"]})
        result = node.execute()

        self.assertEqual(result["iterations"], 3)
        self.assertEqual(len(result["results"]), 3)
        self.assertEqual(result["results"][0]["item"], "a")

    def test_loop_repeat(self):
        """Test repeat loop mode."""
        node = LoopNode("loop", {"mode": "repeat", "count": 5})
        result = node.execute()

        self.assertEqual(result["iterations"], 5)

    def test_loop_max_iterations(self):
        """Test loop max_iterations limit."""
        node = LoopNode("loop", {"mode": "repeat", "count": 100, "max_iterations": 3})
        result = node.execute()

        self.assertEqual(result["iterations"], 3)

    def test_loop_while_true(self):
        """Test while loop with true condition."""
        node = LoopNode("loop", {
            "mode": "while",
            "condition": "continue",
            "max_iterations": 5
        })
        node.set_input({"variables": {"continue": True}})
        result = node.execute()

        self.assertEqual(result["iterations"], 5)

    def test_loop_while_false(self):
        """Test while loop with false condition."""
        node = LoopNode("loop", {
            "mode": "while",
            "condition": "stop"
        })
        result = node.execute()

        self.assertEqual(result["iterations"], 0)


class TestParallelNode(unittest.TestCase):
    """Tests for the ParallelNode class."""

    def test_parallel_execution(self):
        """Test parallel node execution."""
        node = ParallelNode("parallel", {
            "branches": [
                {"name": "branch_a"},
                {"name": "branch_b"},
                {"name": "branch_c"},
            ]
        })
        node.set_input({"data": {"key": "value"}})
        result = node.execute()

        self.assertEqual(result["successful"], 3)
        self.assertEqual(result["failed"], 0)
        self.assertEqual(len(result["results"]), 3)

    def test_parallel_empty_branches(self):
        """Test parallel node with no branches."""
        node = ParallelNode("parallel", {"branches": []})
        result = node.execute()

        self.assertEqual(result["successful"], 0)


class TestDelayNode(unittest.TestCase):
    """Tests for the DelayNode class."""

    def test_delay_zero(self):
        """Test delay with zero seconds."""
        node = DelayNode("delay", {"seconds": 0})
        node.set_input({"data": "preserved"})
        result = node.execute()

        self.assertEqual(result["data"], "preserved")
        self.assertEqual(result["delay_seconds"], 0)

    def test_delay_milliseconds(self):
        """Test delay with milliseconds."""
        node = DelayNode("delay", {"milliseconds": 10})
        result = node.execute()

        self.assertGreaterEqual(result["delay_seconds"], 0.01)


class TestNodeFactory(unittest.TestCase):
    """Tests for the node factory functions."""

    def test_create_known_node(self):
        """Test creating a known node type."""
        node = create_node("input", "my_input", {"defaults": {}})
        self.assertIsInstance(node, InputNode)
        self.assertEqual(node.node_id, "my_input")

    def test_create_unknown_node_raises_error(self):
        """Test creating an unknown node type raises NodeError."""
        with self.assertRaises(NodeError):
            create_node("nonexistent_type", "test")

    def test_get_available_node_types(self):
        """Test listing available node types."""
        types = get_available_node_types()
        self.assertGreaterEqual(len(types), 14)

        type_names = [t["type"] for t in types]
        self.assertIn("input", type_names)
        self.assertIn("output", type_names)
        self.assertIn("llm_call", type_names)
        self.assertIn("code", type_names)

    def test_node_registry_completeness(self):
        """Test that all expected node types are registered."""
        expected_types = {
            "input", "output", "llm_call", "prompt", "http",
            "code", "transform", "filter", "merge", "split",
            "conditional", "loop", "parallel", "delay"
        }
        self.assertEqual(set(NODE_REGISTRY.keys()), expected_types)


if __name__ == "__main__":
    unittest.main()
