import os
import json
from dotenv import load_dotenv
from schwabpy.client import SchwabClient

# Load environment variables
load_dotenv()

def manual_auth():
    """
    Performs manual OAuth authentication for Schwab by explicitly triggering
    the authorization URL and exchanging the callback URL for tokens.
    """
    client_id = os.getenv("SCHWAB_CLIENT_ID")
    client_secret = os.getenv("SCHWAB_CLIENT_SECRET")
    redirect_uri = os.getenv("SCHWAB_REDIRECT_URI")

    if not all([client_id, client_secret, redirect_uri]):
        print("Error: SCHWAB_CLIENT_ID, SCHWAB_CLIENT_SECRET, and SCHWAB_REDIRECT_URI must be set in .env.")
        return

    # Set an absolute path for tokens.json in the project root
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    token_file = os.path.join(BASE_DIR, "tokens.json")

    # Ensure any old, stale file is gone
    if os.path.exists(token_file):
        os.remove(token_file)
        print(f"Removed existing {token_file}")

    print("\n--- Schwab Manual Authentication ---")
    
    # Initialize the client
    client = SchwabClient(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        token_file=token_file
    )

    try:
        # 1. Generate the authorization URL
        auth_url = client.auth.get_authorization_url()
        print("\n1. Go to this URL in your browser and log in:")
        print(f"\n{auth_url}\n")
        
        # 2. Prompt for the callback URL
        print("2. After you authorize, you'll be redirected to your Redirect URI (it may fail to load).")
        print("3. Copy the ENTIRE URL from the browser's address bar and paste it below.")
        
        callback_url = input("\nPaste Redirect URL: ").strip()
        
        if not callback_url:
            print("Authentication aborted. No URL provided.")
            return

        # 3. Parse the code from the URL and fetch the tokens
        code = client.auth.parse_callback_url(callback_url)
        if code:
            client.auth.fetch_access_token(code)
            print("\nSUCCESS: tokens.json has been created.")
            print("You can now run the main application.")
        else:
            print("\nFailed to parse authorization code from the provided URL.")
            
    except Exception as e:
        print(f"\nAuthentication failed: {e}")

if __name__ == "__main__":
    manual_auth()
