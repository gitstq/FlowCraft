#!/usr/bin/env python3
"""FlowCraft CLI - Command-line interface for the workflow orchestration engine.

Provides commands for running, validating, creating, exporting, and
visualizing AI agent workflows from the terminal.

Usage:
    flowcraft run <workflow.yaml> [--var key=value ...]
    flowcraft validate <workflow.yaml>
    flowcraft template <name>
    flowcraft list
    flowcraft export <workflow.yaml> --format json|dot|mermaid
    flowcraft visualize <workflow.yaml>
"""

import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List, Optional


# ANSI color codes
class Colors:
    """ANSI color code constants for terminal output."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_BLUE = "\033[44m"


def colorize(text: str, color: str) -> str:
    """Wrap text in ANSI color codes.

    Args:
        text: Text to colorize.
        color: ANSI color code string.

    Returns:
        Colorized text string.
    """
    return f"{color}{text}{Colors.RESET}"


def supports_color() -> bool:
    """Check if the terminal supports ANSI colors.

    Returns:
        True if colors are supported.
    """
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    if sys.platform == "win32" and not os.environ.get("ANSICON"):
        return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def print_banner() -> None:
    """Print the FlowCraft CLI banner."""
    if supports_color():
        banner = f"""
{colorize('  ╔══════════════════════════════════════════════════════════╗', Colors.CYAN)}
{colorize('  ║', Colors.CYAN)}  {colorize('FlowCraft', Colors.BOLD + Colors.WHITE)}  {colorize('v1.0.0', Colors.DIM)}  {colorize('Lightweight AI Agent Workflow Engine', Colors.DIM)}  {colorize('║', Colors.CYAN)}
{colorize('  ╚══════════════════════════════════════════════════════════╝', Colors.CYAN)}
"""
    else:
        banner = """
  ================================================================
    FlowCraft  v1.0.0  Lightweight AI Agent Workflow Engine
  ================================================================
"""
    print(banner)


def print_error(message: str) -> None:
    """Print an error message to stderr.

    Args:
        message: Error message to display.
    """
    if supports_color():
        print(f"  {colorize('ERROR:', Colors.RED + Colors.BOLD)} {message}",
              file=sys.stderr)
    else:
        print(f"  ERROR: {message}", file=sys.stderr)


def print_success(message: str) -> None:
    """Print a success message.

    Args:
        message: Success message to display.
    """
    if supports_color():
        print(f"  {colorize('OK:', Colors.GREEN + Colors.BOLD)} {message}")
    else:
        print(f"  OK: {message}")


def print_warning(message: str) -> None:
    """Print a warning message.

    Args:
        message: Warning message to display.
    """
    if supports_color():
        print(f"  {colorize('WARN:', Colors.YELLOW + Colors.BOLD)} {message}")
    else:
        print(f"  WARN: {message}")


def print_info(message: str) -> None:
    """Print an info message.

    Args:
        message: Info message to display.
    """
    if supports_color():
        print(f"  {colorize('INFO:', Colors.BLUE)} {message}")
    else:
        print(f"  INFO: {message}")


def print_step(step: int, total: int, message: str) -> None:
    """Print a step indicator with progress.

    Args:
        step: Current step number.
        total: Total number of steps.
        message: Step description.
    """
    width = 30
    filled = int(width * step / total) if total > 0 else 0
    bar = "#" * filled + "-" * (width - filled)
    if supports_color():
        bar = colorize("#" * filled, Colors.GREEN) + colorize(
            "-" * (width - filled), Colors.DIM
        )
    print(f"  [{bar}] {step}/{total} {message}")


def format_duration(seconds: float) -> str:
    """Format a duration in seconds to a human-readable string.

    Args:
        seconds: Duration in seconds.

    Returns:
        Formatted duration string.
    """
    if seconds < 0.001:
        return f"{seconds * 1000000:.0f}us"
    elif seconds < 1:
        return f"{seconds * 1000:.1f}ms"
    else:
        return f"{seconds:.2f}s"


def cmd_run(args: argparse.Namespace) -> int:
    """Execute a workflow.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    filepath = args.workflow
    variables = {}
    if args.var:
        for var_str in args.var:
            if "=" in var_str:
                key, value = var_str.split("=", 1)
                variables[key] = value
            else:
                print_error(f"Invalid variable format: {var_str}. Use key=value.")
                return 1

    print_banner()
    print_info(f"Loading workflow: {filepath}")

    try:
        # Import engine
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from core.engine import WorkflowEngine, EngineError

        engine = WorkflowEngine(verbose=True, dry_run=args.dry_run)
        engine.load_workflow(filepath)

        print_info("Validating workflow...")
        is_valid, errors = engine.validate_workflow()
        if not is_valid:
            for err in errors:
                if err.level == "error":
                    print_error(str(err))
            print_error("Workflow validation failed. Aborting.")
            return 1

        for err in errors:
            if err.level == "warning":
                print_warning(str(err))

        print_success("Workflow validation passed.")

        if args.dry_run:
            print_info("Dry run mode - nodes will not be executed.")

        print_info("Starting execution...\n")

        start_time = time.time()
        result = engine.run(input_data=variables)
        elapsed = time.time() - start_time

        print()
        if result["status"] == "success":
            print_success(
                f"Workflow completed in {format_duration(elapsed)}"
            )
            print_info(f"Nodes executed: {result['nodes_executed']}")

            # Show final output
            if engine.context:
                summary = engine.context.get_summary()
                print_info(
                    f"Successful: {summary['successful']} | "
                    f"Failed: {summary['failed']} | "
                    f"Skipped: {summary['skipped']}"
                )

            # Show output node results
            if engine.graph:
                for node_id, node_data in engine.graph.nodes.items():
                    if node_data.get("type") == "output":
                        node_result = engine.get_node_result(node_id)
                        if node_result:
                            print()
                            print_info("Final Output:")
                            print(json.dumps(node_result, indent=2, ensure_ascii=False))
        else:
            print_error(f"Workflow failed: {result.get('error', 'Unknown error')}")
            return 1

    except EngineError as e:
        print_error(str(e))
        return 1
    except FileNotFoundError:
        print_error(f"File not found: {filepath}")
        return 1
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return 1

    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    """Validate a workflow definition.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for valid, 1 for invalid).
    """
    filepath = args.workflow

    print_banner()
    print_info(f"Validating workflow: {filepath}")

    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from core.engine import WorkflowEngine, EngineError

        engine = WorkflowEngine(verbose=True)
        engine.load_workflow(filepath)

        is_valid, errors = engine.validate_workflow()

        if is_valid:
            print_success("Workflow is valid!")
        else:
            print_error("Workflow has errors:")

        for err in errors:
            if err.level == "error":
                print_error(str(err))
            elif err.level == "warning":
                print_warning(str(err))
            else:
                print_info(str(err))

        if not is_valid:
            return 1

    except EngineError as e:
        print_error(str(e))
        return 1
    except FileNotFoundError:
        print_error(f"File not found: {filepath}")
        return 1

    return 0


def cmd_template(args: argparse.Namespace) -> int:
    """Create a template workflow file.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    template_name = args.name
    output_path = args.output or f"{template_name}.yaml"

    templates_dir = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "templates"
    )

    template_path = os.path.join(templates_dir, f"{template_name}.yaml")

    if os.path.exists(template_path):
        try:
            with open(template_path, "r", encoding="utf-8") as f:
                content = f.read()
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
            print_success(f"Created workflow from template: {output_path}")
            return 0
        except IOError as e:
            print_error(f"Failed to write file: {e}")
            return 1
    else:
        # Generate template dynamically
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from core.parser import WorkflowParser

        available_templates = ["basic_agent", "multi_agent", "data_pipeline", "conditional"]

        if template_name not in available_templates:
            print_error(
                f"Unknown template '{template_name}'. "
                f"Available: {', '.join(available_templates)}"
            )
            return 1

        content = _generate_template(template_name)

        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
            print_success(f"Created workflow from template: {output_path}")
        except IOError as e:
            print_error(f"Failed to write file: {e}")
            return 1

    return 0


def _generate_template(name: str) -> str:
    """Generate a workflow template by name.

    Args:
        name: Template name.

    Returns:
        JSON string of the template.
    """
    templates = {
        "basic_agent": {
            "name": "basic_agent",
            "description": "Simple input -> LLM -> output workflow",
            "version": "1.0.0",
            "nodes": {
                "user_input": {
                    "type": "input",
                    "config": {
                        "defaults": {"query": "What is AI?"}
                    }
                },
                "build_prompt": {
                    "type": "prompt",
                    "config": {
                        "template": "Please answer the following question: ${query}"
                    }
                },
                "llm_call": {
                    "type": "llm_call",
                    "config": {
                        "model": "gpt-4",
                        "temperature": 0.7,
                        "max_tokens": 1024,
                        "mock_response": "AI stands for Artificial Intelligence."
                    }
                },
                "output": {
                    "type": "output",
                    "config": {
                        "format": "json"
                    }
                }
            },
            "edges": [
                {"from": "user_input", "to": "build_prompt"},
                {"from": "build_prompt", "to": "llm_call"},
                {"from": "llm_call", "to": "output"}
            ]
        },
        "multi_agent": {
            "name": "multi_agent",
            "description": "Multi-agent collaboration workflow",
            "version": "1.0.0",
            "nodes": {
                "input": {
                    "type": "input",
                    "config": {
                        "defaults": {"task": "Analyze this data"}
                    }
                },
                "researcher": {
                    "type": "llm_call",
                    "config": {
                        "model": "gpt-4",
                        "mock_response": "[Researcher] Found relevant information."
                    }
                },
                "analyst": {
                    "type": "llm_call",
                    "config": {
                        "model": "gpt-4",
                        "mock_response": "[Analyst] Data analysis complete."
                    }
                },
                "writer": {
                    "type": "llm_call",
                    "config": {
                        "model": "gpt-4",
                        "mock_response": "[Writer] Report drafted."
                    }
                },
                "merge_results": {
                    "type": "merge",
                    "config": {
                        "strategy": "deep_merge"
                    }
                },
                "output": {
                    "type": "output",
                    "config": {
                        "format": "json"
                    }
                }
            },
            "edges": [
                {"from": "input", "to": "researcher"},
                {"from": "input", "to": "analyst"},
                {"from": "researcher", "to": "merge_results"},
                {"from": "analyst", "to": "merge_results"},
                {"from": "merge_results", "to": "writer"},
                {"from": "writer", "to": "output"}
            ]
        },
        "data_pipeline": {
            "name": "data_pipeline",
            "description": "Data processing pipeline workflow",
            "version": "1.0.0",
            "nodes": {
                "input": {
                    "type": "input",
                    "config": {
                        "defaults": {
                            "items": [
                                {"name": "Alice", "age": 30, "role": "engineer"},
                                {"name": "Bob", "age": 25, "role": "designer"},
                                {"name": "Charlie", "age": 35, "role": "manager"}
                            ]
                        }
                    }
                },
                "filter": {
                    "type": "filter",
                    "config": {
                        "field": "age",
                        "operator": "gte",
                        "value": 30
                    }
                },
                "transform": {
                    "type": "transform",
                    "config": {
                        "operations": [
                            {"type": "uppercase", "key": "role"}
                        ]
                    }
                },
                "sort": {
                    "type": "transform",
                    "config": {
                        "operations": [
                            {"type": "sort", "key": "age", "reverse": true}
                        ]
                    }
                },
                "output": {
                    "type": "output",
                    "config": {
                        "format": "json"
                    }
                }
            },
            "edges": [
                {"from": "input", "to": "filter"},
                {"from": "filter", "to": "transform"},
                {"from": "transform", "to": "sort"},
                {"from": "sort", "to": "output"}
            ]
        },
        "conditional": {
            "name": "conditional",
            "description": "Conditional branching workflow",
            "version": "1.0.0",
            "nodes": {
                "input": {
                    "type": "input",
                    "config": {
                        "defaults": {"score": 85}
                    }
                },
                "evaluate": {
                    "type": "conditional",
                    "config": {
                        "branches": {
                            "high": "score >= 90",
                            "medium": "score >= 70",
                            "low": "score >= 50"
                        },
                        "default": "fail"
                    }
                },
                "high_response": {
                    "type": "llm_call",
                    "config": {
                        "mock_response": "Excellent performance!"
                    }
                },
                "medium_response": {
                    "type": "llm_call",
                    "config": {
                        "mock_response": "Good job, keep improving."
                    }
                },
                "low_response": {
                    "type": "llm_call",
                    "config": {
                        "mock_response": "Needs improvement."
                    }
                },
                "fail_response": {
                    "type": "llm_call",
                    "config": {
                        "mock_response": "Failed. Please try again."
                    }
                },
                "output": {
                    "type": "output",
                    "config": {
                        "format": "json"
                    }
                }
            },
            "edges": [
                {"from": "input", "to": "evaluate"},
                {"from": "evaluate", "to": "high_response"},
                {"from": "evaluate", "to": "medium_response"},
                {"from": "evaluate", "to": "low_response"},
                {"from": "evaluate", "to": "fail_response"},
                {"from": "high_response", "to": "output"},
                {"from": "medium_response", "to": "output"},
                {"from": "low_response", "to": "output"},
                {"from": "fail_response", "to": "output"}
            ]
        },
    }

    template = templates.get(name)
    if template:
        return json.dumps(template, indent=2, ensure_ascii=False)
    return "{}"


def cmd_list(args: argparse.Namespace) -> int:
    """List available node types.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success).
    """
    print_banner()
    print_info("Available node types:\n")

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from core.nodes import get_available_node_types

    node_types = get_available_node_types()

    # Format as a table
    type_col_width = max(len(nt["type"]) for nt in node_types) + 2
    class_col_width = max(len(nt["class"]) for nt in node_types) + 2

    if supports_color():
        header = (
            f"  {colorize('Type'.ljust(type_col_width), Colors.BOLD + Colors.CYAN)}"
            f"{colorize('Class'.ljust(class_col_width), Colors.BOLD + Colors.CYAN)}"
            f"{colorize('Description', Colors.BOLD + Colors.CYAN)}"
        )
        sep = f"  {'-' * type_col_width}{'-' * class_col_width}{'-' * 40}"
    else:
        header = f"  {'Type'.ljust(type_col_width)}{'Class'.ljust(class_col_width)}Description"
        sep = f"  {'-' * type_col_width}{'-' * class_col_width}{'-' * 40}"

    print(header)
    print(sep)

    for nt in node_types:
        desc = nt["description"][:50]
        if supports_color():
            line = (
                f"  {colorize(nt['type'].ljust(type_col_width), Colors.GREEN)}"
                f"{colorize(nt['class'].ljust(class_col_width), Colors.WHITE)}"
                f"{colorize(desc, Colors.DIM)}"
            )
        else:
            line = f"  {nt['type'].ljust(type_col_width)}{nt['class'].ljust(class_col_width)}{desc}"
        print(line)

    print(f"\n  Total: {len(node_types)} node types")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """Export a workflow graph to various formats.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    filepath = args.workflow
    fmt = args.format
    output_path = args.output

    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from core.engine import WorkflowEngine, EngineError

        engine = WorkflowEngine(verbose=False)
        engine.load_workflow(filepath)

        if engine.graph is None:
            print_error("No graph loaded.")
            return 1

        if fmt == "json":
            content = json.dumps(engine.graph.export_json(), indent=2, ensure_ascii=False)
        elif fmt == "dot":
            content = engine.graph.export_dot()
        elif fmt == "mermaid":
            content = engine.graph.export_mermaid()
        else:
            print_error(f"Unsupported format: {fmt}. Use json, dot, or mermaid.")
            return 1

        if output_path:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
            print_success(f"Exported workflow to: {output_path}")
        else:
            print(content)

    except EngineError as e:
        print_error(str(e))
        return 1
    except FileNotFoundError:
        print_error(f"File not found: {filepath}")
        return 1

    return 0


def cmd_visualize(args: argparse.Namespace) -> int:
    """Display an ASCII visualization of a workflow.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    filepath = args.workflow

    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from core.engine import WorkflowEngine, EngineError

        engine = WorkflowEngine(verbose=False)
        engine.load_workflow(filepath)

        if engine.graph is None:
            print_error("No graph loaded.")
            return 1

        ascii_art = engine.graph.to_ascii()
        print()
        print(ascii_art)

    except EngineError as e:
        print_error(str(e))
        return 1
    except FileNotFoundError:
        print_error(f"File not found: {filepath}")
        return 1

    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the FlowCraft CLI.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="flowcraft",
        description="FlowCraft - Lightweight AI Agent Workflow Orchestration Engine",
        epilog="Examples:\n"
               "  flowcraft run workflow.yaml\n"
               "  flowcraft validate workflow.yaml\n"
               "  flowcraft template basic_agent\n"
               "  flowcraft list\n"
               "  flowcraft export workflow.yaml --format mermaid\n"
               "  flowcraft visualize workflow.yaml",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version="FlowCraft v1.0.0",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        help="Available commands",
    )

    # run command
    run_parser = subparsers.add_parser(
        "run",
        help="Execute a workflow",
        description="Load and execute a workflow definition file.",
    )
    run_parser.add_argument(
        "workflow",
        help="Path to the workflow definition file (.yaml/.json)",
    )
    run_parser.add_argument(
        "--var",
        action="append",
        default=[],
        help="Set workflow variables (key=value format). Can be repeated.",
    )
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and plan execution without actually running nodes.",
    )

    # validate command
    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate a workflow definition",
        description="Check a workflow definition for errors and warnings.",
    )
    validate_parser.add_argument(
        "workflow",
        help="Path to the workflow definition file (.yaml/.json)",
    )

    # template command
    template_parser = subparsers.add_parser(
        "template",
        help="Create a workflow from a template",
        description="Generate a workflow file from a built-in template.",
    )
    template_parser.add_argument(
        "name",
        help="Template name (basic_agent, multi_agent, data_pipeline, conditional)",
    )
    template_parser.add_argument(
        "-o", "--output",
        help="Output file path (default: <template_name>.yaml)",
    )

    # list command
    subparsers.add_parser(
        "list",
        help="List available node types",
        description="Display all available node types with descriptions.",
    )

    # export command
    export_parser = subparsers.add_parser(
        "export",
        help="Export workflow graph to various formats",
        description="Export a workflow graph to DOT, Mermaid, or JSON format.",
    )
    export_parser.add_argument(
        "workflow",
        help="Path to the workflow definition file (.yaml/.json)",
    )
    export_parser.add_argument(
        "--format", "-f",
        choices=["json", "dot", "mermaid"],
        default="json",
        help="Export format (default: json)",
    )
    export_parser.add_argument(
        "--output", "-o",
        help="Output file path (default: stdout)",
    )

    # visualize command
    viz_parser = subparsers.add_parser(
        "visualize",
        help="Display ASCII workflow visualization",
        description="Show an ASCII art representation of the workflow graph.",
    )
    viz_parser.add_argument(
        "workflow",
        help="Path to the workflow definition file (.yaml/.json)",
    )

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point for the FlowCraft CLI.

    Args:
        argv: Command-line arguments (defaults to sys.argv).

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    command_map = {
        "run": cmd_run,
        "validate": cmd_validate,
        "template": cmd_template,
        "list": cmd_list,
        "export": cmd_export,
        "visualize": cmd_visualize,
    }

    handler = command_map.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())
