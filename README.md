# NBA Holes

Homebase for the NBA Holes Yahoo fantasy basketball league (ID 45173).
`index.html` shows `data.json`. A GitHub Action refreshes `data.json` daily from Yahoo,
and rewrites the power rankings, roast and trade ideas every Tuesday using Claude.
League history lives in `history.json` (edit by hand once a year).

## One-time setup
1. **Turn on Pages:** repo Settings > Pages > Deploy from a branch > `main` / `(root)`.
2. **Yahoo app:** go to https://developer.yahoo.com/apps/create/ . Redirect URI: `oob`. Permission: Fantasy Sports (Read). Copy the Client ID and Client Secret.
3. **Log in once** (on your computer, or a free GitHub Codespace):
   `pip install yahoo_oauth yahoo_fantasy_api` then `python scripts/auth_once.py CLIENT_ID CLIENT_SECRET`.
   Open the link, approve, paste the code. Copy the JSON it prints.
4. **Add secrets:** repo Settings > Secrets and variables > Actions > New secret:
   `YAHOO_OAUTH_JSON` (the JSON from step 3) and `ANTHROPIC_API_KEY` (from console.anthropic.com).
5. **First run:** Actions tab > Update site > Run workflow. Check the log if anything fails.
