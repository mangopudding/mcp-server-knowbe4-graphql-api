# Schema Setup Guide

**Version:** 1.0.0

**Release Date:** 2025-10-14

**Author:** Simon Tin-Yul Kok

The KnowBe4 GraphQL schema file (`config/schema.json`) is **required** for the MCP server to function, but it is **not included** in the repository for security reasons.

## Why Schema is Not in Repository

- **Security**: Each organization has a unique schema that may expose internal API structure
- **Privacy**: Schema should be downloaded with your own API credentials
- **Git Protection**: `config/schema.json` is in `.gitignore` to prevent accidental commits

## Prerequisites

Before downloading the schema, ensure you have:

1. KnowBe4 **Diamond-level account** with API access
2. **Product API Key** from KnowBe4 Partner Settings
3. Configured `.env` file with:
   - `GRAPHQL_ENDPOINT` (your regional endpoint)
   - `GRAPHQL_API_KEY` (your API key)

## Download Methods

### Method 1: Automated Download (Recommended)

Use the provided helper script:

```bash
# Ensure .env is configured first
python setup/download_schema.py
```

This will:
- Connect to your KnowBe4 GraphQL endpoint
- Run an introspection query
- Save the schema to `config/schema.json`
- Display schema statistics

### Method 2: Manual Download

If you prefer to download manually using a GraphQL client:

1. **Open your GraphQL client** (Insomnia, Postman, Apollo Studio, etc.)

2. **Configure connection:**
   - URL: Your KnowBe4 endpoint (e.g., `https://training.knowbe4.com/graphql`)
   - Method: POST
   - Authentication: Bearer Token
   - Token: Your KnowBe4 Product API Key

3. **Run introspection query:**
   ```graphql
   query IntrospectionQuery {
     __schema {
       queryType { name }
       mutationType { name }
       subscriptionType { name }
       types {
         kind
         name
         description
         fields(includeDeprecated: true) {
           name
           description
           type { kind name }
         }
       }
     }
   }
   ```

4. **Save response:**
   - Save the complete JSON response as `config/schema.json`
   - Verify the file is valid JSON

## Regional Endpoints

Choose the correct endpoint for your region:

| Region | Endpoint |
|--------|----------|
| United States | `https://training.knowbe4.com/graphql` |
| Europe | `https://eu.knowbe4.com/graphql` |
| Canada | `https://ca.knowbe4.com/graphql` |
| United Kingdom | `https://uk.knowbe4.com/graphql` |
| Germany | `https://de.knowbe4.com/graphql` |

## Verification

After downloading, verify the schema:

1. **Check file exists:**
   ```bash
   ls -lh config/schema.json
   ```

2. **Validate JSON:**
   ```bash
   python -m json.tool config/schema.json > /dev/null && echo "Valid JSON"
   ```

3. **Test server startup:**
   ```bash
   python mcp-server/main.py
   ```

   You should see: `Schema loaded` in the logs

## Troubleshooting

### "Schema file not found"
- Ensure you've downloaded the schema to `config/schema.json`
- Check that the path is correct relative to project root

### "Invalid JSON in schema file"
- Re-download the schema
- Ensure you saved the complete response, not just part of it

### "Failed to download schema"
- Verify your API key is correct and active
- Check your endpoint URL matches your region
- Ensure you have Diamond-level account access
- Check network connectivity to KnowBe4 API

### "GRAPHQL_ENDPOINT environment variable is required"
- Create `.env` file from `.env.example`
- Set `GRAPHQL_ENDPOINT` in `.env`

### "GRAPHQL_API_KEY environment variable is required"
- Get API key from KnowBe4 Partner Settings
- Set `GRAPHQL_API_KEY` in `.env`

## Security Best Practices

✅ **DO:**
- Download schema with your own credentials
- Keep schema file local only
- Verify `.gitignore` includes `config/schema.json`
- Use environment variables for sensitive data

❌ **DON'T:**
- Commit `config/schema.json` to git
- Share schema files between organizations
- Hard-code API keys in code
- Commit `.env` file

## Git Protection

The following are configured to prevent accidental commits:

**`.gitignore` includes:**
```
# Schema files (user should download their own)
schema.json
config/schema.json
```

**Verify protection:**
```bash
git check-ignore -v config/schema.json
# Should show: .gitignore:51:config/schema.json
```

## New User Checklist

For new team members setting up the project:

- [ ] Clone repository
- [ ] Install dependencies: `pip install -r setup/requirements.txt`
- [ ] Copy `.env` template: `cp config/.env.example .env`
- [ ] Configure `.env` with KnowBe4 credentials
- [ ] Download schema: `python setup/download_schema.py`
- [ ] Verify schema exists: `ls config/schema.json`
- [ ] Test server: `python mcp-server/main.py`
- [ ] Verify schema is ignored by git: `git status`

## Support

If you encounter issues:
1. Check this guide's troubleshooting section
2. Review [README.md](/README.md) for general setup
3. Consult [KnowBe4 API Documentation](https://developer.knowbe4.com/graphql/ksat/page/Terms-of-Use)
