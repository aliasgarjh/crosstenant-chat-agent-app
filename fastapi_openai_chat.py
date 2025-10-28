"""
FastAPI Chat App Template with Azure AD User Login (MSAL) and Azure OpenAI Integration

- Users authenticate via Azure AD (Authorization Code Flow)
- Uses MSAL for Python for authentication
- Connects to Azure OpenAI in a different tenant (e.g., Azure Government)
- Supports cross-tenant scenarios with service principal authentication
- Requires configuration in Azure AD App Registration (redirect URI, API permissions, etc.)

Instructions:
1. Register an app in Azure AD (set redirect URI to http://localhost:8000/auth/redirect)
2. Grant API permissions for OpenID scopes
3. Create service principal in data tenant with Cognitive Services permissions
4. Fill in the config variables below
5. Install dependencies: fastapi, uvicorn, msal, openai, python-dotenv
6. Run: uvicorn fastapi_openai_chat:app --reload
"""


import os
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from msal import ConfidentialClientApplication
from openai import AzureOpenAI
from dotenv import load_dotenv

# Load .env before any config
load_dotenv()

# ------------------- TOKEN CREDENTIAL -------------------
class TokenCredential:
    def __init__(self, token):
        self.token = token
    def get_token(self, *args, **kwargs):
        class Token:
            def __init__(self, token):
                self._token = token
                self.expires_on = int(time.time()) + 3600  # 1 hour from now
            @property
            def token(self):
                return self._token
        return Token(self.token)

# ------------------- CONFIGURATION -------------------

# User Authentication Configuration (e.g., Azure Commercial Tenant)
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
TENANT_ID = os.getenv("TENANT_ID")
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
REDIRECT_PATH = "/auth/redirect"
REDIRECT_URI = f"http://localhost:8000{REDIRECT_PATH}"
SCOPE = ["openid", "profile", "email"]

# Data Platform Access Configuration (e.g., Azure Government Tenant)
# If these are not set, will fall back to using the same tenant as user auth
DATA_TENANT_ID = os.getenv("DATA_TENANT_ID", TENANT_ID)
DATA_CLIENT_ID = os.getenv("DATA_CLIENT_ID", CLIENT_ID)
DATA_CLIENT_SECRET = os.getenv("DATA_CLIENT_SECRET", CLIENT_SECRET)

# Determine data authority based on DATA_TENANT_ID
# If DATA_AUTHORITY is explicitly set, use it (for Azure Gov, China, etc.)
# Otherwise default to commercial cloud
DATA_AUTHORITY = os.getenv("DATA_AUTHORITY")
if not DATA_AUTHORITY:
    # Auto-detect: if DATA_TENANT_ID differs, assume cross-tenant commercial
    DATA_AUTHORITY = f"https://login.microsoftonline.com/{DATA_TENANT_ID}"

# Data scope - update for Azure Government if needed
# Commercial: https://cognitiveservices.azure.com/.default
# Government: https://cognitiveservices.azure.us/.default
DATA_SCOPE = os.getenv("DATA_SCOPE", "https://cognitiveservices.azure.com/.default").split()

# Azure OpenAI Configuration
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
SESSION_SECRET = os.getenv("SESSION_SECRET") or str(uuid.uuid4())

# Warn if critical config is missing
missing = []
for var in ["CLIENT_ID", "CLIENT_SECRET", "TENANT_ID", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT"]:
    if not os.getenv(var):
        missing.append(var)
if missing:
    import warnings
    warnings.warn(f"Missing required environment variables: {', '.join(missing)}. Check your .env file.")

# Info about cross-tenant configuration
if DATA_TENANT_ID != TENANT_ID or os.getenv("DATA_TENANT_ID"):
    import warnings
    warnings.warn(f"Cross-tenant configuration detected: User auth tenant={TENANT_ID}, Data access tenant={DATA_TENANT_ID}")

# ------------------- FASTAPI APP SETUP -------------------
app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="static")

# ------------------- MSAL CONFIDENTIAL CLIENTS -------------------
# User authentication client (for user login)
user_msal_app = ConfidentialClientApplication(
    CLIENT_ID,
    authority=AUTHORITY,
    client_credential=CLIENT_SECRET
)

# Data platform access client (for accessing Azure OpenAI)
# May be in a different tenant (e.g., Azure Government)
data_msal_app = ConfidentialClientApplication(
    DATA_CLIENT_ID,
    authority=DATA_AUTHORITY,
    client_credential=DATA_CLIENT_SECRET
)

# ------------------- AZURE OPENAI HELPER -------------------

async def query_azure_openai(message: str, api_key: str) -> str:
    """
    Query Azure OpenAI with the user's message.
    Uses the service principal token as API key for authentication.
    """
    try:
        client = AzureOpenAI(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=api_key,
            api_version=AZURE_OPENAI_API_VERSION
        )
        
        response = client.chat.completions.create(
            model=AZURE_OPENAI_DEPLOYMENT,
            messages=[
                {"role": "system", "content": "You are a helpful AI assistant."},
                {"role": "user", "content": message}
            ],
            temperature=0.7,
            max_tokens=800
        )
        
        return response.choices[0].message.content
    except Exception as e:
        return f"Error querying Azure OpenAI: {str(e)}"

# ------------------- AUTH HELPERS -------------------
def get_token_from_session(request: Request):
    return request.session.get("access_token")

def get_user_from_session(request: Request):
    return request.session.get("user")

# ------------------- ROUTES -------------------
@app.get("/")
def home(request: Request):
    user = get_user_from_session(request)
    if not user:
        return RedirectResponse("/login")
    return templates.TemplateResponse("chat.html", {"request": request, "user": user})

@app.get("/login")
def login(request: Request):
    state = str(uuid.uuid4())
    request.session["state"] = state
    auth_url = user_msal_app.get_authorization_request_url(
        SCOPE,
        state=state,
        redirect_uri=REDIRECT_URI
    )                          
    return RedirectResponse(auth_url)

@app.get(REDIRECT_PATH)
def authorized(request: Request):
    if request.query_params.get("state") != request.session.get("state"):
        return HTMLResponse("State mismatch. Please try again.")
    code = request.query_params.get("code")
    result = user_msal_app.acquire_token_by_authorization_code(
        code,
        scopes=SCOPE,
        redirect_uri=REDIRECT_URI
    )
    if "access_token" in result:
        request.session["access_token"] = result["access_token"]
        request.session["user"] = result.get("id_token_claims", {}).get("name", "User")
        return RedirectResponse("/")
    return HTMLResponse(f"Login failed: {result}")

@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/")


from fastapi.responses import JSONResponse



import hashlib
def get_user_id(request: Request):
    user = get_user_from_session(request)
    if not user:
        return None
    # Use a hash of the username for privacy
    return hashlib.sha256(user.encode()).hexdigest()

@app.post("/chat")
async def chat(request: Request):
    # Verify user is authenticated
    user_access_token = get_token_from_session(request)
    if not user_access_token:
        return JSONResponse({"error": "Not authenticated"}, status_code=401)
    
    data = await request.json()
    message = data.get("message")
    if not message:
        return JSONResponse({"error": "No message provided"}, status_code=422)

    user_id = get_user_id(request)
    if not user_id:
        return JSONResponse({"error": "User not found in session"}, status_code=401)

    # Acquire service principal token for data platform access
    # This token is for the data tenant (e.g., Azure Government)
    data_token_result = data_msal_app.acquire_token_for_client(scopes=DATA_SCOPE)
    
    if "access_token" not in data_token_result:
        error_desc = data_token_result.get("error_description", "Unknown error")
        error_code = data_token_result.get("error", "token_acquisition_failed")
        return JSONResponse({
            "error": "Failed to acquire data platform access token",
            "error_code": error_code,
            "details": error_desc
        }, status_code=500)
    
    data_access_token = data_token_result["access_token"]

    # Use data access token (not user token) for Azure OpenAI calls
    # The token is used as the API key for Azure OpenAI authentication
    result = await query_azure_openai(message, data_access_token)

    return JSONResponse({"response": result})
