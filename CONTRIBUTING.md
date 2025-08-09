# Contributing to Mercenary Growth Operator

Thank you for your interest in contributing to the Mercenary Growth Operator! This document provides guidelines and information for contributors.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Contributing Guidelines](#contributing-guidelines)
- [Pull Request Process](#pull-request-process)
- [Issue Reporting](#issue-reporting)
- [Development Workflow](#development-workflow)
- [Testing](#testing)
- [Documentation](#documentation)
- [Community](#community)

## Code of Conduct

This project adheres to our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## Getting Started

### Prerequisites

- Python 3.11 or higher
- Poetry for dependency management
- Git for version control
- Docker and Docker Compose (optional but recommended)

### Fork and Clone

1. Fork the repository on GitHub
2. Clone your fork locally:

```bash
git clone https://github.com/YOUR_USERNAME/mercenary-growth-operator.git
cd mercenary-growth-operator
```

3. Add the upstream repository:

```bash
git remote add upstream https://github.com/mercenary-growth/mercenary-growth-operator.git
```

## Development Setup

### Using Poetry (Recommended)

1. Install Poetry if you haven't already:
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

2. Install dependencies:
```bash
poetry install --with dev,docs
```

3. Activate the virtual environment:
```bash
poetry shell
```

4. Set up pre-commit hooks:
```bash
pre-commit install
```

### Using Docker

1. Build the development environment:
```bash
docker-compose -f docker-compose.dev.yml up --build
```

2. Run commands in the container:
```bash
docker-compose -f docker-compose.dev.yml exec app poetry run pytest
```

### Environment Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` with your development configuration (API keys, etc.)

## Contributing Guidelines

### Types of Contributions

We welcome the following types of contributions:

- **Bug fixes**: Fix issues in existing functionality
- **Features**: Add new functionality or enhance existing features
- **Documentation**: Improve documentation, add examples, or fix typos
- **Tests**: Add test coverage or improve existing tests
- **Performance**: Optimize performance or resource usage
- **Refactoring**: Improve code structure without changing functionality

### Before You Start

1. Check the [issue tracker](https://github.com/mercenary-growth/mercenary-growth-operator/issues) for existing issues
2. For new features, create an issue to discuss the proposal first
3. For bug fixes, check if an issue already exists or create one
4. Comment on issues you'd like to work on to avoid duplication

### Branch Naming

Use descriptive branch names with the following format:

- `feature/add-youtube-analytics`
- `bugfix/fix-campaign-creation`
- `docs/update-installation-guide`
- `refactor/improve-error-handling`

### Commit Messages

Follow conventional commit format:

```
<type>(<scope>): <description>

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Examples:
```
feat(analytics): add YouTube performance tracking

Add comprehensive YouTube analytics integration including:
- Video performance metrics
- Channel insights
- Audience demographics
- SEO optimization recommendations

Closes #123
```

```
fix(campaign): resolve campaign budget calculation error

Campaign budget was incorrectly calculated when using multiple
currencies. Fixed conversion logic and added proper validation.

Fixes #456
```

## Pull Request Process

### Before Submitting

1. Ensure your code follows the project's coding standards
2. Run the test suite and ensure all tests pass
3. Update documentation if needed
4. Update the CHANGELOG.md if applicable

### Code Quality Checks

Run these commands before submitting:

```bash
# Format code
poetry run black src/ tests/
poetry run isort src/ tests/

# Lint code
poetry run flake8 src/ tests/

# Type checking
poetry run mypy src/

# Run tests
poetry run pytest

# Security check
poetry run bandit -r src/
```

### Submitting a Pull Request

1. Push your changes to your fork:
```bash
git push origin feature/your-feature-name
```

2. Create a pull request on GitHub with:
   - Clear title and description
   - Reference to related issues
   - Screenshots or examples if applicable
   - Checklist of completed items

3. Ensure your PR passes all CI checks

### Pull Request Template

```markdown
## Description
Brief description of changes and why they're needed.

## Type of Change
- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to change)
- [ ] Documentation update

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Manual testing completed

## Related Issues
Closes #123

## Screenshots (if applicable)
Add screenshots to help explain your changes.

## Checklist
- [ ] My code follows the project's style guidelines
- [ ] I have performed a self-review of my code
- [ ] I have commented my code, particularly in hard-to-understand areas
- [ ] I have made corresponding changes to the documentation
- [ ] My changes generate no new warnings
- [ ] I have added tests that prove my fix is effective or that my feature works
- [ ] New and existing unit tests pass locally with my changes
```

## Issue Reporting

### Bug Reports

When reporting bugs, include:

1. **Environment details**: OS, Python version, package versions
2. **Steps to reproduce**: Clear step-by-step instructions
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Error messages**: Full error messages and stack traces
6. **Additional context**: Screenshots, logs, or other relevant information

### Feature Requests

When requesting features, include:

1. **Problem description**: What problem does this solve?
2. **Proposed solution**: How should this work?
3. **Alternatives considered**: Other approaches you've thought about
4. **Use cases**: How would you use this feature?
5. **Additional context**: Any other relevant information

## Development Workflow

### Setting Up Your Development Environment

1. Create a new branch for your work:
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes following the coding standards

3. Write tests for your changes:
```bash
# Run tests as you develop
poetry run pytest tests/unit/test_your_module.py -v
```

4. Update documentation if needed

5. Commit your changes:
```bash
git add .
git commit -m "feat(module): add your feature description"
```

### Coding Standards

#### Python Code Style

- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/)
- Use [Black](https://black.readthedocs.io/) for code formatting
- Use [isort](https://pycqa.github.io/isort/) for import sorting
- Maximum line length: 120 characters
- Use type hints for all function parameters and return values

#### Documentation Style

- Use [Google-style docstrings](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)
- Include examples in docstrings when helpful
- Keep docstrings up to date with code changes

Example docstring:
```python
async def create_campaign(
    self,
    name: str,
    campaign_type: CampaignType,
    budget: float,
    duration_days: int
) -> Campaign:
    """Create a new marketing campaign.
    
    Args:
        name: Campaign name for identification
        campaign_type: Type of campaign to create
        budget: Total campaign budget in dollars
        duration_days: Campaign duration in days
        
    Returns:
        Campaign object with generated ID and configuration
        
    Raises:
        ValidationError: If campaign parameters are invalid
        IntegrationError: If campaign creation fails
        
    Example:
        >>> campaign = await manager.create_campaign(
        ...     name="Summer Sale 2024",
        ...     campaign_type=CampaignType.PROMOTIONAL,
        ...     budget=5000.0,
        ...     duration_days=30
        ... )
        >>> print(campaign.id)
        'camp_abc123'
    """
```

## Testing

### Test Structure

- **Unit tests**: Test individual functions and classes
- **Integration tests**: Test module interactions
- **End-to-end tests**: Test complete workflows
- **Performance tests**: Test system performance under load

### Writing Tests

1. Use pytest for all tests
2. Follow the AAA pattern: Arrange, Act, Assert
3. Use descriptive test names
4. Test both happy path and edge cases
5. Mock external dependencies

Example test:
```python
import pytest
from unittest.mock import Mock, AsyncMock

from src.core.campaign_manager import CampaignManager, CampaignType


@pytest.mark.asyncio
async def test_create_campaign_success():
    """Test successful campaign creation."""
    # Arrange
    config = {'database_url': 'sqlite:///:memory:'}
    manager = CampaignManager(config)
    
    # Act
    campaign = await manager.create_campaign(
        name="Test Campaign",
        campaign_type=CampaignType.PROMOTIONAL,
        budget=1000.0,
        duration_days=14
    )
    
    # Assert
    assert campaign.name == "Test Campaign"
    assert campaign.budget == 1000.0
    assert campaign.duration_days == 14
    assert campaign.id is not None
```

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src --cov-report=html

# Run specific test file
poetry run pytest tests/unit/test_campaign_manager.py

# Run tests matching a pattern
poetry run pytest -k "test_campaign"

# Run integration tests only
poetry run pytest -m integration
```

### Test Markers

Use pytest markers to categorize tests:

- `@pytest.mark.unit`: Unit tests
- `@pytest.mark.integration`: Integration tests
- `@pytest.mark.e2e`: End-to-end tests
- `@pytest.mark.slow`: Slow-running tests
- `@pytest.mark.asyncio`: Async tests

## Documentation

### API Documentation

- Use docstrings for all public functions and classes
- Include parameter types, return types, and exceptions
- Add usage examples where helpful

### User Documentation

- Keep README.md updated with latest features
- Add examples to the `examples/` directory
- Update installation and configuration instructions
- Document breaking changes in CHANGELOG.md

### Building Documentation

```bash
# Build documentation locally
poetry run mkdocs build

# Serve documentation with live reload
poetry run mkdocs serve
```

## Community

### Getting Help

- **GitHub Discussions**: For questions and general discussion
- **Issues**: For bug reports and feature requests
- **Email**: team@mercenary-growth.com for private inquiries

### Communication Guidelines

- Be respectful and professional
- Provide context and details in your questions
- Search existing issues and discussions before posting
- Use clear, descriptive titles for issues and PRs

### Recognition

Contributors will be recognized in:
- CONTRIBUTORS.md file
- Release notes for significant contributions
- Project documentation and README

## Release Process

### Versioning

We follow [Semantic Versioning](https://semver.org/):
- **MAJOR**: Incompatible API changes
- **MINOR**: New functionality in a backward-compatible manner
- **PATCH**: Backward-compatible bug fixes

### Release Checklist

For maintainers preparing releases:

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Create release branch
4. Run full test suite
5. Build and test package
6. Create GitHub release
7. Deploy to PyPI
8. Update documentation

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Mercenary Growth Operator! Your efforts help make this project better for everyone.