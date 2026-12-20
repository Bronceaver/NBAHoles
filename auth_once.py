"""Run once on your own computer: python scripts/auth_once.py CLIENT_ID CLIENT_SECRET
Opens Yahoo login, asks for the code, then prints the JSON to save as the YAHOO_OAUTH_JSON secret."""
import json, sys
from yahoo_oauth import OAuth2
json.dump({"consumer_key": sys.argv[1], "consumer_secret": sys.argv[2]}, open("oauth2.json", "w"))
OAuth2(None, None, from_file="oauth2.json")
print("\n--- copy everything below into the YAHOO_OAUTH_JSON secret ---\n")
print(open("oauth2.json").read())
