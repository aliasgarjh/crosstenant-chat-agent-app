
# Chat with Azure OpenAI (Cross-Tenant)


Here's a simple, secure chat application that demonstrates how to:

- Authenticate users with Microsoft Entra ID (MSAL) in a FastAPI web app
- Connect to Azure OpenAI in a different tenant (e.g., Azure Government)
- Use service principal authentication for cross-tenant resource access
- Build a professional, cloud-ready Python app following Azure and open-source best practices
- **Support cross-tenant scenarios** (e.g., app in Azure Commercial accessing Azure OpenAI in Azure Government)


**Stateless:** No Redis or caching server is required. The backend does not store chat state. Each chat request is processed independently.

**Cross-Tenant Ready:** The app supports authentication in one Azure tenant (e.g., Commercial) while accessing Azure OpenAI in another tenant (e.g., Government). See [CROSS_TENANT_SETUP.md](CROSS_TENANT_SETUP.md) for details.

This project is ideal for developers and architects looking to:

- Learn how to combine Entra ID authentication with Azure OpenAI
- Implement cross-tenant authentication patterns
- See a real-world example of secure, scalable, and maintainable cloud app architecture
- Use environment-based configuration and modern Python web development patterns

---


## 🚀 Features

- 🔐 Microsoft Entra ID (MSAL) authentication
- 🤖 Azure OpenAI integration
- � Service principal authentication for cross-tenant access
- 💬 Simple chat UI
- 🔒 Secure session management
- 📝 Easy configuration via `.env`
- 🟢 **Stateless backend** – no Redis or caching required
- 🌐 **Cross-tenant support** – Azure Commercial ↔ Azure Government

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Browser["User Browser<br/>(chat.html, form)"]
    FastAPI["FastAPI Server<br/>(Python, MSAL, OpenAI SDK)"]
    OpenAI["Azure OpenAI<br/>(GPT-4, GPT-3.5-turbo, etc.)"]
    AD["Microsoft Entra ID (MSAL)"]

    Browser <--> FastAPI
    FastAPI <--> OpenAI
    FastAPI --> AD
```

```
  +-------------------+         +-------------------+         +-------------------------------+
  |   User Browser    | <-----> |   FastAPI Server  | <-----> |      Azure OpenAI             |
  | (chat.html, form) |         |  (Python, MSAL,   |         |  (GPT-4, GPT-3.5-turbo)       |
  +-------------------+         |  OpenAI SDK)      |         +-------------------------------+
                                +-------------------+
                                         ^
                                         |
                                +--------------------------+
                                |   Microsoft Entra ID     |
                                |   (MSAL)                |
                                +--------------------------+
```


**Flow:**
1. User logs in via Microsoft Entra ID (MSAL) in the browser.
2. User sends a chat message to the FastAPI server.
3. FastAPI server acquires a service principal token for the data tenant.
4. FastAPI server uses the token to call Azure OpenAI (may be in a different tenant).
5. The response is returned to the user in the chat UI.


**Stateless:** No chat history or state is stored on the backend. Each request is processed independently. Redis or any caching server is NOT required. You do **not** need to set up or run Redis for any feature.

---

## 🛠️ Setup

```bash
# 1. Clone the repo
git clone https://github.com/aliasgarjh/crosstenant-data-agent-app.git
cd crosstenant-data-agent-app

# 2. (Recommended) Create and activate a Python virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# 3. Copy and edit .env.example
cp .env.example .env

# 4. Install dependencies
pip install -r requirements.txt

 # 5. Run the app
 python -m uvicorn fastapi_openai_chat:app --reload
```

---

## � File Structure

- `fastapi_openai_chat.py` — Main FastAPI app with Azure OpenAI integration
- `static/chat.html` — Chat UI template
- `.env` — Configuration (secrets, endpoints, etc.)
- `.env.example` — Example environment file
- `requirements.txt` — Python dependencies
- `README.md` — Project documentation
- `CROSS_TENANT_SETUP.md` — Cross-tenant configuration guide
- `LICENSE` — MIT License

---

## ⚙️ Configuration & Setup

### 1. Microsoft Entra ID App Registration (for Authentication)

1. Go to [Azure Portal > Microsoft Entra ID > App registrations](https://portal.azure.com/#blade/Microsoft_AAD_IAM/ActiveDirectoryMenuBlade/RegisteredApps).
2. Click **New registration**.
3. Enter a name (e.g., `Azure OpenAI Chat`).
4. Set **Supported account types** as needed (usually "Accounts in this organizational directory only").
5. Set **Redirect URI** to:
   - Type: Web
   - Value: `http://localhost:8000/auth/redirect`
6. Click **Register**.
7. After registration, go to **Certificates & secrets** and create a **Client Secret**. Save the value for your `.env` file.
8. Go to **API permissions** and add the following **delegated** permissions (scopes):
   - Microsoft Graph:
     - `openid` (for authentication)
     - `profile` (to read user profile)
     - `email` (to read user email)
9. Click **Grant admin consent** for your tenant.
10. Copy the **Application (client) ID** and **Directory (tenant) ID** for your `.env` file.

### 2. Azure OpenAI Setup (in Data Tenant)

You need an Azure OpenAI resource deployed in your data tenant (e.g., Azure Government):

1. Go to [Azure Portal](https://portal.azure.us) (for Government) or [Azure Portal](https://portal.azure.com) (for Commercial)
2. Create an **Azure OpenAI** resource
3. Deploy a model (e.g., GPT-4, GPT-3.5-turbo)
4. Note the following:
   - **Endpoint**: `https://<your-resource>.openai.azure.us` (Government) or `https://<your-resource>.openai.azure.com` (Commercial)
   - **Deployment name**: The name you gave to your deployed model
5. Create a **Service Principal** in the data tenant:
   - Go to **Azure Active Directory** → **App registrations** → **New registration**
   - Create a service principal
   - Go to **Certificates & secrets** → Create a client secret
   - Copy the **Application (client) ID**, **Client secret**, and **Directory (tenant) ID**
6. Grant the service principal access to Azure OpenAI:
   - Go to your Azure OpenAI resource
   - Navigate to **Access control (IAM)** → **Add role assignment**
   - Select role: **Cognitive Services OpenAI User** or **Cognitive Services User**
   - Assign to your service principal

For cross-tenant scenarios, see the comprehensive [CROSS_TENANT_SETUP.md](CROSS_TENANT_SETUP.md) guide.


### 3. Environment Variables

Fill in your `.env` file with the following:

**Single-Tenant Mode (Basic Setup):**
```
CLIENT_ID=<your-app-client-id>
CLIENT_SECRET=<your-app-client-secret>
TENANT_ID=<your-tenant-id>
AZURE_OPENAI_ENDPOINT=<your-openai-endpoint>
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
AZURE_OPENAI_API_VERSION=2024-02-15-preview
SESSION_SECRET=<your-random-session-secret>
```

**Cross-Tenant Mode (e.g., Azure Commercial → Azure Government):**

For cross-tenant scenarios where users authenticate in one tenant but access Azure OpenAI in another, see the comprehensive [CROSS_TENANT_SETUP.md](CROSS_TENANT_SETUP.md) guide.

Quick reference:
```
# User Authentication Tenant (e.g., Azure Commercial)
CLIENT_ID=<commercial-app-id>
CLIENT_SECRET=<commercial-app-secret>
TENANT_ID=<commercial-tenant-id>

# Data Platform Tenant (e.g., Azure Government)
DATA_TENANT_ID=<government-tenant-id>
DATA_CLIENT_ID=<service-principal-id-in-gov>
DATA_CLIENT_SECRET=<service-principal-secret-in-gov>
DATA_AUTHORITY=https://login.microsoftonline.us/<government-tenant-id>
DATA_SCOPE=https://cognitiveservices.azure.us/.default

# Azure OpenAI Configuration (Government endpoints)
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.us
AZURE_OPENAI_DEPLOYMENT=<your-deployment-name>
AZURE_OPENAI_API_VERSION=2024-02-15-preview
SESSION_SECRET=<your-random-session-secret>
```


**Note:** Redis or any caching server is NOT required. The app is fully stateless. You can ignore any previous instructions or configuration related to Redis.

---


## 🧑‍💻 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📫 Contact

- **Author:** Ali Asgar Juzer
- **GitHub:** [aliasgarjh](https://github.com/aliasgarjh)
- **Email:** ali.juzer@microsoft.com

---

## Best Practices

- Use Managed Identity or Service Principal for Azure authentication in production.
- Never hardcode credentials; use Key Vault or environment variables.
- Implement retry logic and error handling for all Azure SDK/API calls.
- Use HTTPS endpoints and enable encryption.
- Restrict API permissions to the minimum required.
- Use logging for all errors and important events.
- Regularly review and rotate secrets.
- Use Infrastructure as Code (Bicep, Terraform) for Azure deployments.

---


## Troubleshooting

- **State mismatch or session errors:** Ensure your `SESSION_SECRET` is set and consistent across restarts.
- **Authentication issues:** Double-check your Entra ID app registration, redirect URI, and tenant settings.
- **Azure OpenAI errors:** Verify your endpoint, deployment name, and that your service principal has the correct permissions.
- **Cross-tenant issues:** Ensure `DATA_SCOPE` matches the correct cloud (e.g., `https://cognitiveservices.azure.us/.default` for Government).
- **No Redis needed:** The app is fully stateless and does not require Redis or any caching server. If you see any references to Redis in old documentation or code, you can ignore them.

---

## License
MIT License
