#!/bin/bash
# Test runner script for KnowBe4 MCP Server
# Runs all tests with coverage reporting

set -e  # Exit on error

echo "==============================================="
echo "KnowBe4 MCP Server - Test Suite"
echo "==============================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if virtual environment is activated
if [[ -z "${VIRTUAL_ENV}" ]]; then
    echo -e "${YELLOW}Warning: No virtual environment detected${NC}"
    echo "Consider activating your venv: source venv/bin/activate"
    echo ""
fi

# Check if pytest is installed
if ! python -m pytest --version &> /dev/null; then
    echo -e "${RED}Error: pytest not installed${NC}"
    echo "Install test dependencies: pip install -r setup/requirements-test.txt"
    exit 1
fi

# Parse command line arguments
TEST_TYPE="${1:-all}"
VERBOSE="${2:-}"

echo "Running tests..."
echo ""

case $TEST_TYPE in
    "unit")
        echo -e "${GREEN}Running unit tests only${NC}"
        python -m pytest tests/ -m "unit" -v $VERBOSE
        ;;
    "security")
        echo -e "${GREEN}Running security tests only${NC}"
        python -m pytest tests/ -m "security" -v $VERBOSE
        ;;
    "integration")
        echo -e "${GREEN}Running integration tests only${NC}"
        python -m pytest tests/ -m "integration" -v $VERBOSE
        ;;
    "fast")
        echo -e "${GREEN}Running fast tests only (excluding slow tests)${NC}"
        python -m pytest tests/ -m "not slow" $VERBOSE
        ;;
    "coverage")
        echo -e "${GREEN}Running tests with detailed coverage report${NC}"
        python -m pytest tests/ --cov=mcp-server --cov-report=html --cov-report=term-missing -v
        echo ""
        echo -e "${GREEN}Coverage report generated: htmlcov/index.html${NC}"
        ;;
    "specific")
        if [ -z "$2" ]; then
            echo -e "${RED}Error: Please specify a test file${NC}"
            echo "Usage: ./run_tests.sh specific tests/test_graphql_tools.py"
            exit 1
        fi
        echo -e "${GREEN}Running specific test: $2${NC}"
        python -m pytest "$2" -v
        ;;
    "all"|*)
        echo -e "${GREEN}Running all tests with coverage${NC}"
        python -m pytest tests/ -v $VERBOSE
        ;;
esac

TEST_EXIT_CODE=$?

echo ""
echo "==============================================="

if [ $TEST_EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}✓ All tests passed!${NC}"
else
    echo -e "${RED}✗ Some tests failed${NC}"
fi

echo "==============================================="

exit $TEST_EXIT_CODE
