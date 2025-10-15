#!/usr/bin/env python3
"""
Helper script to download GraphQL schema from KnowBe4 API
Requires GRAPHQL_ENDPOINT and GRAPHQL_API_KEY environment variables
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport

# Load environment variables
load_dotenv()

# Introspection query
INTROSPECTION_QUERY = gql("""
query IntrospectionQuery {
  __schema {
    queryType { name }
    mutationType { name }
    subscriptionType { name }
    types {
      ...FullType
    }
    directives {
      name
      description
      locations
      args {
        ...InputValue
      }
    }
  }
}

fragment FullType on __Type {
  kind
  name
  description
  fields(includeDeprecated: true) {
    name
    description
    args {
      ...InputValue
    }
    type {
      ...TypeRef
    }
    isDeprecated
    deprecationReason
  }
  inputFields {
    ...InputValue
  }
  interfaces {
    ...TypeRef
  }
  enumValues(includeDeprecated: true) {
    name
    description
    isDeprecated
    deprecationReason
  }
  possibleTypes {
    ...TypeRef
  }
}

fragment InputValue on __InputValue {
  name
  description
  type { ...TypeRef }
  defaultValue
}

fragment TypeRef on __Type {
  kind
  name
  ofType {
    kind
    name
    ofType {
      kind
      name
      ofType {
        kind
        name
        ofType {
          kind
          name
          ofType {
            kind
            name
            ofType {
              kind
              name
              ofType {
                kind
                name
              }
            }
          }
        }
      }
    }
  }
}
""")


async def download_schema():
    """Download GraphQL schema and save to schema.json"""

    # Get configuration
    endpoint = os.getenv("GRAPHQL_ENDPOINT")
    api_key = os.getenv("GRAPHQL_API_KEY")

    if not endpoint:
        print("ERROR: GRAPHQL_ENDPOINT environment variable is required", file=sys.stderr)
        print("Set it in .env file or export it in your shell", file=sys.stderr)
        sys.exit(1)

    if not api_key:
        print("ERROR: GRAPHQL_API_KEY environment variable is required", file=sys.stderr)
        print("Set it in .env file or export it in your shell", file=sys.stderr)
        sys.exit(1)

    print(f"Connecting to {endpoint}...")

    # Setup client
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    transport = AIOHTTPTransport(
        url=endpoint,
        headers=headers
    )

    try:
        async with Client(
            transport=transport,
            fetch_schema_from_transport=False
        ) as session:
            print("Executing introspection query...")
            result = await session.execute(INTROSPECTION_QUERY)

            # Save schema to config directory
            schema_path = Path("config/schema.json")
            schema_path.parent.mkdir(parents=True, exist_ok=True)

            with open(schema_path, 'w') as f:
                json.dump(result, f, indent=2)

            print(f"Schema successfully downloaded to {schema_path}")
            print("Note: schema.json is in .gitignore and will not be committed to git")

            # Print some stats
            if "__schema" in result:
                types = result["__schema"].get("types", [])
                print(f"Schema contains {len(types)} types")

                query_type = result["__schema"].get("queryType", {}).get("name")
                mutation_type = result["__schema"].get("mutationType", {}).get("name")

                print(f"Query type: {query_type}")
                print(f"Mutation type: {mutation_type}")

    except Exception as e:
        print(f"ERROR: Failed to download schema: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(download_schema())
