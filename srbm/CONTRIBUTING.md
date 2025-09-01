# Contributing to SRBM

We welcome contributions to the Smart Risk-Based Brokering Module (SRBM)! This document provides guidelines for contributing to the project.

## Code of Conduct

This project adheres to our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code.

## How to Contribute

### Reporting Issues

Before creating an issue, please check the existing issues to avoid duplicates. When creating an issue:

1. Use a clear and descriptive title
2. Provide detailed steps to reproduce the problem
3. Include relevant system information (OS, Python version, etc.)
4. Add labels to categorize the issue

### Feature Requests

We welcome feature requests! Please:

1. Check existing feature requests first
2. Clearly describe the feature and its use case
3. Explain how it aligns with the GROWTH project goals
4. Consider providing a design proposal

### Pull Requests

#### Before You Start

1. Fork the repository
2. Create a feature branch from `main`
3. Ensure you have the development environment set up

#### Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/srbm.git
cd srbm

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run tests to ensure everything works
pytest
```

#### Development Workflow

1. **Branch Naming**: Use descriptive branch names:
   - `feature/add-new-connector`
   - `fix/risk-scoring-bug`
   - `docs/update-api-docs`

2. **Commit Convention**: Follow conventional commits:
   ```
   type(scope): description
   
   [optional body]
   
   [optional footer]
   ```
   
   Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`
   
   Examples:
   - `feat(ingestion): add SensorThings API connector`
   - `fix(risk-scoring): correct MCDM weight normalization`
   - `docs(api): update OpenAPI specification`

3. **Code Quality**:
   - Follow PEP 8 style guidelines
   - Use type hints for all functions
   - Add docstrings for public APIs
   - Maintain test coverage above 80%

4. **Testing**:
   ```bash
   # Run all tests
   pytest
   
   # Run with coverage
   pytest --cov=src --cov-report=html
   
   # Run specific test categories
   pytest tests/unit/
   pytest tests/integration/
   pytest tests/e2e/
   ```

5. **Linting and Formatting**:
   ```bash
   # Format code
   black src/ tests/
   
   # Sort imports
   isort src/ tests/
   
   # Lint code
   ruff src/ tests/
   
   # Type checking
   mypy src/
   ```

#### Pull Request Guidelines

1. **Before Submitting**:
   - Ensure all tests pass
   - Update documentation if needed
   - Add tests for new functionality
   - Update CHANGELOG.md if applicable

2. **PR Description**:
   - Reference related issues
   - Describe changes clearly
   - Include breaking changes if any
   - Add screenshots for UI changes

3. **Review Process**:
   - All PRs require at least one review
   - Address reviewer feedback promptly
   - Ensure CI checks pass
   - Squash commits if requested

#### Developer Certificate of Origin

All contributions must include a sign-off indicating agreement with the Developer Certificate of Origin:

```
Signed-off-by: Your Name <your.email@example.com>
```

Add this with: `git commit -s`

## Development Guidelines

### Project Structure

```
srbm/
├── services/           # Microservices
│   ├── ingestion/     # Data ingestion service
│   ├── enrichment/    # LLM and feature enrichment
│   ├── risk_scoring/  # Risk assessment and forecasting
│   ├── matchmaking/   # Insurance and subsidy matching
│   ├── api_gateway/   # REST and async API gateway
│   └── explainability/ # AI explainability service
├── libs/              # Shared libraries
│   ├── mcdm/         # Multi-criteria decision making
│   ├── vmd/          # Variational mode decomposition
│   ├── ga/           # Genetic algorithms
│   └── dt_schemas/   # Digital twin schemas
├── infra/            # Infrastructure as code
├── tests/            # Test suites
├── docs/             # Documentation
└── examples/         # Usage examples
```

### Coding Standards

#### Python

- Python 3.11+
- Use type hints everywhere
- Follow PEP 8 with line length of 88 characters
- Use dataclasses or Pydantic models for data structures
- Prefer composition over inheritance
- Use dependency injection for testability

#### API Design

- Follow RESTful principles
- Use OpenAPI 3.0+ specifications
- Include comprehensive examples
- Implement proper error handling
- Support pagination for list endpoints
- Use semantic versioning for API versions

#### Database

- Use Alembic for migrations
- Include proper indexes
- Follow PostgreSQL best practices
- Use PostGIS for spatial data
- Implement soft deletes where appropriate

#### Testing

- Write tests for all public APIs
- Use pytest fixtures for common setup
- Mock external dependencies
- Include integration tests for critical paths
- Use property-based testing where applicable

### Security Guidelines

- Never commit secrets or API keys
- Use environment variables for configuration
- Implement proper authentication and authorization
- Validate all inputs
- Use HTTPS in production
- Follow OWASP guidelines
- Implement rate limiting

### Documentation

- Update docs with code changes
- Use clear, concise language
- Include code examples
- Document breaking changes
- Keep README up to date
- Use proper Markdown formatting

## Release Process

1. **Version Bumping**: Follow semantic versioning (MAJOR.MINOR.PATCH)
2. **Changelog**: Update CHANGELOG.md with new changes
3. **Testing**: Ensure all tests pass on multiple Python versions
4. **Tagging**: Create and push version tags
5. **Release Notes**: Write comprehensive release notes

## Getting Help

- **Documentation**: Check docs/ directory
- **Issues**: Search existing GitHub issues
- **Discussions**: Use GitHub Discussions for questions
- **Email**: Contact the maintainers at growth-dev@example.com

## Recognition

Contributors will be recognized in:
- CONTRIBUTORS.md file
- Release notes for significant contributions
- Project presentations and papers (with permission)

Thank you for contributing to SRBM and the GROWTH project!
