"""Pulls NBA Holes data from Yahoo, has Claude write the commentary, and saves data.json."""
import os, json, datetime
from zoneinfo import ZoneInfo
from yahoo_oauth import OAuth2
import yahoo_fantasy_api as yfa

LEAGUE_ID = os.environ.get("LEAGUE_ID", "45173")
RUN_AI = os.environ.get("RUN_AI", "true").lower() in ("1", "true")
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAG = {"O": "O", "INJ": "O", "SUSP": "O", "Q": "Q", "DTD": "Q", "GTD": "Q", "D": "D", "P": "P"}
OFF = ("BN", "IL", "IL+", "NA")

def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, name), encoding="utf-8"))
    except Exception:
        return default

def dig(o, key):
    """First value for `key` anywhere inside Yahoo's nested list/dict responses."""
    if isinstance(o, dict):
        if key in o:
            return o[key]
        for v in o.values():
            r = dig(v, key)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = dig(v, key)
            if r is not None:
                return r
    return None

def tallies(lg, week):
    """Category scores for a week: ({team_key: [won, lost, tied]}, [[teamA, catsA, catsB, teamB], ...])"""
    ms = dig(lg.matchups(week=week), "matchups")
    out, pairs = {}, []
    for k, m in ms.items():
        if k == "count":
            continue
        m = m["matchup"]
        keys, names = [], []
        for tk, t in m["0"]["teams"].items():
            if tk == "count":
                continue
            keys.append(dig(t["team"][0], "team_key"))
            names.append(dig(t["team"][0], "name"))
        w, ties = {keys[0]: 0, keys[1]: 0}, 0
        for sw in m.get("stat_winners", []):
            sw = sw["stat_winner"]
            if sw.get("is_tied"):
                ties += 1
            elif sw.get("winner_team_key") in w:
                w[sw["winner_team_key"]] += 1
        for i, k2 in enumerate(keys):
            out[k2] = [w[k2], w[keys[1 - i]], ties]
        pairs.append([names[0], w[keys[0]], w[keys[1]], names[1]])
    return out, pairs

def tag(p):
    f = FLAG.get(p.get("status", ""))
    return p["name"] + ("|" + f if f else "")

def season_label(d):
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y}–{str(y + 1)[2:]}"

SYSTEM = """You write the commentary for NBA Holes, a 12-team head-to-head categories fantasy basketball league.
Voice: a funny, sharp sports columnist roasting the league. PG-13.
Rules:
- Use ONLY facts in the JSON you are given. Never invent stats, injuries, trades or personal details.
- Roast fantasy decisions, records and rosters, never the managers' real lives.
- A player flagged "|O" is out, "|Q" questionable, "|D" doubtful. Starters flagged O are wasted lineup spots.
- Quote exact records, scores and player names where it makes the joke land.
- Trade ideas must use players that are on the roster of the team they come from, and say why each side would accept.
Reply with ONLY JSON in this shape:
{"ranking":[{"team":"<exact team name>","blurb":"<max 30 words>"}, ... all 12, best first],
 "roast":{"headline":"...","items":[["Roast of the Week","..."],["Commish Watch","..."], ... 5 or 6 items]},
 "trades":[{"a":"<team>","b":"<team>","why":"<2-3 sentences naming real players>"}, ... 3 ideas]}"""

def ask_claude(payload):
    import anthropic
    msg = anthropic.Anthropic().messages.create(
        model=MODEL, max_tokens=4000, system=SYSTEM,
        messages=[{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}])
    text = msg.content[0].text.strip()
    text = text[text.index("{"): text.rindex("}") + 1]
    return json.loads(text)

def main():
    sc = OAuth2(None, None, from_file=os.path.join(ROOT, "oauth2.json"))
    gm = yfa.Game(sc, "nba")
    lg = gm.to_league(f"{gm.game_id()}.l.{LEAGUE_ID}")
    week = lg.current_week()
    meta = lg.teams()
    cur, pairs = tallies(lg, week)
    try:
        last, last_pairs = tallies(lg, week - 1)
    except Exception as e:
        print("Last week lookup failed:", e)
        last, last_pairs = {}, []

    teams, ros = [], {}
    for s in lg.standings():
        tk, o = s["team_key"], s["outcome_totals"]
        mt = meta.get(tk, {})
        try:
            mgr = mt["managers"][0]["manager"]["nickname"]
        except Exception:
            mgr = ""
        roster = lg.to_team(tk).roster()
        ros[s["name"]] = {
            "s": [tag(p) for p in roster if p["selected_position"] not in OFF],
            "b": [tag(p) for p in roster if p["selected_position"] in ("BN", "NA")],
            "i": [tag(p) for p in roster if p["selected_position"] in ("IL", "IL+")]}
        lw = last.get(tk)
        gb = str(s.get("games_back", "-"))
        teams.append({
            "n": s["name"], "m": mgr,
            "r": f'{o["wins"]}-{o["losses"]}-{o["ties"]}',
            "p": f'{float(o["percentage"]):.3f}'.lstrip("0"),
            "g": "-" if gb in ("0", "0.0", "-") else gb,
            "l": f"{lw[0]}-{lw[1]}-{lw[2]}" if lw else "-",
            "v": int(mt.get("number_of_moves", 0) or 0),
            "s": int(s["rank"]), "t": ""})

    old = load("data.json", {})
    history = load("history.json", [])
    now = datetime.datetime.now(ZoneInfo("America/Los_Angeles"))
    out = {"season": season_label(now), "week": week, "updated": now.strftime("%b %-d, %Y"),
           "matchups": pairs, "hist": history, "ros": ros,
           "roast": old.get("roast", {"headline": "", "items": []}), "trades": old.get("trades", [])}
    blurbs = {t["n"]: t["t"] for t in old.get("teams", [])}
    order = [t["n"] for t in old.get("teams", [])]

    if RUN_AI:
        try:
            res = ask_claude({"today": now.strftime("%A %b %-d, %Y"), "completed_week": week - 1,
                              "current_week": week, "standings": teams, "last_week_final": last_pairs,
                              "this_week_live": pairs, "rosters": ros, "past_champions": history})
            names = {t["n"] for t in teams}
            ranked = [r for r in res["ranking"] if r["team"] in names]
            if len(ranked) == len(teams):
                order = [r["team"] for r in ranked]
                blurbs = {r["team"]: r["blurb"] for r in ranked}
                out["roast"], out["trades"] = res["roast"], res["trades"]
            else:
                print("AI ranking did not list every team; keeping old commentary.")
        except Exception as e:
            print("AI step failed, keeping old commentary:", e)

    for t in teams:
        t["t"] = blurbs.get(t["n"], "")
    teams.sort(key=lambda t: order.index(t["n"]) if t["n"] in order else t["s"])
    out["teams"] = teams
    json.dump(out, open(os.path.join(ROOT, "data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Wrote data.json for week", week)

if __name__ == "__main__":
    main()
