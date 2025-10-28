# Quick Reference: Cross-Tenant Configuration

## 🎯 Use Case: Azure Commercial → Azure Government

### Configuration at a Glance

| Setting | Commercial (User Auth) | Government (Data Platform) |
|---------|----------------------|---------------------------|
| **Login Endpoint** | `login.microsoftonline.com` | `login.microsoftonline.us` |
| **App/SP** | App Registration | Service Principal |
| **Permissions** | Delegated (user login) | Application (client credentials) |
| **Token Type** | User access token | Service principal token |
| **Used For** | User authentication | Azure OpenAI access |

### Environment Variables

```bash
# USER AUTHENTICATION (Commercial)
CLIENT_ID=<your-commercial-app-id>
CLIENT_SECRET=<your-commercial-secret>
TENANT_ID=<your-commercial-tenant-id>

# DATA ACCESS (Government)
DATA_TENANT_ID=<your-gov-tenant-id>
DATA_CLIENT_ID=<your-gov-sp-id>
DATA_CLIENT_SECRET=<your-gov-sp-secret>
DATA_AUTHORITY=https://login.microsoftonline.us/<gov-tenant-id>
DATA_SCOPE=https://cognitiveservices.azure.us/.default

# AZURE OPENAI (Government)
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.us
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# SESSION
SESSION_SECRET=<random-secret>
```

### Azure Setup Checklist

**In Azure Commercial:**
- [ ] Create App Registration for user login
- [ ] Set redirect URI: `http://localhost:8000/auth/redirect`
- [ ] Add delegated permissions: `openid`, `profile`, `email`
- [ ] Grant admin consent
- [ ] Generate client secret
- [ ] Copy: `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID`

**In Azure Government:**
- [ ] Create Azure OpenAI resource
- [ ] Deploy a model (GPT-4, GPT-3.5-turbo, etc.)
- [ ] Create Service Principal (App Registration)
- [ ] Add application permissions for Cognitive Services
- [ ] Grant admin consent
- [ ] Add RBAC role on Azure OpenAI resource (Cognitive Services OpenAI User)
- [ ] Generate client secret
- [ ] Copy: `DATA_CLIENT_ID`, `DATA_CLIENT_SECRET`, `DATA_TENANT_ID`

### Cloud Endpoints Quick Reference

| Cloud | Login | Cognitive Services Scope | Azure OpenAI Endpoint |
|-------|-------|--------------------------|----------------------|
| **Commercial** | `.microsoftonline.com` | `https://cognitiveservices.azure.com/.default` | `https://<name>.openai.azure.com` |
| **Government** | `.microsoftonline.us` | `https://cognitiveservices.azure.us/.default` | `https://<name>.openai.azure.us` |
| **China** | `.chinacloudapi.cn` | `https://cognitiveservices.azure.cn/.default` | `https://<name>.openai.azure.cn` |

### Testing

## Quick Test

1. **Start app:** `uvicorn fastapi_openai_chat:app --reload`
2. **Check console:** Look for "Cross-tenant configuration detected" message
3. **Test login:** Navigate to `http://localhost:8000` → should redirect to Commercial login
4. **Test chat:** Send message → should access Government Azure OpenAI successfully

### Common Issues

| Error | Cause | Solution |
|-------|-------|----------|
| "Failed to acquire data platform access token" | Wrong `DATA_CLIENT_ID/SECRET/TENANT_ID` | Verify Service Principal credentials |
| "Unauthorized" on OpenAI call | SP lacks permissions | Grant RBAC role on Azure OpenAI resource |
| "State mismatch" | Random `SESSION_SECRET` | Set fixed secret in `.env` |
| Token audience mismatch | Wrong `DATA_SCOPE` | Use Government scope: `https://cognitiveservices.azure.us/.default` |

### Single-Tenant Fallback

To disable cross-tenant (use same tenant for both):

**Option 1:** Omit all `DATA_*` variables in `.env`

**Option 2:** Set them equal to user auth variables:
```bash
DATA_TENANT_ID=$TENANT_ID
DATA_CLIENT_ID=$CLIENT_ID
DATA_CLIENT_SECRET=$CLIENT_SECRET
```

---

📚 **Full Documentation:** See [CROSS_TENANT_SETUP.md](CROSS_TENANT_SETUP.md)  
🔍 **Verification Details:** See [CROSS_TENANT_VERIFICATION.md](CROSS_TENANT_VERIFICATION.md)
