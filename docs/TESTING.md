# Testing Guide

**Complete testing documentation is located in [tests/README.md](/tests/README.md)**

## Quick Start

```bash
# Install test dependencies
pip install -r setup/requirements-test.txt

# Navigate to tests directory and run all tests
cd tests
./run_tests.sh
```

## Test Statistics

- **Total Test Cases:** 248
- **Test Pass Rate:** 100% (248/248 passing)
- **Test Coverage:** 82%+
- **Execution Time:** <10 seconds

## Common Test Commands

```bash
cd tests

# Run all tests with coverage
./run_tests.sh all

# Run security tests only
./run_tests.sh security

# Run fast tests (exclude slow)
./run_tests.sh fast

# View coverage report
./run_tests.sh coverage && open htmlcov/index.html
```

## For Complete Documentation

See **[tests/README.md](/tests/README.md)** for:

- Detailed test coverage breakdown
- All test modes and commands
- Writing new tests guide
- Debugging failed tests
- CI/CD integration
- Best practices
- Troubleshooting

---

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok
