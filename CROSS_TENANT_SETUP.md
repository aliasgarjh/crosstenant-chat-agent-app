# Cross-Tenant Setup Guide

This guide explains how to configure the application for **cross-tenant** scenarios, such as when your app runs in **Azure Commercial** but needs to access data in **Azure Government**.

## Architecture Overview

The application now supports a **dual-credential** architecture:

1. **User Authentication Tenant** - Where users log in (e.g., Azure Commercial)
2. **Data Platform Tenant** - Where Azure OpenAI runs (e.g., Azure Government)

```
┌─────────────────────────────────────────────────────────────┐
│  User Browser                                               │
│  ┌─────────────────────────────────────────────────┐       │
│  │  Authenticates via Azure Commercial             │       │
│  │  Gets user identity token                        │       │
│  └─────────────────────────────────────────────────┘       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  FastAPI Application                                        │
│  ┌─────────────────────────────────────────────────┐       │
│  │  1. Validates user token (Commercial)           │       │
│  │  2. Acquires service principal token (Gov)      │       │
│  │  3. Calls Azure OpenAI with SP token            │       │
│  └─────────────────────────────────────────────────┘       │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│  Azure Government Tenant                                    │
│  ┌─────────────────────────────────────────────────┐       │
│  │  Azure OpenAI Service                           │       │
│  │  Accessed via Service Principal credentials     │       │
│  └─────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## Prerequisites

### Azure Commercial Tenant (User Authentication)
- [ ] Azure AD App Registration for user login
- [ ] Redirect URI configured: `http://localhost:8000/auth/redirect`
- [ ] OpenID Connect permissions granted

### Azure Government Tenant (Data Platform)
- [ ] Azure OpenAI resource created and model deployed
- [ ] Service Principal (App Registration) created
- [ ] API permissions granted for Cognitive Services
- [ ] RBAC permissions granted to Azure OpenAI resource (Cognitive Services OpenAI User role)
- [ ] Service principal credentials (Client ID + Secret) available

## Step-by-Step Configuration

### 1. Create User Authentication App (Commercial Tenant)

1. Go to [Azure Portal](https://portal.azure.com) (Commercial)
2. Navigate to **Azure Active Directory** → **App registrations** → **New registration**
3. Set name: `azure-openai-chat-user-auth`
4. Supported account types: **Accounts in this organizational directory only**
5. Redirect URI: `http://localhost:8000/auth/redirect` (Web)
6. Click **Register**

7. After creation:
   - Copy **Application (client) ID** → This is your `CLIENT_ID`
   - Copy **Directory (tenant) ID** → This is your `TENANT_ID`

8. Create client secret:
   - Go to **Certificates & secrets** → **New client secret**
   - Add description, set expiration
   - Copy the **Value** → This is your `CLIENT_SECRET`

9. Configure API permissions:
   - Go to **API permissions** → **Add a permission**
   - Select **Microsoft Graph** → **Delegated permissions**
   - Add: `openid`, `profile`, `email`
   - Click **Grant admin consent**

### 2. Create Service Principal (Government Tenant)

1. Go to [Azure Portal](https://portal.azure.us) (Government)
2. Navigate to **Azure Active Directory** → **App registrations** → **New registration**
3. Set name: `azure-openai-chat-service-principal`
4. Supported account types: **Accounts in this organizational directory only**
5. No redirect URI needed (this is a service principal, not for interactive login)
6. Click **Register**

7. After creation:
   - Copy **Application (client) ID** → This is your `DATA_CLIENT_ID`
   - Copy **Directory (tenant) ID** → This is your `DATA_TENANT_ID`

8. Create client secret:
   - Go to **Certificates & secrets** → **New client secret**
   - Copy the **Value** → This is your `DATA_CLIENT_SECRET`

9. Configure API permissions:
   - Go to **API permissions** → **Add a permission**
   - Select **Azure Cognitive Services** (or appropriate API)
   - Add **Application permissions** (not delegated)
   - Example: `https://cognitiveservices.azure.us/.default`
   - Click **Grant admin consent**

10. Grant access to Azure OpenAI resource:
    - Go to your Azure OpenAI resource in Azure Government
    - Add the service principal with appropriate role:
      - Navigate to **Access control (IAM)** → **Add role assignment**
      - Select role: **Cognitive Services OpenAI User** or **Cognitive Services User**
      - Assign access to: `User, group, or service principal`
      - Search for and select your service principal name

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in the values:

```bash
# User Authentication (Azure Commercial)
CLIENT_ID=<from-step-1-commercial-app-id>
CLIENT_SECRET=<from-step-1-commercial-secret>
TENANT_ID=<from-step-1-commercial-tenant-id>

# Data Platform Access (Azure Government)
DATA_TENANT_ID=<from-step-2-government-tenant-id>
DATA_CLIENT_ID=<from-step-2-service-principal-id>
DATA_CLIENT_SECRET=<from-step-2-service-principal-secret>
DATA_AUTHORITY=https://login.microsoftonline.us/<from-step-2-government-tenant-id>
DATA_SCOPE=https://cognitiveservices.azure.us/.default

# Azure OpenAI Configuration (Azure Government endpoint)
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.us
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Session Security
SESSION_SECRET=<generate-random-secret>
```

### 4. Generate Session Secret

Run this command to generate a secure random secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the output to `SESSION_SECRET` in your `.env` file.

## Cloud-Specific Endpoints Reference

| Cloud | Login Endpoint | Cognitive Services Scope | Azure OpenAI Endpoint Pattern |
|-------|---------------|--------------------------|-------------------------------|
| **Azure Commercial** | `login.microsoftonline.com` | `https://cognitiveservices.azure.com/.default` | `https://<name>.openai.azure.com` |
| **Azure Government** | `login.microsoftonline.us` | `https://cognitiveservices.azure.us/.default` | `https://<name>.openai.azure.us` |
| **Azure China** | `login.chinacloudapi.cn` | `https://cognitiveservices.azure.cn/.default` | `https://<name>.openai.azure.cn` |

## Testing Cross-Tenant Setup

### 1. Verify Configuration

Run the application:

```powershell
uvicorn fastapi_openai_chat:app --reload
```

Check console output for warnings:
- ✅ Should see: `Cross-tenant configuration detected: User auth tenant=<commercial-id>, Data access tenant=<gov-id>`
- ❌ Should NOT see: Missing environment variable warnings

### 2. Test User Authentication

1. Open browser: `http://localhost:8000`
2. Click login → Should redirect to **Azure Commercial** login page
3. Authenticate with your commercial tenant user
4. Should redirect back to chat interface

### 3. Test Data Access

1. Send a test message in the chat
2. Backend should:
   - ✅ Validate user token (from Commercial tenant)
   - ✅ Acquire service principal token (from Government tenant)
   - ✅ Call Azure OpenAI API with SP token
   - ✅ Return response

### 4. Troubleshooting

**Error: "Failed to acquire data platform access token"**
- Check `DATA_CLIENT_ID`, `DATA_CLIENT_SECRET`, `DATA_TENANT_ID` are correct
- Verify service principal has been granted admin consent for API permissions
- Check `DATA_AUTHORITY` matches your government tenant

**Error: "Unauthorized" when calling Azure OpenAI**
- Verify service principal has RBAC permissions on Azure OpenAI resource
- Check `AZURE_OPENAI_ENDPOINT` is correct Government endpoint
- Verify `DATA_SCOPE` matches the required Cognitive Services scope
- Ensure service principal has "Cognitive Services OpenAI User" or "Cognitive Services User" role

**Error: "State mismatch" during login**
- Set a fixed `SESSION_SECRET` in `.env` (not random on each restart)
- Ensure cookies are enabled in browser

## Security Considerations

### Authorization Model

⚠️ **Important**: Using a service principal means **all users** access data with the **same permissions**. The service principal's permissions apply to all user requests.

**Options for user-level authorization:**

1. **App-layer authorization** (Recommended for this setup)
   - Implement authorization rules in your FastAPI code
   - Check user identity from Commercial tenant token
   - Apply business logic to restrict data access
   - Example: Filter results based on user department/role

2. **Azure AD B2B Guest Accounts** (Complex, better security)
   - Invite Commercial tenant users as guests in Government tenant
   - Use On-Behalf-Of (OBO) flow to propagate user identity
   - Azure OpenAI sees actual user identity, not service principal
   - Requires significant additional setup

### Best Practices

- ✅ Use separate service principals for dev/test/prod
- ✅ Rotate client secrets regularly (set expiration)
- ✅ Grant minimum required permissions (principle of least privilege)
- ✅ Enable audit logging in both tenants
- ✅ Monitor service principal usage for anomalies
- ✅ Use Azure Key Vault for production secrets (not .env files)

## Production Deployment

### Update Redirect URIs

Replace `http://localhost:8000` with your production URL:

1. In Commercial tenant app registration:
   - Add redirect URI: `https://your-app.com/auth/redirect`
   
2. Update `.env`:
   ```bash
   # Update REDIRECT_URI to use production URL
   # Modify the code to read from environment variable
   ```

### HTTPS Requirements

- ✅ Production deployments **must** use HTTPS
- ✅ Configure TLS/SSL certificates
- ✅ Update all redirect URIs to use `https://`

### Secret Management

Replace `.env` files with **Azure Key Vault**:

```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://your-keyvault.vault.azure.net/", credential=credential)

CLIENT_SECRET = client.get_secret("commercial-app-secret").value
DATA_CLIENT_SECRET = client.get_secret("gov-service-principal-secret").value
```

## Single-Tenant Mode (Fallback)

If you don't need cross-tenant support, simply **omit** the `DATA_*` variables:

```bash
# .env for single-tenant mode
CLIENT_ID=<your-app-id>
CLIENT_SECRET=<your-app-secret>
TENANT_ID=<your-tenant-id>
AZURE_OPENAI_ENDPOINT=<your-endpoint>
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
AZURE_OPENAI_API_VERSION=2024-02-15-preview
SESSION_SECRET=<random-secret>
```

The app will automatically use the same tenant and credentials for both user auth and data access.

## Verification Checklist

Before going live, verify:

- [ ] Commercial tenant app registration configured with correct redirect URI
- [ ] Government tenant service principal created with API permissions
- [ ] Service principal has RBAC access to Azure OpenAI resource
- [ ] All environment variables set correctly in `.env`
- [ ] `DATA_AUTHORITY` points to correct government endpoint
- [ ] `DATA_SCOPE` uses government-specific Cognitive Services scope
- [ ] `AZURE_OPENAI_ENDPOINT` uses government endpoint format
- [ ] Session secret is generated and fixed (not random)
- [ ] Test login flow completes successfully
- [ ] Test chat returns responses from Azure OpenAI successfully
- [ ] No error messages in console about missing config

## Support

For issues specific to:
- **Azure AD setup**: Check [Microsoft Entra ID documentation](https://learn.microsoft.com/entra/identity/)
- **Azure Government**: See [Azure Government documentation](https://learn.microsoft.com/azure/azure-government/)
- **Azure OpenAI**: See [Azure OpenAI documentation](https://learn.microsoft.com/azure/ai-services/openai/)

---

**Last Updated**: October 2025
