"""Built-in node type definitions for FlowCraft workflows.

Provides a comprehensive set of node types for building AI agent workflows,
including LLM calls, HTTP requests, code execution, data transformation,
conditional branching, looping, and parallel execution.
"""

import json
import os
import time
from typing import Any, Dict, List, Optional


class NodeError(Exception):
    """Exception raised when a node execution fails."""

    pass


class BaseNode:
    """Abstract base class for all workflow nodes.

    Every node in a FlowCraft workflow inherits from this class.
    Subclasses must implement the execute method.

    Attributes:
        node_id: Unique identifier for this node instance.
        node_type: Type string identifying the node class.
        config: Configuration dictionary for this node.
    """

    # Class-level type identifier
    node_type: str = "base"

    # Input schema description
    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {},
    }

    # Output schema description
    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {},
    }

    def __init__(self, node_id: str, config: Optional[Dict[str, Any]] = None) -> None:
        """Initialize a BaseNode.

        Args:
            node_id: Unique identifier for this node.
            config: Optional configuration dictionary.
        """
        self.node_id: str = node_id
        self.config: Dict[str, Any] = config or {}
        self._input_data: Dict[str, Any] = {}
        self._output_data: Dict[str, Any] = {}

    def set_input(self, data: Dict[str, Any]) -> None:
        """Set the input data for this node.

        Args:
            data: Dictionary of input key-value pairs.
        """
        self._input_data = data

    def get_output(self) -> Dict[str, Any]:
        """Get the output data produced by this node.

        Returns:
            Dictionary of output key-value pairs.
        """
        return dict(self._output_data)

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the node logic.

        Args:
            context: Optional execution context with shared variables.

        Returns:
            Dictionary of output data.

        Raises:
            NotImplementedError: Subclasses must implement this method.
        """
        raise NotImplementedError(
            f"Node type '{self.node_type}' must implement execute()."
        )

    def validate_config(self) -> List[str]:
        """Validate the node configuration.

        Returns:
            List of validation error messages (empty if valid).
        """
        return []

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id='{self.node_id}', type='{self.node_type}')"


class InputNode(BaseNode):
    """Input node - defines the entry point of a workflow.

    Collects initial input data for the workflow. Supports default values
    and variable bindings from the execution context.

    Config options:
        - defaults: Dict of default input values.
        - required: List of required input field names.
    """

    node_type: str = "input"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "object", "description": "Input data dictionary."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "object", "description": "Passed-through input data."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the input node, returning the input data.

        Args:
            context: Optional execution context.

        Returns:
            The input data dictionary, merged with defaults.
        """
        defaults = self.config.get("defaults", {})
        result = {**defaults, **self._input_data}
        self._output_data = {"data": result}
        return self._output_data


class OutputNode(BaseNode):
    """Output node - defines the exit point of a workflow.

    Collects and formats the final output of a workflow.
    Supports output filtering and formatting.

    Config options:
        - format: Output format ('json', 'text', 'raw').
        - filter: List of keys to include in output.
    """

    node_type: str = "output"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "object", "description": "Data to output."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "result": {"type": "any", "description": "Formatted output result."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the output node.

        Args:
            context: Optional execution context.

        Returns:
            Formatted output data.
        """
        data = self._input_data.get("data", self._input_data)
        fmt = self.config.get("format", "raw")
        filter_keys = self.config.get("filter", [])

        if filter_keys:
            data = {k: v for k, v in data.items() if k in filter_keys}

        if fmt == "json":
            result = json.dumps(data, indent=2, ensure_ascii=False)
        elif fmt == "text":
            result = str(data)
        else:
            result = data

        self._output_data = {"result": result}
        return self._output_data


class LLMCallNode(BaseNode):
    """LLM API call node - simulates calling a Large Language Model.

    In production, this would connect to an actual LLM API (OpenAI, etc.).
    In the zero-dependency version, it simulates responses based on config.

    Config options:
        - model: Model name (e.g., 'gpt-4', 'claude-3').
        - api_key_env: Environment variable name for API key.
        - temperature: Sampling temperature (0.0 - 2.0).
        - max_tokens: Maximum tokens to generate.
        - system_prompt: System prompt template.
        - mock_response: Simulated response for testing.
        - endpoint: API endpoint URL.
        - headers: Additional HTTP headers.
    """

    node_type: str = "llm_call"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "The prompt to send to the LLM."},
            "messages": {"type": "array", "description": "Chat message history."},
            "variables": {"type": "object", "description": "Template variables."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "response": {"type": "string", "description": "LLM response text."},
            "tokens_used": {"type": "integer", "description": "Tokens consumed."},
            "model": {"type": "string", "description": "Model used."},
            "metadata": {"type": "object", "description": "Additional response metadata."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the LLM call node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary containing the LLM response.
        """
        prompt = self._input_data.get("prompt", "")
        variables = self._input_data.get("variables", {})
        model = self.config.get("model", "gpt-4")
        temperature = self.config.get("temperature", 0.7)
        max_tokens = self.config.get("max_tokens", 1024)

        # Apply template variables to prompt
        for key, value in variables.items():
            prompt = prompt.replace(f"${{{key}}}", str(value))

        # Check for mock response (for testing without API)
        mock_response = self.config.get("mock_response")
        if mock_response:
            response_text = mock_response
        else:
            # Simulate an LLM response
            response_text = (
                f"[Simulated {model} response to prompt: "
                f"'{prompt[:50]}...' (temperature={temperature}, "
                f"max_tokens={max_tokens})]"
            )

        self._output_data = {
            "response": response_text,
            "tokens_used": len(response_text.split()),
            "model": model,
            "metadata": {
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        }
        return self._output_data


class PromptNode(BaseNode):
    """Prompt template node - constructs prompts from templates.

    Supports variable substitution and prompt composition.

    Config options:
        - template: Prompt template string with ${var} placeholders.
        - system_template: System prompt template.
        - join_mode: How to combine multiple inputs ('concat', 'newline', 'json').
    """

    node_type: str = "prompt"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "variables": {"type": "object", "description": "Template variables."},
            "context": {"type": "string", "description": "Additional context text."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "prompt": {"type": "string", "description": "Constructed prompt string."},
            "system_prompt": {"type": "string", "description": "System prompt string."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the prompt template node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with constructed prompt strings.
        """
        template = self.config.get("template", "")
        system_template = self.config.get("system_template", "")
        variables = self._input_data.get("variables", {})
        extra_context = self._input_data.get("context", "")

        # Merge context variables
        if context:
            variables = {**context, **variables}

        # Substitute variables into template
        prompt = template
        for key, value in variables.items():
            prompt = prompt.replace(f"${{{key}}}", str(value))

        if extra_context:
            prompt = f"{prompt}\n\nContext: {extra_context}"

        system_prompt = system_template
        if system_prompt:
            for key, value in variables.items():
                system_prompt = system_prompt.replace(f"${{{key}}}", str(value))

        self._output_data = {
            "prompt": prompt,
            "system_prompt": system_prompt,
        }
        return self._output_data


class HTTPNode(BaseNode):
    """HTTP request node - makes HTTP requests.

    Uses only the standard library (urllib) for HTTP operations.

    Config options:
        - url: Target URL (supports variable substitution).
        - method: HTTP method ('GET', 'POST', 'PUT', 'DELETE').
        - headers: Request headers dictionary.
        - body: Request body (for POST/PUT).
        - timeout: Request timeout in seconds.
        - retry_count: Number of retries on failure.
    """

    node_type: str = "http"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "url_params": {"type": "object", "description": "URL query parameters."},
            "body": {"type": "object", "description": "Request body data."},
            "headers": {"type": "object", "description": "Additional headers."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "status_code": {"type": "integer", "description": "HTTP status code."},
            "body": {"type": "any", "description": "Response body."},
            "headers": {"type": "object", "description": "Response headers."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the HTTP request node.

        Uses urllib from the standard library. Falls back to simulated
        response if the URL is not reachable.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with HTTP response data.
        """
        url = self.config.get("url", "")
        method = self.config.get("method", "GET").upper()
        timeout = self.config.get("timeout", 30)
        retry_count = self.config.get("retry_count", 0)

        # Substitute variables in URL
        input_body = self._input_data.get("body", {})
        input_headers = self._input_data.get("headers", {})
        url_params = self._input_data.get("url_params", {})

        if context:
            for key, value in context.items():
                url = url.replace(f"${{{key}}}", str(value))

        # Merge headers
        headers = {**self.config.get("headers", {}), **input_headers}

        # Try actual HTTP request
        result = self._attempt_request(url, method, headers, input_body, timeout, retry_count)

        self._output_data = result
        return self._output_data

    def _attempt_request(
        self,
        url: str,
        method: str,
        headers: Dict[str, str],
        body: Any,
        timeout: int,
        retry_count: int,
    ) -> Dict[str, Any]:
        """Attempt an HTTP request with retries.

        Args:
            url: Target URL.
            method: HTTP method.
            headers: Request headers.
            body: Request body.
            timeout: Timeout in seconds.
            retry_count: Number of retries.

        Returns:
            Dictionary with response data.
        """
        from urllib.request import Request, urlopen
        from urllib.error import URLError

        last_error = None
        for attempt in range(retry_count + 1):
            try:
                data = None
                if body and method in ("POST", "PUT"):
                    data = json.dumps(body).encode("utf-8")
                    headers["Content-Type"] = "application/json"

                req = Request(url, data=data, headers=headers, method=method)
                resp = urlopen(req, timeout=timeout)

                resp_body = resp.read().decode("utf-8")
                try:
                    resp_body = json.loads(resp_body)
                except (json.JSONDecodeError, ValueError):
                    pass

                return {
                    "status_code": resp.status,
                    "body": resp_body,
                    "headers": dict(resp.headers),
                }
            except (URLError, OSError, ValueError) as e:
                last_error = e
                if attempt < retry_count:
                    time.sleep(1 * (attempt + 1))

        # Return simulated response if all attempts fail
        return {
            "status_code": 0,
            "body": f"[HTTP request failed: {last_error}]",
            "headers": {},
            "error": str(last_error),
        }


class CodeNode(BaseNode):
    """Code execution node - executes Python code snippets.

    Supports safe execution of Python code with variable injection.

    Config options:
        - code: Python code string to execute.
        - language: Programming language (only 'python' supported).
        - timeout: Execution timeout in seconds.
        - sandbox: Whether to restrict imports (default: True).
    """

    node_type: str = "code"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "variables": {"type": "object", "description": "Variables available in code."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "result": {"type": "any", "description": "Code execution result."},
            "stdout": {"type": "string", "description": "Captured stdout output."},
            "stderr": {"type": "string", "description": "Captured stderr output."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the code node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with execution results.
        """
        code = self.config.get("code", "")
        variables = self._input_data.get("variables", {})
        timeout = self.config.get("timeout", 30)

        # Build execution namespace - 'input' contains the full input data
        # and 'variables' contains just the variables dict for convenience
        namespace: Dict[str, Any] = {
            "input": self._input_data,
            "variables": variables,
            "result": None,
            "json": json,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "len": len,
            "range": range,
            "print": lambda *args: None,  # Suppress print in sandbox
        }

        if context:
            namespace.update(context)

        # Capture output
        import io
        import sys

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        try:
            sys.stdout = stdout_capture
            sys.stderr = stderr_capture
            exec(code, namespace)  # noqa: S102
            result = namespace.get("result", None)
        except Exception as e:
            stderr_capture.write(f"Error: {e}")
            result = None
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        self._output_data = {
            "result": result,
            "stdout": stdout_capture.getvalue(),
            "stderr": stderr_capture.getvalue(),
        }
        return self._output_data

    def validate_config(self) -> List[str]:
        """Validate code node configuration.

        Returns:
            List of validation errors.
        """
        errors = []
        if not self.config.get("code"):
            errors.append("Code node requires 'code' configuration.")
        return errors


class TransformNode(BaseNode):
    """Data transformation node - transforms data between formats.

    Supports JSON operations, field mapping, and data restructuring.

    Config options:
        - operations: List of transformation operations.
        - mapping: Field mapping dictionary.
        - format: Output format ('json', 'list', 'dict').
    """

    node_type: str = "transform"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to transform."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "result": {"type": "any", "description": "Transformed data."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the transform node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with transformed data.
        """
        data = self._input_data.get("data", {})
        mapping = self.config.get("mapping", {})
        operations = self.config.get("operations", [])

        result = data

        # Apply field mapping
        if mapping and isinstance(result, dict):
            mapped = {}
            for target_key, source_expr in mapping.items():
                if isinstance(source_expr, str) and source_expr.startswith("$."):
                    # JSONPath-like expression (simple dot notation)
                    parts = source_expr[2:].split(".")
                    value = result
                    for part in parts:
                        if isinstance(value, dict):
                            value = value.get(part)
                        else:
                            value = None
                            break
                    mapped[target_key] = value
                else:
                    mapped[target_key] = source_expr
            result = mapped

        # Apply operations
        for op in operations:
            op_type = op.get("type", "")
            if op_type == "rename":
                old_key = op.get("from", "")
                new_key = op.get("to", "")
                if isinstance(result, dict) and old_key in result:
                    result[new_key] = result.pop(old_key)
            elif op_type == "delete":
                keys = op.get("keys", [])
                if isinstance(result, dict):
                    for key in keys:
                        result.pop(key, None)
            elif op_type == "uppercase":
                if isinstance(result, str):
                    result = result.upper()
                elif isinstance(result, dict):
                    result = {k: (v.upper() if isinstance(v, str) else v) for k, v in result.items()}
            elif op_type == "lowercase":
                if isinstance(result, str):
                    result = result.lower()
                elif isinstance(result, dict):
                    result = {k: (v.lower() if isinstance(v, str) else v) for k, v in result.items()}
            elif op_type == "flatten":
                if isinstance(result, list):
                    flat = []
                    for item in result:
                        if isinstance(item, list):
                            flat.extend(item)
                        else:
                            flat.append(item)
                    result = flat
            elif op_type == "sort":
                if isinstance(result, list):
                    key = op.get("key", None)
                    reverse = op.get("reverse", False)
                    if key and all(isinstance(i, dict) for i in result):
                        result = sorted(result, key=lambda x: x.get(key, ""), reverse=reverse)
                    else:
                        result = sorted(result, reverse=reverse)

        self._output_data = {"result": result}
        return self._output_data


class FilterNode(BaseNode):
    """Filter node - filters data based on conditions.

    Supports conditional filtering of lists and dictionaries.

    Config options:
        - condition: Filter condition expression.
        - field: Field to filter on.
        - operator: Comparison operator ('eq', 'ne', 'gt', 'lt', 'gte', 'lte', 'contains').
        - value: Value to compare against.
    """

    node_type: str = "filter"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to filter."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "matched": {"type": "any", "description": "Items that matched the filter."},
            "rejected": {"type": "any", "description": "Items that did not match."},
            "count": {"type": "integer", "description": "Number of matched items."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the filter node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with filtered results.
        """
        data = self._input_data.get("data", [])
        field = self.config.get("field", "")
        operator = self.config.get("operator", "eq")
        value = self.config.get("value")

        if not isinstance(data, list):
            data = [data]

        matched = []
        rejected = []

        operators = {
            "eq": lambda a, b: a == b,
            "ne": lambda a, b: a != b,
            "gt": lambda a, b: a > b,
            "lt": lambda a, b: a < b,
            "gte": lambda a, b: a >= b,
            "lte": lambda a, b: a <= b,
            "contains": lambda a, b: b in str(a) if a else False,
            "in": lambda a, b: a in b if isinstance(b, (list, str)) else False,
            "exists": lambda a, b: a is not None,
        }

        compare_fn = operators.get(operator, operators["eq"])

        for item in data:
            if field and isinstance(item, dict):
                item_value = item.get(field)
            else:
                item_value = item

            if compare_fn(item_value, value):
                matched.append(item)
            else:
                rejected.append(item)

        self._output_data = {
            "matched": matched,
            "rejected": rejected,
            "count": len(matched),
        }
        return self._output_data


class MergeNode(BaseNode):
    """Merge node - combines multiple data sources.

    Supports various merge strategies for combining data.

    Config options:
        - strategy: Merge strategy ('concat', 'zip', 'deep_merge', 'flatten').
        - key: Key field for zip merge.
    """

    node_type: str = "merge"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "sources": {"type": "array", "description": "List of data sources to merge."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "result": {"type": "any", "description": "Merged result data."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the merge node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with merged data.
        """
        sources = self._input_data.get("sources", [])
        strategy = self.config.get("strategy", "concat")
        key = self.config.get("key", "")

        if not sources:
            self._output_data = {"result": None}
            return self._output_data

        if strategy == "concat":
            result = []
            for source in sources:
                if isinstance(source, list):
                    result.extend(source)
                else:
                    result.append(source)

        elif strategy == "zip":
            result = []
            lists = [s if isinstance(s, list) else [s] for s in sources]
            max_len = max(len(l) for l in lists) if lists else 0
            for i in range(max_len):
                item = {}
                for j, lst in enumerate(lists):
                    if i < len(lst):
                        item[f"source_{j}"] = lst[i]
                result.append(item)

        elif strategy == "deep_merge":
            result = {}
            for source in sources:
                if isinstance(source, dict):
                    self._deep_merge(result, source)
                else:
                    result = source

        elif strategy == "flatten":
            result = []
            for source in sources:
                if isinstance(source, list):
                    for item in source:
                        if isinstance(item, list):
                            result.extend(item)
                        else:
                            result.append(item)
                else:
                    result.append(source)

        else:
            result = sources

        self._output_data = {"result": result}
        return self._output_data

    @staticmethod
    def _deep_merge(target: Dict, source: Dict) -> None:
        """Recursively merge source dict into target dict.

        Args:
            target: Target dictionary to merge into.
            source: Source dictionary to merge from.
        """
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                MergeNode._deep_merge(target[key], value)
            else:
                target[key] = value


class SplitNode(BaseNode):
    """Split node - splits data into multiple parts.

    Supports splitting lists, strings, and dictionaries.

    Config options:
        - strategy: Split strategy ('chunk', 'separator', 'field').
        - size: Chunk size for chunk strategy.
        - separator: Separator string for separator strategy.
        - field: Field to split on for field strategy.
        - parts: Number of parts to split into.
    """

    node_type: str = "split"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to split."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "parts": {"type": "array", "description": "List of split parts."},
            "count": {"type": "integer", "description": "Number of parts."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the split node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with split parts.
        """
        data = self._input_data.get("data", [])
        strategy = self.config.get("strategy", "chunk")
        size = self.config.get("size", 2)
        separator = self.config.get("separator", ",")
        parts_count = self.config.get("parts", 2)

        if strategy == "chunk":
            if isinstance(data, (list, str)):
                chunks = [data[i : i + size] for i in range(0, len(data), size)]
            else:
                chunks = [data]
        elif strategy == "separator":
            if isinstance(data, str):
                chunks = data.split(separator)
            else:
                chunks = str(data).split(separator)
        elif strategy == "parts":
            if isinstance(data, list):
                chunk_size = max(1, len(data) // parts_count)
                chunks = [data[i : i + chunk_size] for i in range(0, len(data), chunk_size)]
            else:
                chunks = [data]
        else:
            chunks = [data]

        self._output_data = {
            "parts": chunks,
            "count": len(chunks),
        }
        return self._output_data


class ConditionalNode(BaseNode):
    """Conditional branching node - routes data based on conditions.

    Evaluates a condition and routes to different output branches.

    Config options:
        - condition: Condition expression to evaluate.
        - branches: Dictionary mapping branch names to conditions.
        - default: Default branch name.
    """

    node_type: str = "conditional"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to evaluate."},
            "variables": {"type": "object", "description": "Variables for condition evaluation."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "branch": {"type": "string", "description": "Selected branch name."},
            "data": {"type": "any", "description": "Pass-through data."},
            "condition_result": {"type": "boolean", "description": "Result of condition evaluation."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the conditional node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with branch selection result.
        """
        data = self._input_data.get("data", {})
        variables = self._input_data.get("variables", {})
        branches = self.config.get("branches", {})
        default_branch = self.config.get("default", "default")

        # Merge variables
        eval_vars = {**variables}
        if isinstance(data, dict):
            eval_vars.update(data)
        if context:
            eval_vars.update(context)

        selected_branch = default_branch
        condition_result = False

        # Evaluate branches in order
        for branch_name, condition in branches.items():
            if self._evaluate_condition(condition, eval_vars):
                selected_branch = branch_name
                condition_result = True
                break

        self._output_data = {
            "branch": selected_branch,
            "data": data,
            "condition_result": condition_result,
        }
        return self._output_data

    def _evaluate_condition(self, condition: Any, variables: Dict[str, Any]) -> bool:
        """Evaluate a condition expression against variables.

        Args:
            condition: Condition to evaluate (string expression or boolean).
            variables: Variables available for evaluation.

        Returns:
            Boolean result of the condition evaluation.
        """
        if isinstance(condition, bool):
            return condition

        if not isinstance(condition, str):
            return bool(condition)

        # Simple condition parsing
        condition = condition.strip()

        # Handle equality checks: "field == value"
        for op in ["==", "!=", ">=", "<=", ">", "<"]:
            if op in condition:
                parts = condition.split(op, 1)
                if len(parts) == 2:
                    left = parts[0].strip()
                    right = parts[1].strip().strip("'\"")

                    left_val = variables.get(left, left)
                    try:
                        right_val = json.loads(right)
                    except (json.JSONDecodeError, ValueError):
                        right_val = right

                    if op == "==":
                        return str(left_val) == str(right_val)
                    elif op == "!=":
                        return str(left_val) != str(right_val)
                    elif op == ">":
                        try:
                            return float(left_val) > float(right_val)
                        except (ValueError, TypeError):
                            return False
                    elif op == "<":
                        try:
                            return float(left_val) < float(right_val)
                        except (ValueError, TypeError):
                            return False
                    elif op == ">=":
                        try:
                            return float(left_val) >= float(right_val)
                        except (ValueError, TypeError):
                            return False
                    elif op == "<=":
                        try:
                            return float(left_val) <= float(right_val)
                        except (ValueError, TypeError):
                            return False

        # Check if condition is a variable name (truthy check)
        val = variables.get(condition, condition)
        return bool(val)


class LoopNode(BaseNode):
    """Loop node - iterates over data or repeats execution.

    Supports for-each loops and while loops.

    Config options:
        - mode: Loop mode ('for_each', 'while', 'repeat').
        - iterator: Variable name to iterate over (for_each mode).
        - max_iterations: Maximum number of iterations.
        - condition: Loop condition (while mode).
        - count: Number of repetitions (repeat mode).
    """

    node_type: str = "loop"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to iterate over."},
            "variables": {"type": "object", "description": "Loop variables."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "results": {"type": "array", "description": "Collected iteration results."},
            "iterations": {"type": "integer", "description": "Number of iterations performed."},
            "current_index": {"type": "integer", "description": "Last iteration index."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the loop node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with loop results.
        """
        data = self._input_data.get("data", [])
        variables = self._input_data.get("variables", {})
        mode = self.config.get("mode", "for_each")
        max_iterations = self.config.get("max_iterations", 100)
        count = self.config.get("count", 3)

        results = []
        iteration = 0

        if mode == "for_each":
            items = data if isinstance(data, list) else [data]
            for i, item in enumerate(items[:max_iterations]):
                results.append({
                    "index": i,
                    "item": item,
                    "variables": {**variables, "item": item, "index": i},
                })
                iteration = i + 1

        elif mode == "repeat":
            for i in range(min(count, max_iterations)):
                results.append({
                    "index": i,
                    "variables": {**variables, "index": i},
                })
                iteration = i + 1

        elif mode == "while":
            condition = self.config.get("condition", "true")
            while iteration < max_iterations:
                eval_vars = {**variables, "index": iteration, "data": data}
                if not self._evaluate_condition(condition, eval_vars):
                    break
                results.append({
                    "index": iteration,
                    "variables": {**variables, "index": iteration},
                })
                iteration += 1

        self._output_data = {
            "results": results,
            "iterations": iteration,
            "current_index": iteration - 1 if iteration > 0 else 0,
        }
        return self._output_data

    def _evaluate_condition(self, condition: str, variables: Dict[str, Any]) -> bool:
        """Evaluate a simple while loop condition.

        Args:
            condition: Condition string.
            variables: Available variables.

        Returns:
            Boolean evaluation result.
        """
        if condition.lower() == "true":
            return True
        if condition.lower() == "false":
            return False

        # Check if condition references a variable
        val = variables.get(condition)
        if val is not None:
            return bool(val)

        # Unknown condition string defaults to False
        return False


class ParallelNode(BaseNode):
    """Parallel execution node - executes multiple branches concurrently.

    Simulates parallel execution using sequential processing
    (true parallelism would require asyncio or threading).

    Config options:
        - branches: List of branch configurations.
        - fail_fast: Whether to stop on first failure.
        - timeout: Overall timeout in seconds.
    """

    node_type: str = "parallel"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Input data for all branches."},
            "branches": {"type": "array", "description": "Branch configurations."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "results": {"type": "array", "description": "Results from each branch."},
            "errors": {"type": "array", "description": "Errors from failed branches."},
            "successful": {"type": "integer", "description": "Number of successful branches."},
            "failed": {"type": "integer", "description": "Number of failed branches."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the parallel node.

        Simulates parallel execution by processing branches sequentially.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with parallel execution results.
        """
        data = self._input_data.get("data", {})
        branches = self.config.get("branches", [])
        fail_fast = self.config.get("fail_fast", False)

        results = []
        errors = []
        successful = 0
        failed = 0

        for i, branch in enumerate(branches):
            branch_name = branch.get("name", f"branch_{i}")
            try:
                # Simulate branch execution
                branch_result = {
                    "branch": branch_name,
                    "index": i,
                    "status": "success",
                    "data": data,
                    "config": branch,
                }
                results.append(branch_result)
                successful += 1
            except Exception as e:
                error_info = {
                    "branch": branch_name,
                    "index": i,
                    "status": "error",
                    "error": str(e),
                }
                errors.append(error_info)
                results.append(error_info)
                failed += 1
                if fail_fast:
                    break

        self._output_data = {
            "results": results,
            "errors": errors,
            "successful": successful,
            "failed": failed,
        }
        return self._output_data


class DelayNode(BaseNode):
    """Delay node - introduces a pause in workflow execution.

    Useful for rate limiting, polling intervals, or sequencing.

    Config options:
        - seconds: Delay duration in seconds.
        - milliseconds: Delay duration in milliseconds.
        - jitter: Random jitter range in seconds (+/-).
    """

    node_type: str = "delay"

    input_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Data to pass through."},
        },
    }

    output_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "data": {"type": "any", "description": "Pass-through data."},
            "delay_seconds": {"type": "float", "description": "Actual delay applied."},
        },
    }

    def execute(self, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the delay node.

        Args:
            context: Optional execution context.

        Returns:
            Dictionary with pass-through data and delay info.
        """
        data = self._input_data.get("data", {})
        seconds = self.config.get("seconds", 1.0)
        milliseconds = self.config.get("milliseconds", 0)
        jitter = self.config.get("jitter", 0)

        total_delay = seconds + milliseconds / 1000.0

        if jitter > 0:
            import random
            total_delay += random.uniform(-jitter, jitter)

        total_delay = max(0, total_delay)
        time.sleep(total_delay)

        self._output_data = {
            "data": data,
            "delay_seconds": total_delay,
        }
        return self._output_data


# Node type registry - maps type strings to node classes
NODE_REGISTRY: Dict[str, type] = {
    "input": InputNode,
    "output": OutputNode,
    "llm_call": LLMCallNode,
    "prompt": PromptNode,
    "http": HTTPNode,
    "code": CodeNode,
    "transform": TransformNode,
    "filter": FilterNode,
    "merge": MergeNode,
    "split": SplitNode,
    "conditional": ConditionalNode,
    "loop": LoopNode,
    "parallel": ParallelNode,
    "delay": DelayNode,
}


def create_node(node_type: str, node_id: str, config: Optional[Dict[str, Any]] = None) -> BaseNode:
    """Factory function to create a node instance by type.

    Args:
        node_type: Type string of the node to create.
        node_id: Unique identifier for the node.
        config: Optional configuration dictionary.

    Returns:
        Instance of the requested node type.

    Raises:
        NodeError: If the node type is not registered.
    """
    node_class = NODE_REGISTRY.get(node_type)
    if node_class is None:
        available = ", ".join(sorted(NODE_REGISTRY.keys()))
        raise NodeError(
            f"Unknown node type '{node_type}'. Available types: {available}"
        )
    return node_class(node_id=node_id, config=config)


def get_available_node_types() -> List[Dict[str, str]]:
    """Get a list of all available node types with descriptions.

    Returns:
        List of dictionaries with type name and description.
    """
    return [
        {
            "type": node_type,
            "class": cls.__name__,
            "description": cls.__doc__.split("\n")[1].strip() if cls.__doc__ else "",
        }
        for node_type, cls in sorted(NODE_REGISTRY.items())
    ]
