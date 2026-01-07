# Contributing to Tomcat Doctor

First off, thank you for considering contributing to Tomcat Doctor! It's people like you that make Tomcat Doctor a great tool for the community.

## Code of Conduct

This project and everyone participating in it is governed by our [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check the existing issues as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

* **Use a clear and descriptive title** for the issue
* **Describe the exact steps to reproduce the problem** with as much detail as possible
* **Provide specific examples** to demonstrate the steps
* **Describe the behavior you observed** after following the steps
* **Explain which behavior you expected to see instead** and why
* **Include logs, screenshots, and configuration files** if relevant
* **Describe your environment**: OS, Java version, Tomcat version, Python version

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

* **Use a clear and descriptive title**
* **Provide a step-by-step description** of the suggested enhancement
* **Provide specific examples** to demonstrate the use case
* **Describe the current behavior** and **explain the expected behavior**
* **Explain why this enhancement would be useful** to most users

### Pull Requests

* Fill in the required template
* Follow the coding style guides (see below)
* Include tests when adding new features
* Update documentation when changing functionality
* End all files with a newline
* Avoid platform-dependent code

## Development Setup

### Prerequisites

* **Java 17 or higher** (for the agent)
* **Maven 3.6+** (for building the agent)
* **Python 3.9 or higher** (for the analyzer)
* **Bash 4.0+** (for deployment scripts)

### Setting Up Your Development Environment

1. **Fork and clone the repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/tomcat-doctor.git
   cd tomcat-doctor
   ```

2. **Build the Java agent**:
   ```bash
   cd tomcat-doctor/agent
   mvn clean package
   ```

3. **Set up Python environment**:
   ```bash
   cd ../analyzer
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   pip install -e ".[dev]"
   ```

4. **Run tests**:
   ```bash
   # Java tests
   cd tomcat-doctor/agent
   mvn test
   
   # Python tests
   cd ../analyzer
   pytest tests/
   ```

## Coding Style Guides

### Java Code Style

* Follow standard Java conventions
* Use **4 spaces** for indentation (not tabs)
* Maximum line length: **120 characters**
* Use meaningful variable and method names
* Add JavaDoc comments for public APIs
* Keep methods focused and small (single responsibility)
* Follow SOLID principles

### Python Code Style

* Follow **PEP 8** style guide
* Use **4 spaces** for indentation (not tabs)
* Maximum line length: **100 characters** (88 for Black formatter)
* Use type hints for function signatures
* Add docstrings for all public functions and classes
* Use meaningful variable names (avoid single-letter variables except in loops)
* Run `black` formatter before committing
* Run `pylint` and address warnings

```bash
# Format code
black .

# Check code quality
pylint **/*.py
mypy .
```

### Bash Code Style

* Follow the existing style in `deploy/` scripts
* Use **2 spaces** for indentation
* Always use `set -euo pipefail` at the top of scripts
* Quote variables: `"${VAR}"` not `$VAR`
* Use `[[ ]]` instead of `[ ]` for conditionals
* Add comments for non-obvious logic
* Run `shellcheck` if available
* Keep functions small and focused

```bash
# Check shell scripts
shellcheck deploy/*.sh deploy/lib/*.sh
```

## Testing Guidelines

### Writing Tests

* **Unit tests**: Test individual functions and classes in isolation
* **Integration tests**: Test interactions between components
* **Edge cases**: Always test boundary conditions and error cases
* **Test naming**: Use descriptive names that explain what is being tested

### Java Tests

* Use **JUnit 5** for Java tests
* Place tests in `src/test/java/` directory
* Test file naming: `*Test.java` (e.g., `DoctorAgentTest.java`)
* Use `@Test`, `@BeforeEach`, `@AfterEach` annotations

### Python Tests

* Use **pytest** framework
* Place tests in `tests/` directory
* Test file naming: `test_*.py` (e.g., `test_engine.py`)
* Test function naming: `test_*` (e.g., `test_evaluate_rules_thread_exhaustion`)
* Use fixtures for common setup
* Mock external dependencies (SMTP, file I/O when appropriate)

Example Python test:
```python
def test_load_snapshots_groups_by_tomcat_key():
    """Test that snapshots are correctly grouped by host and tomcat name."""
    # Arrange
    snapshots_root = Path("test_data/snapshots")
    
    # Act
    result = load_snapshots(snapshots_root)
    
    # Assert
    assert len(result) > 0
    for key in result.keys():
        assert isinstance(key, TomcatKey)
        assert key.host_name
        assert key.tomcat_name
```

## Documentation

* Update the README.md if you change functionality
* Add comments for complex logic
* Update relevant docs in `docs/` directory
* Include examples in documentation
* Keep language clear and concise

## Git Commit Messages

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests liberally after the first line
* Consider starting the commit message with an applicable emoji:
    * 🎨 `:art:` when improving the format/structure of the code
    * 🐎 `:racehorse:` when improving performance
    * 🔧 `:wrench:` when fixing something
    * 📝 `:memo:` when writing docs
    * 🐛 `:bug:` when fixing a bug
    * 🔥 `:fire:` when removing code or files
    * ✅ `:white_check_mark:` when adding tests
    * 🔒 `:lock:` when dealing with security

Example:
```
Add multi-VM correlation support to analyzer

- Implement cross-host snapshot correlation
- Add new metrics for distributed thread analysis
- Update documentation with examples

Fixes #123
```

## Pull Request Process

1. **Update documentation** for any user-facing changes
2. **Add or update tests** to cover your changes
3. **Ensure all tests pass** locally before submitting
4. **Run linters and formatters** (black, pylint, shellcheck)
5. **Update the README.md** if adding new features
6. **Create a descriptive PR title** and include:
   * What changes were made
   * Why the changes are needed
   * How to test the changes
   * Screenshots (if UI changes)
   * Related issues (if any)

7. **Request review** from maintainers
8. **Address review feedback** promptly and professionally
9. **Squash commits** if requested by maintainers

## Project Structure

Understanding the project structure helps in contributing:

```
tomcat-doctor/
├── tomcat-doctor/
│   ├── agent/              # Java agent (collects JVM metrics)
│   │   ├── DoctorAgent.java
│   │   ├── collectors/     # Thread and metric collectors
│   │   ├── config/         # Configuration examples
│   │   └── pom.xml
│   ├── analyzer/           # Python analyzer (diagnosis engine)
│   │   ├── engine.py       # Main entry point
│   │   ├── correlation.py  # Snapshot loading and metrics
│   │   ├── rules/          # Rule engine
│   │   ├── alerting/       # Email/alert integrations
│   │   └── output/         # Output writers
│   ├── docs/               # Architecture documentation
│   └── samples/            # Example snapshots for testing
├── deploy/                 # Deployment framework
│   ├── deploy.sh           # Orchestrator script
│   ├── deploy_remote.sh    # Per-VM executor
│   ├── lib/                # Shared libraries
│   ├── apps/               # Application configs
│   └── inventory/          # Host inventories
└── README.md
```

## Module Responsibilities

### Agent (`tomcat-doctor/agent/`)
* Attaches to Tomcat JVM via `-javaagent`
* Collects thread dumps, JVM metrics, GC stats
* Writes JSON snapshots to disk
* Zero external dependencies (except Jackson)

### Analyzer (`tomcat-doctor/analyzer/`)
* Reads snapshots from multiple Tomcat instances
* Correlates metrics across hosts and time windows
* Applies diagnostic rules
* Generates diagnosis reports (JSON + Markdown)
* Sends alerts via email (pluggable alerting)

### Deployment (`deploy/`)
* Bash-only, production-safe deployment framework
* Multi-VM orchestration with batching
* Automatic rollback on failure
* Strict locking and validation

## Release Process

(For maintainers)

1. Update version in `pom.xml` and `setup.py`
2. Update CHANGELOG.md
3. Create a release branch: `git checkout -b release/v0.2.0`
4. Run full test suite
5. Create a git tag: `git tag -a v0.2.0 -m "Release v0.2.0"`
6. Push tag: `git push origin v0.2.0`
7. GitHub Actions will build and create release artifacts

## Getting Help

* **GitHub Issues**: For bugs and feature requests
* **Discussions**: For questions and general discussion
* **Documentation**: Check the `docs/` directory

## Recognition

Contributors will be recognized in:
* CONTRIBUTORS.md file
* Release notes
* GitHub contributors page

Thank you for contributing to Tomcat Doctor! 🎉
