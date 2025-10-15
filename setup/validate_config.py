#!/usr/bin/env python3
"""
Configuration Validation Script for KnowBe4 GraphQL MCP Server

Validates environment setup before running the server.
Run this after initial setup to catch common configuration issues.

Usage:
    python setup/validate_config.py
    python setup/validate_config.py --fix  # Attempt to fix common issues
"""

import os
import sys
import json
import argparse
from pathlib import Path
from typing import List, Tuple, Dict, Any

# Color codes for terminal output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text: str):
    """Print a section header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^70}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 70}{Colors.END}\n")

def print_success(text: str):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_warning(text: str):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")

def print_error(text: str):
    """Print error message"""
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text: str):
    """Print info message"""
    print(f"{Colors.BLUE}ℹ {text}{Colors.END}")


class ConfigValidator:
    """Validates KnowBe4 GraphQL MCP Server configuration"""

    def __init__(self, project_root: Path, fix: bool = False):
        self.project_root = project_root
        self.fix = fix
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.successes: List[str] = []

    def validate_all(self) -> bool:
        """Run all validation checks"""
        print_header("KnowBe4 GraphQL MCP Server Configuration Validator")

        checks = [
            ("Python Version", self.check_python_version),
            ("Project Structure", self.check_project_structure),
            ("Environment File", self.check_env_file),
            ("GraphQL Schema", self.check_schema_file),
            ("Python Dependencies", self.check_dependencies),
            ("Log Directories", self.check_log_directories),
            ("File Permissions", self.check_permissions),
            ("Configuration Values", self.check_config_values),
        ]

        for check_name, check_func in checks:
            print(f"\n{Colors.BOLD}Checking {check_name}...{Colors.END}")
            check_func()

        # Print summary
        self.print_summary()

        return len(self.errors) == 0

    def check_python_version(self):
        """Check Python version is 3.10 or higher"""
        version = sys.version_info
        if version.major == 3 and version.minor >= 10:
            self.successes.append(f"Python {version.major}.{version.minor}.{version.micro}")
            print_success(f"Python {version.major}.{version.minor}.{version.micro} detected")
        else:
            self.errors.append(f"Python {version.major}.{version.minor} is too old")
            print_error(f"Python {version.major}.{version.minor} detected - requires Python 3.10+")

    def check_project_structure(self):
        """Check required directories and files exist"""
        required_dirs = [
            "mcp-server",
            "config",
            "setup",
        ]

        required_files = [
            "mcp-server/main.py",
            "mcp-server/graphql_tools.py",
            "mcp-server/audit_logger.py",
            "mcp-server/conversation_logger.py",
            "mcp-server/query_library.py",
            "config/.env.example",
        ]

        for dir_name in required_dirs:
            dir_path = self.project_root / dir_name
            if dir_path.exists():
                print_success(f"Directory exists: {dir_name}/")
            else:
                self.errors.append(f"Missing directory: {dir_name}/")
                print_error(f"Missing directory: {dir_name}/")

        for file_name in required_files:
            file_path = self.project_root / file_name
            if file_path.exists():
                print_success(f"File exists: {file_name}")
            else:
                self.errors.append(f"Missing file: {file_name}")
                print_error(f"Missing file: {file_name}")

    def check_env_file(self):
        """Check .env file exists and has required variables"""
        env_path = self.project_root / ".env"
        env_example_path = self.project_root / "config" / ".env.example"

        if not env_path.exists():
            self.warnings.append(".env file not found")
            print_warning(".env file not found")

            if self.fix and env_example_path.exists():
                print_info(f"Creating .env from .env.example...")
                import shutil
                shutil.copy(env_example_path, env_path)
                print_success("Created .env file - please edit with your values")
            else:
                print_info(f"Run: cp config/.env.example .env")
            return

        print_success(".env file exists")

        # Load and check required variables (requires python-dotenv)
        try:
            from dotenv import dotenv_values
            env_vars = dotenv_values(env_path)

            required_vars = ["GRAPHQL_ENDPOINT", "GRAPHQL_API_KEY"]
            for var in required_vars:
                if var in env_vars and env_vars[var] and env_vars[var] != "your_api_key_here":
                    print_success(f"{var} is set")
                else:
                    self.errors.append(f"{var} not configured")
                    print_error(f"{var} not configured in .env")

        except ImportError:
            self.warnings.append("python-dotenv not installed - skipping .env validation")
            print_warning("python-dotenv not installed - skipping detailed .env validation")
            print_info("Run: pip install -r setup/requirements.txt")
        except Exception as e:
            self.errors.append(f"Error loading .env: {e}")
            print_error(f"Error loading .env: {e}")

    def check_schema_file(self):
        """Check GraphQL schema file exists"""
        # Check environment for custom path
        try:
            from dotenv import load_dotenv
            load_dotenv(self.project_root / ".env")
        except ImportError:
            pass  # Will use default path if dotenv not available

        schema_path_str = os.getenv("GRAPHQL_SCHEMA_PATH", "config/schema.json")

        # Handle relative path
        if not os.path.isabs(schema_path_str):
            schema_path = self.project_root / schema_path_str
        else:
            schema_path = Path(schema_path_str)

        if schema_path.exists():
            print_success(f"Schema file exists: {schema_path}")

            # Check it's valid JSON
            try:
                with open(schema_path, 'r') as f:
                    schema_data = json.load(f)

                if "__schema" in schema_data:
                    types = schema_data["__schema"].get("types", [])
                    print_success(f"Schema is valid JSON with {len(types)} types")
                else:
                    self.warnings.append("Schema file doesn't contain __schema key")
                    print_warning("Schema file doesn't contain __schema key")

            except json.JSONDecodeError as e:
                self.errors.append(f"Schema file is not valid JSON: {e}")
                print_error(f"Schema file is not valid JSON: {e}")

        else:
            self.errors.append(f"Schema file not found: {schema_path}")
            print_error(f"Schema file not found: {schema_path}")
            print_info("Run: python setup/download_schema.py")

    def check_dependencies(self):
        """Check required Python packages are installed"""
        required_packages = [
            ("fastmcp", "fastmcp"),
            ("gql", "gql"),
            ("dotenv", "python-dotenv"),
            ("aiohttp", "aiohttp"),
        ]

        for package_name, import_name in required_packages:
            try:
                __import__(import_name)
                print_success(f"Package installed: {package_name}")
            except ImportError:
                self.errors.append(f"Missing package: {package_name}")
                print_error(f"Missing package: {package_name}")
                print_info("Run: pip install -r setup/requirements.txt")

    def check_log_directories(self):
        """Check log directories exist or can be created"""
        try:
            from dotenv import load_dotenv
            load_dotenv(self.project_root / ".env")
        except ImportError:
            pass  # Will use default paths if dotenv not available

        log_dirs = [
            ("AUDIT_LOG_DIR", "logs/audit"),
            ("CONVERSATION_LOG_DIR", "logs/conversation"),
        ]

        for env_var, default_path in log_dirs:
            log_dir_str = os.getenv(env_var, default_path)

            # Handle relative path
            if not os.path.isabs(log_dir_str):
                log_dir = self.project_root / log_dir_str
            else:
                log_dir = Path(log_dir_str)

            if log_dir.exists():
                print_success(f"Log directory exists: {log_dir}")
            else:
                self.warnings.append(f"Log directory missing: {log_dir}")
                print_warning(f"Log directory missing: {log_dir}")

                if self.fix:
                    try:
                        log_dir.mkdir(parents=True, exist_ok=True)
                        print_success(f"Created log directory: {log_dir}")
                    except Exception as e:
                        self.errors.append(f"Cannot create log directory: {e}")
                        print_error(f"Cannot create log directory: {e}")
                else:
                    print_info(f"Run: mkdir -p {log_dir}")

    def check_permissions(self):
        """Check file permissions"""
        paths_to_check = [
            (self.project_root / "mcp-server" / "main.py", "read"),
            (self.project_root / "logs", "write"),
        ]

        for path, access_type in paths_to_check:
            if not path.exists():
                continue

            if access_type == "read":
                if os.access(path, os.R_OK):
                    print_success(f"Can read: {path}")
                else:
                    self.errors.append(f"Cannot read: {path}")
                    print_error(f"Cannot read: {path}")

            elif access_type == "write":
                if os.access(path, os.W_OK):
                    print_success(f"Can write: {path}")
                else:
                    self.errors.append(f"Cannot write: {path}")
                    print_error(f"Cannot write: {path}")

    def check_config_values(self):
        """Check configuration values are valid"""
        try:
            from dotenv import load_dotenv
            load_dotenv(self.project_root / ".env")
        except ImportError:
            print_warning("python-dotenv not installed - using environment variables only")

        # Check endpoint is valid URL
        endpoint = os.getenv("GRAPHQL_ENDPOINT", "")
        if endpoint.startswith("https://"):
            print_success(f"Endpoint uses HTTPS: {endpoint}")
        elif endpoint.startswith("http://"):
            self.warnings.append("Endpoint uses HTTP (should use HTTPS)")
            print_warning("Endpoint uses HTTP (should use HTTPS)")
        else:
            self.errors.append(f"Invalid endpoint format: {endpoint}")
            print_error(f"Invalid endpoint format: {endpoint}")

        # Check API key is not placeholder
        api_key = os.getenv("GRAPHQL_API_KEY", "")
        if api_key and api_key != "your_api_key_here":
            print_success("API key is configured")
        else:
            self.errors.append("API key is placeholder or empty")
            print_error("API key is placeholder or empty")
            print_info("Set your actual KnowBe4 Product API key in .env")

        # Check PII mode is valid boolean
        pii_mode = os.getenv("PII_MODE", "false").lower()
        if pii_mode in ["true", "false"]:
            print_success(f"PII mode is valid: {pii_mode}")
        else:
            self.warnings.append(f"PII_MODE should be 'true' or 'false', got '{pii_mode}'")
            print_warning(f"PII_MODE should be 'true' or 'false', got '{pii_mode}'")

    def print_summary(self):
        """Print validation summary"""
        print_header("Validation Summary")

        print(f"{Colors.BOLD}Results:{Colors.END}")
        print(f"  {Colors.GREEN}Successes: {len(self.successes)}{Colors.END}")
        print(f"  {Colors.YELLOW}Warnings:  {len(self.warnings)}{Colors.END}")
        print(f"  {Colors.RED}Errors:    {len(self.errors)}{Colors.END}")

        if len(self.errors) == 0:
            print(f"\n{Colors.GREEN}{Colors.BOLD}✓ Configuration is valid!{Colors.END}")
            print(f"\nYou can now run the server:")
            print(f"  python mcp-server/main.py")
        else:
            print(f"\n{Colors.RED}{Colors.BOLD}✗ Configuration has errors{Colors.END}")
            print(f"\nPlease fix the errors above before running the server.")

            if not self.fix:
                print(f"\nTip: Run with --fix to automatically fix some issues:")
                print(f"  python setup/validate_config.py --fix")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Validate KnowBe4 GraphQL MCP Server configuration"
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Attempt to fix common issues automatically"
    )
    args = parser.parse_args()

    # Get project root (parent of setup/ directory)
    project_root = Path(__file__).parent.parent.resolve()

    # Run validation
    validator = ConfigValidator(project_root, fix=args.fix)
    success = validator.validate_all()

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
