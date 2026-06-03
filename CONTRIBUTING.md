# Contributing to FlowCraft 🦞

Thank you for your interest in contributing to FlowCraft! This document provides guidelines for contributing to this project.

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on the technical merits of proposals

## How to Contribute

### Reporting Bugs

1. Check if the issue has already been reported in [Issues](https://github.com/gitstq/FlowCraft/issues)
2. If not, create a new issue with:
   - Clear description of the bug
   - Steps to reproduce
   - Expected behavior vs actual behavior
   - Python version and OS information
   - Workflow YAML/JSON that triggers the bug (if applicable)

### Suggesting Features

1. Open an issue with the `[Feature Request]` label
2. Describe the proposed feature and its use case
3. Explain how it would benefit the FlowCraft community

### Submitting Pull Requests

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature-name`
3. Write your code with clear comments and type hints
4. Add tests for new functionality
5. Ensure all existing tests pass: `python -m pytest tests/`
6. Commit with conventional commit messages:
   - `feat: add new node type`
   - `fix: resolve parser edge case`
   - `docs: update README`
   - `test: add coverage for conditional nodes`
   - `refactor: improve engine performance`
7. Push and open a Pull Request

### Development Setup

```bash
# Clone the repository
git clone https://github.com/gitstq/FlowCraft.git
cd FlowCraft

# No dependencies to install - zero external dependencies!
# Run tests
python -m pytest tests/ -v

# Run CLI locally
python flowcraft_cli.py --help
```

### Coding Standards

- Python 3.8+ compatibility
- Use type hints for all function signatures
- Add docstrings to all public classes and methods
- Follow PEP 8 style guidelines
- Keep zero external dependency policy

### Adding New Node Types

1. Create a new class in `core/nodes.py` extending `BaseNode`
2. Implement the `execute()` method
3. Define input/output schemas
4. Add tests in `tests/test_nodes.py`
5. Update the node registry in `core/__init__.py`
6. Update documentation

## License

By contributing to FlowCraft, you agree that your contributions will be licensed under the MIT License.
