# Contributing to Feedback Analysis System

Thank you for your interest in contributing to the Feedback Analysis System! This document provides guidelines and instructions for contributing.

## Development Setup

1. **Fork and clone the repository**
```bash
git clone https://github.com/your-username/feedback-analysis-system.git
cd feedback-analysis-system
```

2. **Create a virtual environment**
```bash
python3.9 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install development dependencies**
```bash
make install-dev
```

4. **Copy environment file**
```bash
cp .env.example .env
# Edit .env with your configuration
```

## Development Workflow

### 1. Create a Branch
```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes
- Write clean, documented code
- Follow PEP 8 style guidelines
- Add tests for new functionality
- Update documentation as needed

### 3. Run Tests
```bash
make test
make lint
make format-check
```

### 4. Commit Changes
```bash
git add .
git commit -m "feat: add your feature description"
```

### 5. Push and Create PR
```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## Code Style

- **Python**: Follow PEP 8 with 100 character line length
- **Imports**: Use `isort` style grouping
- **Types**: Add type hints for function signatures
- **Documentation**: Use Google-style docstrings

Example:
```python
def process_feedback(
    file_path: str,
    batch_size: int = 5
) -> Dict[str, Any]:
    """Process feedback from a CSV file.
    
    Args:
        file_path: Path to the CSV file.
        batch_size: Number of items to process per batch.
    
    Returns:
        Dictionary containing processing results.
    
    Raises:
        FileNotFoundError: If the file doesn't exist.
    """
    pass
```

## Testing

- Write unit tests for new functions
- Write integration tests for new features
- Maintain >80% code coverage
- Use pytest for all tests

Example test:
```python
def test_feature_description():
    """Test that feature works as expected."""
    result = my_function(input_data)
    assert result == expected_output
```

## Commit Message Format

Use conventional commits:

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Test changes
- `refactor:` Code refactoring
- `style:` Code style changes (formatting)
- `chore:` Maintenance tasks

Examples:
```
feat: add support for Gemini Pro model
fix: resolve CSV parsing error with special characters
docs: update API reference for new endpoints
test: add tests for LLM provider factory
```

## Pull Request Process

1. Update README.md with details of changes if applicable
2. Ensure all tests pass
3. Update documentation
4. Request review from maintainers
5. Address review feedback
6. Squash commits if requested

## Reporting Issues

When reporting issues, please include:

- **Description**: Clear description of the issue
- **Steps to Reproduce**: Detailed steps to reproduce
- **Expected Behavior**: What you expected to happen
- **Actual Behavior**: What actually happened
- **Environment**: Python version, OS, provider used
- **Logs**: Relevant error messages or logs

## Feature Requests

We welcome feature requests! Please:

- Check if the feature already exists
- Describe the use case
- Explain the expected behavior
- Consider implementation approach

## Code Review Guidelines

### For Reviewers
- Be constructive and respectful
- Focus on code quality and maintainability
- Check for test coverage
- Verify documentation updates

### For Authors
- Respond to feedback promptly
- Explain design decisions
- Be open to suggestions
- Make requested changes

## Release Process

1. Update version in `src/__init__.py`
2. Update CHANGELOG.md
3. Create release branch
4. Run full test suite
5. Create GitHub release
6. Tag with semantic version

## Questions?

Feel free to:
- Open an issue for questions
- Join our community discussions
- Contact maintainers

Thank you for contributing! 🎉
