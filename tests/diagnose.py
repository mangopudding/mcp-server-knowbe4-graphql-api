#!/usr/bin/env python3
"""
Diagnostic script for KnowBe4 GraphQL MCP Server
Tests server startup and captures detailed logs
"""

import subprocess
import sys
import os
from pathlib import Path
import time

print("=" * 80)
print("KnowBe4 GraphQL MCP Server - Diagnostic Tool")
print("=" * 80)
print()

# Check Python version
print("[1] Checking Python version...")
print(f"    Python: {sys.version}")
print()

# Check working directory
print("[2] Checking working directory...")
cwd = Path.cwd()
print(f"    Directory: {cwd}")
print()

# Check required files
print("[3] Checking required files...")
required_files = {
    "main.py": "Main server script",
    "graphql_tools.py": "GraphQL tools module",
    "audit_logger.py": "Audit logger module",
    ".env": "Environment configuration",
    "schema.json": "GraphQL schema",
    "venv/bin/python": "Virtual environment Python"
}

all_files_present = True
for file, description in required_files.items():
    file_path = cwd / file
    if file_path.exists():
        size = file_path.stat().st_size
        print(f"    ✓ {file} ({description}) - {size:,} bytes")
    else:
        print(f"    ✗ {file} ({description}) - MISSING")
        all_files_present = False

print()

if not all_files_present:
    print("ERROR: Required files are missing. Cannot proceed with diagnostic.")
    sys.exit(1)

# Check environment variables
print("[4] Checking environment variables...")
from dotenv import load_dotenv
load_dotenv()

env_vars = {
    "GRAPHQL_ENDPOINT": "GraphQL API endpoint",
    "GRAPHQL_API_KEY": "API authentication key",
    "GRAPHQL_SCHEMA_PATH": "Schema file path (optional)",
    "AUDIT_LOG_DIR": "Audit log directory (optional)",
    "PII_MODE": "PII mode setting (optional)"
}

for var, description in env_vars.items():
    value = os.getenv(var)
    if value:
        if "KEY" in var or "TOKEN" in var:
            display_value = value[:10] + "..." if len(value) > 10 else "***"
        else:
            display_value = value
        print(f"    ✓ {var}: {display_value}")
    else:
        if var in ["GRAPHQL_ENDPOINT", "GRAPHQL_API_KEY"]:
            print(f"    ✗ {var}: NOT SET (REQUIRED)")
        else:
            print(f"    - {var}: not set (optional)")

print()

# Test imports
print("[5] Testing module imports...")
try:
    sys.path.insert(0, str(cwd))
    from audit_logger import AuditLogger
    print("    ✓ AuditLogger imported")
    from graphql_tools import GraphQLTools
    print("    ✓ GraphQLTools imported")
    from fastmcp import FastMCP
    print("    ✓ FastMCP imported")
    print()
except Exception as e:
    print(f"    ✗ Import error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Try to start the server with detailed logging
print("[6] Attempting to start server...")
print("    Running: venv/bin/python main.py")
print("    (Server will run for 5 seconds to capture startup logs)")
print()
print("-" * 80)

try:
    process = subprocess.Popen(
        ["venv/bin/python", "main.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=str(cwd)
    )

    # Wait for 5 seconds to capture startup
    time.sleep(5)

    # Terminate the process
    process.terminate()

    try:
        stdout, stderr = process.communicate(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        stdout, stderr = process.communicate()

    print("STDOUT:")
    print(stdout if stdout else "    (no output)")
    print()
    print("STDERR:")
    print(stderr if stderr else "    (no errors)")
    print()

    print("-" * 80)

    # Check if server started successfully
    if "Server initialized successfully" in stderr or "Server ready" in stderr:
        print()
        print("✓ Server started successfully!")
        print()
        print("Logs indicate the server is working. If you're having issues with")
        print("Claude Desktop, check the Claude Desktop logs at:")
        print("    ~/Library/Logs/Claude/mcp*.log")
    elif "ERROR" in stderr:
        print()
        print("✗ Server failed to start. Check error messages above.")
        print()
    else:
        print()
        print("? Server status unclear. Review output above.")
        print()

except Exception as e:
    print(f"✗ Failed to start server: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 80)
print("Diagnostic complete")
print("=" * 80)
print()
print("If server started successfully but Claude Desktop can't connect:")
print("1. Check Claude Desktop logs: ~/Library/Logs/Claude/mcp*.log")
print("2. Verify claude_desktop_config.json has correct paths")
print("3. Restart Claude Desktop after config changes")
print("4. Check audit_logs/ directory for server activity")
print()
