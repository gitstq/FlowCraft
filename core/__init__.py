"""FlowCraft - Lightweight AI Agent Workflow Orchestration Engine.

A pure Python workflow engine for building and executing AI agent pipelines.
Zero external dependencies - only Python standard library required.
"""

from core.engine import WorkflowEngine
from core.graph import WorkflowGraph
from core.parser import WorkflowParser
from core.nodes import (
    BaseNode,
    LLMCallNode,
    PromptNode,
    HTTPNode,
    CodeNode,
    TransformNode,
    FilterNode,
    MergeNode,
    SplitNode,
    OutputNode,
    InputNode,
    ConditionalNode,
    LoopNode,
    ParallelNode,
    DelayNode,
)
from core.context import ExecutionContext
from core.validator import WorkflowValidator

__version__ = "1.0.0"
__author__ = "FlowCraft Team"

__all__ = [
    "WorkflowEngine",
    "WorkflowGraph",
    "WorkflowParser",
    "WorkflowValidator",
    "ExecutionContext",
    "BaseNode",
    "LLMCallNode",
    "PromptNode",
    "HTTPNode",
    "CodeNode",
    "TransformNode",
    "FilterNode",
    "MergeNode",
    "SplitNode",
    "OutputNode",
    "InputNode",
    "ConditionalNode",
    "LoopNode",
    "ParallelNode",
    "DelayNode",
]
