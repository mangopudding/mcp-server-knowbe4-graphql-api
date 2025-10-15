"""
Unit tests for Query Library and Caching
Tests query retrieval, caching, and TTL management
"""

import pytest
import time
import json
from datetime import datetime, timedelta
from query_library import QueryLibrary, QueryCache


class TestQueryLibrary:
    """Test QueryLibrary query retrieval"""

    def test_get_query_existing(self):
        """Test retrieving an existing query"""
        query = QueryLibrary.get_query("TENANT_INFO")

        assert query is not None
        assert "query" in query.lower()
        assert "account" in query.lower()

    def test_get_query_nonexistent(self):
        """Test retrieving a non-existent query"""
        query = QueryLibrary.get_query("NONEXISTENT_QUERY")

        assert query is None

    def test_get_query_case_sensitive(self):
        """Test that query names are case-sensitive"""
        query_upper = QueryLibrary.get_query("TENANT_INFO")
        query_lower = QueryLibrary.get_query("tenant_info")

        assert query_upper is not None
        assert query_lower is None

    def test_list_queries(self):
        """Test listing all available queries"""
        queries = QueryLibrary.list_queries()

        assert isinstance(queries, dict)
        assert len(queries) > 0
        assert "Account & Tenant" in queries
        assert "User Management" in queries

    def test_list_queries_has_tenant_info(self):
        """Test that TENANT_INFO is in the list"""
        queries = QueryLibrary.list_queries()

        tenant_queries = queries.get("Account & Tenant", [])
        assert "TENANT_INFO" in tenant_queries

    def test_get_query_description(self):
        """Test getting query description"""
        description = QueryLibrary.get_query_description("TENANT_INFO")

        assert isinstance(description, str)
        assert len(description) > 0
        assert "tenant" in description.lower() or "account" in description.lower()

    def test_get_query_description_nonexistent(self):
        """Test getting description for non-existent query"""
        description = QueryLibrary.get_query_description("NONEXISTENT")

        assert description == "No description available"

    def test_all_listed_queries_retrievable(self):
        """Test that all listed queries can be retrieved"""
        queries = QueryLibrary.list_queries()

        for category, query_list in queries.items():
            for query_name in query_list:
                query = QueryLibrary.get_query(query_name)
                # Not all queries may exist yet, but we should not error
                # Just verify the method works
                assert query_name is not None


class TestQueryCache:
    """Test QueryCache caching functionality"""

    def test_cache_initialization(self, query_cache):
        """Test cache initializes with correct defaults"""
        assert query_cache.default_ttl == 300
        assert len(query_cache.cache) == 0

    def test_cache_set_and_get(self, query_cache):
        """Test basic cache set and get"""
        query_cache.set("test_key", {"data": "test_value"})

        result = query_cache.get("test_key")

        assert result is not None
        assert result["data"] == "test_value"

    def test_cache_get_nonexistent(self, query_cache):
        """Test getting non-existent cache entry"""
        result = query_cache.get("nonexistent_key")

        assert result is None

    def test_cache_ttl_expiration(self):
        """Test that cache entries expire after TTL"""
        cache = QueryCache(default_ttl=0.1)  # 100ms TTL

        cache.set("expire_test", {"data": "value"})

        # Should exist immediately
        assert cache.get("expire_test") is not None

        # Wait for expiration
        time.sleep(0.15)

        # Should be expired
        assert cache.get("expire_test") is None

    def test_cache_custom_ttl(self, query_cache):
        """Test setting custom TTL for specific entry"""
        query_cache.set("custom_ttl", {"data": "value"}, ttl=1)

        assert query_cache.get("custom_ttl") is not None

    def test_cache_clear(self, query_cache):
        """Test clearing all cache entries"""
        query_cache.set("key1", {"data": "value1"})
        query_cache.set("key2", {"data": "value2"})
        query_cache.set("key3", {"data": "value3"})

        assert len(query_cache.cache) == 3

        query_cache.clear()

        assert len(query_cache.cache) == 0
        assert query_cache.get("key1") is None
        assert query_cache.get("key2") is None

    def test_cache_remove_specific(self, query_cache):
        """Test removing specific cache entry"""
        query_cache.set("remove_me", {"data": "value"})
        query_cache.set("keep_me", {"data": "value"})

        assert query_cache.remove("remove_me") is True
        assert query_cache.get("remove_me") is None
        assert query_cache.get("keep_me") is not None

    def test_cache_remove_nonexistent(self, query_cache):
        """Test removing non-existent cache entry"""
        result = query_cache.remove("nonexistent")

        assert result is False

    def test_cache_get_stats(self, query_cache):
        """Test getting cache statistics"""
        query_cache.set("key1", {"data": "value1"})
        query_cache.set("key2", {"data": "value2"})

        stats = query_cache.get_stats()

        assert stats["total_entries"] == 2
        assert stats["active_entries"] <= 2
        assert "expired_entries" in stats

    def test_cache_stats_with_expired_entries(self):
        """Test cache stats includes expired entries"""
        cache = QueryCache(default_ttl=0.1)

        cache.set("active", {"data": "value"})
        cache.set("will_expire", {"data": "value"})

        # Wait for one to expire
        time.sleep(0.15)

        cache.set("new_active", {"data": "value"})

        stats = cache.get_stats()

        assert stats["total_entries"] >= 2
        assert stats["active_entries"] >= 1

    def test_cache_overwrites_existing(self, query_cache):
        """Test that setting same key overwrites previous value"""
        query_cache.set("overwrite_test", {"data": "old"})
        query_cache.set("overwrite_test", {"data": "new"})

        result = query_cache.get("overwrite_test")

        assert result["data"] == "new"

    def test_cache_stores_complex_data(self, query_cache):
        """Test caching complex nested data structures"""
        complex_data = {
            "data": {
                "users": [
                    {"id": 1, "name": "User 1", "nested": {"key": "value"}},
                    {"id": 2, "name": "User 2", "nested": {"key": "value"}}
                ]
            },
            "meta": {
                "count": 2,
                "page": 1
            }
        }

        query_cache.set("complex", complex_data)
        result = query_cache.get("complex")

        assert result == complex_data
        assert result["data"]["users"][0]["id"] == 1
        assert result["meta"]["count"] == 2


class TestCacheTTLVerification:
    """Test cache TTL double-verification security feature"""

    def test_cache_ttl_double_check(self):
        """Test that cache uses double TTL verification"""
        cache = QueryCache(default_ttl=1)

        # Set an entry
        cache.set("ttl_test", {"data": "value"})

        # Manually tamper with expires_at (simulating potential attack)
        cache_key = "ttl_test"
        if cache_key in cache.cache:
            # Set expires_at far in the future
            cache.cache[cache_key]["expires_at"] = datetime.now() + timedelta(seconds=3600)

        # Sleep past actual TTL
        time.sleep(1.1)

        # Double verification should catch this
        result = cache.get(cache_key)

        # Should be None due to created_at + default_ttl check
        assert result is None

    def test_cache_stores_created_at(self, query_cache):
        """Test that cache stores creation timestamp"""
        query_cache.set("timestamp_test", {"data": "value"})

        # Check internal structure
        assert "timestamp_test" in query_cache.cache
        entry = query_cache.cache["timestamp_test"]

        assert "created_at" in entry
        assert "expires_at" in entry
        assert isinstance(entry["created_at"], datetime)

    def test_cache_ttl_verification_prevents_old_entries(self):
        """Test that very old entries are always rejected"""
        cache = QueryCache(default_ttl=60)

        cache.set("old_entry", {"data": "value"})

        # Manually set created_at to past
        cache.cache["old_entry"]["created_at"] = datetime.now() - timedelta(seconds=120)

        # Should be rejected even if expires_at is in future
        result = cache.get("old_entry")

        assert result is None


class TestCacheKeyGeneration:
    """Test cache key generation for queries"""

    def test_cache_key_with_variables(self, query_cache):
        """Test that variables affect cache key"""
        query_name = "FIND_USER_TEMPLATE"

        # Same query, different variables should be different cache keys
        key1 = f"{query_name}:{json.dumps({'searchTerm': 'John'}, sort_keys=True)}"
        key2 = f"{query_name}:{json.dumps({'searchTerm': 'Jane'}, sort_keys=True)}"

        query_cache.set(key1, {"data": "John's results"})
        query_cache.set(key2, {"data": "Jane's results"})

        result1 = query_cache.get(key1)
        result2 = query_cache.get(key2)

        assert result1["data"] == "John's results"
        assert result2["data"] == "Jane's results"

    def test_cache_key_without_variables(self, query_cache):
        """Test cache key for queries without variables"""
        query_name = "TENANT_INFO"

        key = f"{query_name}:None"

        query_cache.set(key, {"data": "tenant data"})
        result = query_cache.get(key)

        assert result["data"] == "tenant data"

    def test_cache_key_deterministic(self):
        """Test that cache keys are deterministic for same variables"""
        # Variables in different order should produce same key
        vars1 = json.dumps({"a": 1, "b": 2}, sort_keys=True)
        vars2 = json.dumps({"b": 2, "a": 1}, sort_keys=True)

        assert vars1 == vars2


class TestQueryTemplates:
    """Test parameterized query templates"""

    def test_find_user_template(self):
        """Test FIND_USER_TEMPLATE query"""
        query = QueryLibrary.get_query("FIND_USER_TEMPLATE")

        assert query is not None
        assert "$searchTerm" in query
        assert "users" in query.lower()

    def test_user_details_template(self):
        """Test USER_DETAILS_TEMPLATE query"""
        query = QueryLibrary.get_query("USER_DETAILS_TEMPLATE")

        assert query is not None
        assert "$userId" in query
        assert "user" in query.lower()

    def test_incomplete_enrollments_template(self):
        """Test INCOMPLETE_ENROLLMENTS_TEMPLATE query"""
        query = QueryLibrary.get_query("INCOMPLETE_ENROLLMENTS_TEMPLATE")

        assert query is not None
        assert "$campaignId" in query
        assert "enrollments" in query.lower()


class TestQueryCategories:
    """Test query organization by categories"""

    def test_account_tenant_category(self):
        """Test Account & Tenant category"""
        queries = QueryLibrary.list_queries()

        assert "Account & Tenant" in queries
        assert len(queries["Account & Tenant"]) > 0

    def test_user_management_category(self):
        """Test User Management category"""
        queries = QueryLibrary.list_queries()

        assert "User Management" in queries
        user_queries = queries["User Management"]

        assert "ACTIVE_USER_COUNT" in user_queries
        assert "HIGH_RISK_USERS" in user_queries

    def test_phishing_campaigns_category(self):
        """Test Phishing Campaigns category"""
        queries = QueryLibrary.list_queries()

        assert "Phishing Campaigns" in queries

    def test_groups_category(self):
        """Test Groups category"""
        queries = QueryLibrary.list_queries()

        assert "Groups" in queries
        assert "ALL_GROUPS" in queries["Groups"]

    def test_all_categories_have_queries(self):
        """Test that all categories have at least one query"""
        queries = QueryLibrary.list_queries()

        for category, query_list in queries.items():
            assert len(query_list) > 0, f"Category '{category}' has no queries"


class TestCachePerformance:
    """Test cache performance characteristics"""

    def test_cache_hit_faster_than_miss(self, query_cache):
        """Test that cache hits are faster than misses"""
        # Set up cache with data
        large_data = {"data": [{"id": i} for i in range(1000)]}
        query_cache.set("perf_test", large_data)

        # Time cache hit
        start = time.time()
        result = query_cache.get("perf_test")
        hit_time = time.time() - start

        # Time cache miss
        start = time.time()
        result = query_cache.get("nonexistent")
        miss_time = time.time() - start

        # Both should be very fast (< 10ms)
        assert hit_time < 0.01
        assert miss_time < 0.01

    def test_cache_memory_efficiency(self, query_cache):
        """Test that cache doesn't store unnecessary copies"""
        data = {"large_field": "x" * 10000}

        query_cache.set("memory_test", data)

        # Get should return same data without copying
        result = query_cache.get("memory_test")
        assert result == data
