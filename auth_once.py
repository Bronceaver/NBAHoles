"""Run once on your own computer: python scripts/auth_once.py CLIENT_ID CLIENT_SECRET
Opens Yahoo login. After you approve, the browser lands on a page that fails to load (that is expected).
Copy the code= value from the address bar, paste it at the prompt, then save the printed JSON as the YAHOO_OAUTH_JSON secret."""
import json, sys
from yahoo_oauth import OAuth2
cb = sys.argv[3] if len(sys.argv) > 3 else "https://localhost:8080"
json.dump({"consumer_key": sys.argv[1], "consumer_secret": sys.argv[2], "callback_uri": cb}, open("oauth2.json", "w"))
print("\nOpen this link, log in to Yahoo and approve:\n")
print(f"https://api.login.yahoo.com/oauth2/request_auth?client_id={sys.argv[1]}&redirect_uri={cb}&response_type=code&language=en-us\n")
OAuth2(None, None, from_file="oauth2.json")
print("\n--- copy everything below into the YAHOO_OAUTH_JSON secret ---\n")
print(open("oauth2.json").read())
