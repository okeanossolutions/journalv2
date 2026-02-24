import os
import json
from dotenv import load_dotenv
from schwabpy.client import SchwabClient
from schwabpy.exceptions import AuthenticationError
import time

# Load environment variables from .env file
load_dotenv()

# Set an absolute path for tokens.json in the project root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCHWAB_TOKENS_PATH = os.path.join(BASE_DIR, "tokens.json")

# Define a custom exception for clarity
class AuthRequiredError(Exception):
    """Custom exception to indicate that authentication is required."""
    pass

def get_schwab_client():
    """
    Initializes and returns a SchwabClient instance.
    Handles authentication and token management using schwabpy.
    """
    client_id = os.getenv("SCHWAB_CLIENT_ID")
    client_secret = os.getenv("SCHWAB_CLIENT_SECRET")
    redirect_uri = os.getenv("SCHWAB_REDIRECT_URI")

    if not all([client_id, client_secret, redirect_uri]):
        raise ValueError("SCHWAB_CLIENT_ID, SCHWAB_CLIENT_SECRET, and SCHWAB_REDIRECT_URI must be set in the .env file.")

    schwab_client = SchwabClient(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        token_file=SCHWAB_TOKENS_PATH
    )

    try:
        # Attempt to get an access token. schwabpy will refresh if necessary.
        schwab_client.auth.get_access_token()
        print("SchwabClient already authenticated or token refreshed successfully.")
    except AuthenticationError:
        # If not authenticated, raise an error to stop the main application startup
        # and instruct the user to run manual_auth.py
        raise AuthRequiredError("Authentication required. Please run 'python app/manual_auth.py' to complete the process.")
            
    print("SchwabClient authenticated successfully.")
    return schwab_client

# We will keep these simple functions for now as compatibility layers
# if other parts of the application still expect them.
def load_tokens():
    """
    Loads tokens from the file schwabpy uses, if it exists.
    This is a compatibility layer for main.py.
    """
    if os.path.exists(SCHWAB_TOKENS_PATH):
        try:
            with open(SCHWAB_TOKENS_PATH, "r") as f:
                tokens_data = json.load(f)
                return tokens_data
        except json.JSONDecodeError:
            return None
    return None

def refresh_access_token(refresh_token: str, client_id: str, client_secret: str):
    """
    This function is a placeholder. schwabpy handles token refreshing internally.
    It returns a dummy dictionary indicating refresh happened.
    """
    print("schwabpy is handling token refresh internally. This function is a compatibility placeholder.")
    return {"status": "refreshed_by_schwabpy", "access_token": "DUMMY_ACCESS_TOKEN", "expires_in": 1800, "expires_at": time.time() + 1800}

# The if __name__ == "__main__": block will be moved to manual_auth.py
# if __name__ == "__main__":
#     try:
#         schwab_client = get_schwab_client()
#         print(f"SchwabClient instance: {schwab_client}")
#     except Exception as e:
#         print(f"Error during SchwabClient initialization: {e}")
