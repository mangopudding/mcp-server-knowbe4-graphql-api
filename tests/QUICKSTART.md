# Test Suite Quick Start

## Running Tests

### First Time Setup

```bash
# Install test dependencies
pip install -r setup/requirements-test.txt
```

### Run Tests

```bash
# Navigate to tests directory
cd tests

# Run all tests
./run_tests.sh

# Run with coverage report
./run_tests.sh coverage

# Run specific categories
./run_tests.sh unit        # Unit tests only
./run_tests.sh security    # Security tests only
./run_tests.sh fast        # Fast tests (skip slow)
```

### Direct Pytest Usage

```bash
cd tests

# All tests
pytest . -v

# Specific file
pytest test_graphql_tools.py -v

# Specific test
pytest test_graphql_tools.py::TestPIIFieldDetection::test_pii_field_blocking_email -v

# With coverage
pytest . --cov=../mcp-server --cov-report=term-missing -v
```

## Expected Results

```
===============================================
KnowBe4 MCP Server - Test Suite
===============================================

Running all tests with coverage

....................................................... [ 39%]
.......................................................[ 78%]
.....................................                  [100%]

133 passed in 8.5s

---------- coverage: platform darwin, python 3.10.0 -----------
Name                        Stmts   Miss  Cover   Missing
---------------------------------------------------------
mcp-server/audit_logger.py     120      18    85%
mcp-server/graphql_tools.py    320      45    86%
...
---------------------------------------------------------
TOTAL                         1520     185    88%

===============================================
✓ All tests passed!
===============================================
```

## What's Being Tested

✅ **GraphQL Tools** (50+ tests)
- Query validation and execution
- PII field detection
- Rate limiting
- Schema introspection

✅ **Audit Logger** (30+ tests)
- Query logging with hashing
- Security event logging
- JSON Lines format

✅ **Conversation Logger** (35+ tests)
- User interaction tracking
- Tool call logging
- Processing steps

✅ **Query Library** (30+ tests)
- Query retrieval
- Caching (TTL, expiration)
- Cache security

## Troubleshooting

### Import Errors
```bash
# Ensure you're in the tests directory
cd tests
pytest . -v
```

### Pytest Not Found
```bash
pip install -r setup/requirements-test.txt
```

### Tests Fail
```bash
# Show more detail
pytest . -vv --showlocals
```

## Next Steps

- See [README.md](README.md) for complete documentation
- See [docs/TESTING.md](/docs/TESTING.md) for implementation details
