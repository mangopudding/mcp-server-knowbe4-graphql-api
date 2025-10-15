"""
Unit tests for GraphQL query depth validation (C2: SECURITY FIX)

Tests the _check_query_depth() method to ensure deeply nested queries
are properly blocked to prevent DoS attacks.
"""

import os
import pytest
from unittest.mock import Mock, patch
from graphql_tools import GraphQLTools, GraphQLQueryError


class TestQueryDepthValidation:
    """Test query depth validation"""

    def test_shallow_query_passes(self, graphql_tools):
        """Test that shallow queries pass validation"""
        query = """
        query {
            account {
                id
                displayName
            }
        }
        """
        # Should not raise any exception
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_moderate_depth_query_passes(self, graphql_tools):
        """Test that moderate depth queries pass validation"""
        query = """
        query {
            account {
                users {
                    nodes {
                        groups {
                            nodes {
                                id
                            }
                        }
                    }
                }
            }
        }
        """
        # Depth is about 6-7, should pass with max_depth=10
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_deeply_nested_query_fails(self, graphql_tools):
        """Test that deeply nested queries are rejected"""
        # Create a query with 15 levels of nesting (plus 1 for account block = 16 total)
        deep_query = "query { " * 15 + "account { id }" + " }" * 15

        with pytest.raises(GraphQLQueryError) as exc_info:
            graphql_tools._check_query_depth(deep_query, max_depth=10)

        assert "nesting exceeds maximum depth" in str(exc_info.value)
        assert "(16 > 10)" in str(exc_info.value)  # 15 query blocks + 1 account block

    def test_exact_depth_limit_passes(self, graphql_tools):
        """Test that queries at exact depth limit pass"""
        # Create a query with exactly 9 query blocks + 1 account block = 10 total
        query = "query { " * 9 + "account { id }" + " }" * 9

        # Should pass with max_depth=10 (exactly at limit)
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_one_over_depth_limit_fails(self, graphql_tools):
        """Test that queries one level over the limit fail"""
        # Create a query with 10 query blocks + 1 account block = 11 total (one over limit)
        query = "query { " * 10 + "account { id }" + " }" * 10

        with pytest.raises(GraphQLQueryError) as exc_info:
            graphql_tools._check_query_depth(query, max_depth=10)

        assert "nesting exceeds maximum depth" in str(exc_info.value)
        assert "(11 > 10)" in str(exc_info.value)  # 10 query blocks + 1 account block

    def test_custom_max_depth(self, graphql_tools):
        """Test that custom max_depth parameter works"""
        # Create a query with 5 query blocks + 1 account block = 6 total
        query = "query { " * 5 + "account { id }" + " }" * 5

        # Should fail with max_depth=3
        with pytest.raises(GraphQLQueryError) as exc_info:
            graphql_tools._check_query_depth(query, max_depth=3)

        assert "nesting exceeds maximum depth" in str(exc_info.value)
        assert "(6 > 3)" in str(exc_info.value)  # 5 query blocks + 1 account block

    def test_environment_variable_max_depth(self, graphql_tools):
        """Test that MAX_QUERY_DEPTH environment variable is respected"""
        # Create a query with 8 query blocks + 1 account block = 9 total
        query = "query { " * 8 + "account { id }" + " }" * 8

        # Test with env var set to 5
        with patch.dict(os.environ, {'MAX_QUERY_DEPTH': '5'}):
            with pytest.raises(GraphQLQueryError) as exc_info:
                graphql_tools._check_query_depth(query, max_depth=None)

            assert "nesting exceeds maximum depth" in str(exc_info.value)
            assert "(9 > 5)" in str(exc_info.value)  # 8 query blocks + 1 account block

    def test_default_max_depth_from_env(self, graphql_tools):
        """Test that default max_depth is 10 when env var not set"""
        # Create a query with 12 query blocks + 1 account block = 13 total
        query = "query { " * 12 + "account { id }" + " }" * 12

        # Remove env var if it exists
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(GraphQLQueryError) as exc_info:
                graphql_tools._check_query_depth(query, max_depth=None)

            # Should use default of 10
            assert "nesting exceeds maximum depth" in str(exc_info.value)
            assert "(13 > 10)" in str(exc_info.value)  # 12 query blocks + 1 account block

    def test_empty_query(self, graphql_tools):
        """Test that empty query doesn't cause errors"""
        query = ""
        # Should not raise any exception
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_query_with_no_braces(self, graphql_tools):
        """Test query with no curly braces"""
        query = "query GetAccount id displayName"
        # Should not raise any exception (depth is 0)
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_unbalanced_braces_opening(self, graphql_tools):
        """Test query with more opening than closing braces"""
        # This query has unbalanced braces (GraphQL syntax error, but depth check should handle it)
        query = "query { account { id"  # Missing closing braces

        # The depth check counts braces, so this will still be checked
        # It won't raise a depth error since max_seen is only 2
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_complex_real_world_query(self, graphql_tools):
        """Test a complex but valid real-world query"""
        query = """
        query GetUserTrainingData {
            account {
                users(first: 100) {
                    nodes {
                        id
                        firstName
                        lastName
                        groups {
                            nodes {
                                id
                                name
                            }
                        }
                    }
                }
            }
        }
        """
        # This has reasonable depth (about 5-6 levels), should pass
        graphql_tools._check_query_depth(query, max_depth=10)


class TestQueryDepthInValidateQuery:
    """Test that depth validation is properly integrated in validate_query()"""

    def test_validate_query_rejects_deep_nesting(self, graphql_tools):
        """Test that validate_query includes depth check"""
        deep_query = "query { " * 15 + "account { id }" + " }" * 15

        with pytest.raises(GraphQLQueryError) as exc_info:
            graphql_tools.validate_query(deep_query)

        assert "nesting exceeds maximum depth" in str(exc_info.value)

    def test_validate_query_allows_normal_depth(self, graphql_tools):
        """Test that validate_query allows normal depth queries"""
        query = """
        query {
            account {
                users {
                    nodes {
                        id
                    }
                }
            }
        }
        """
        # Should not raise any exception
        graphql_tools.validate_query(query)

    def test_depth_check_happens_after_other_validations(self, graphql_tools):
        """Test that depth check is part of the validation pipeline"""
        # Create a query that would fail multiple validations
        # (mutation + deep nesting)
        deep_mutation = "mutation { " * 15 + "deleteUser(id: 1) { success }" + " }" * 15

        # Should fail on mutation check first (which comes before depth check)
        with pytest.raises(GraphQLQueryError) as exc_info:
            graphql_tools.validate_query(deep_mutation)

        assert "mutation" in str(exc_info.value).lower()


class TestQueryDepthSecurityLogging:
    """Test that security events are logged for depth violations"""

    def test_depth_violation_logged_to_audit(self, graphql_tools, audit_logger):
        """Test that depth violations are logged as security events"""
        deep_query = "query { " * 15 + "account { id }" + " }" * 15

        # Mock the log_security_event method
        audit_logger.log_security_event = Mock()

        try:
            graphql_tools._check_query_depth(deep_query, max_depth=10)
        except GraphQLQueryError:
            pass  # Expected to fail

        # Verify security event was logged
        audit_logger.log_security_event.assert_called_once()
        call_args = audit_logger.log_security_event.call_args

        # Check the event type
        assert call_args[0][0] == "query_depth_exceeded"

        # Check the error message
        assert "nesting exceeds maximum depth" in call_args[0][1]

        # Check the severity
        assert call_args[1]["severity"] == "high"

    def test_no_logging_for_valid_depth(self, graphql_tools, audit_logger):
        """Test that valid queries don't trigger security logging"""
        query = """
        query {
            account {
                id
            }
        }
        """

        # Mock the log_security_event method
        audit_logger.log_security_event = Mock()

        graphql_tools._check_query_depth(query, max_depth=10)

        # Should not have logged any security event
        audit_logger.log_security_event.assert_not_called()


class TestQueryDepthEdgeCases:
    """Test edge cases and boundary conditions"""

    def test_query_with_only_opening_braces(self, graphql_tools):
        """Test query with only opening braces"""
        query = "{{{{{{{{{"

        with pytest.raises(GraphQLQueryError):
            graphql_tools._check_query_depth(query, max_depth=5)

    def test_query_with_only_closing_braces(self, graphql_tools):
        """Test query with only closing braces"""
        query = "}}}}}}}}}"

        # Closing braces don't increase depth, so this should pass
        graphql_tools._check_query_depth(query, max_depth=5)

    def test_query_with_mixed_braces_in_strings(self, graphql_tools):
        """Test that braces in strings are still counted"""
        # Note: This is a limitation of the simple brace-counting approach
        # In a real GraphQL parser, braces in strings would be ignored
        query = '''
        query {
            account {
                notes(filter: "{ test }") {
                    id
                }
            }
        }
        '''
        # The braces in the string "{ test }" will be counted
        # This is acceptable for security purposes (erring on the side of caution)
        graphql_tools._check_query_depth(query, max_depth=10)

    def test_zero_max_depth(self, graphql_tools):
        """Test that max_depth=0 rejects all queries with braces"""
        query = "query { account { id } }"

        with pytest.raises(GraphQLQueryError):
            graphql_tools._check_query_depth(query, max_depth=0)

    def test_very_large_max_depth(self, graphql_tools):
        """Test with very large max_depth value"""
        query = "query { " * 50 + "account { id }" + " }" * 50

        # Should pass with max_depth=100
        graphql_tools._check_query_depth(query, max_depth=100)

        # Should fail with max_depth=40
        with pytest.raises(GraphQLQueryError):
            graphql_tools._check_query_depth(query, max_depth=40)

    def test_negative_max_depth_treated_as_zero(self, graphql_tools):
        """Test that negative max_depth is handled gracefully"""
        query = "query { account { id } }"

        # Negative max_depth should cause any query with braces to fail
        with pytest.raises(GraphQLQueryError):
            graphql_tools._check_query_depth(query, max_depth=-1)

    def test_multiline_query_with_comments(self, graphql_tools):
        """Test that comments don't affect depth calculation"""
        query = """
        query {
            # This is a comment with { braces }
            account {
                # Another comment { { { }
                users {
                    nodes {
                        id
                    }
                }
            }
        }
        """
        # Comments contain braces, but they'll still be counted
        # This is acceptable for security (defense in depth)
        graphql_tools._check_query_depth(query, max_depth=10)
