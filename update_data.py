# -*- coding: utf-8 -*-
import json
import os
import time
import urllib.request
import datetime
from concurrent.futures import ThreadPoolExecutor

TZ_OFFSET = datetime.timezone(datetime.timedelta(hours=8))
ET_OFFSET = datetime.timezone(datetime.timedelta(hours=-5))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
}

TEAM_MAP = {
    "Atlanta Hawks": "老鷹", "Boston Celtics": "塞爾提克", "Brooklyn Nets": "籃網",
    "Charlotte Hornets": "黃蜂", "Chicago Bulls": "公牛", "Cleveland Cavaliers": "騎士",
    "Dallas Mavericks": "獨行俠", "Denver Nuggets": "金塊", "Detroit Pistons": "活塞",
    "Golden State Warriors": "勇士", "Houston Rockets": "火箭", "Indiana Pacers": "溜馬",
    "LA Clippers": "快艇", "Los Angeles Clippers": "快艇", "Los Angeles Lakers": "湖人",
    "Memphis Grizzlies": "灰熊", "Miami Heat": "熱火", "Milwaukee Bucks": "公鹿",
    "Minnesota Timberwolves": "灰狼", "New Orleans Pelicans": "鵜鶘", "New York Knicks": "尼克",
    "Oklahoma City Thunder": "雷霆", "Orlando Magic": "魔術", "Philadelphia 76ers": "76人",
    "Phoenix Suns": "太陽", "Portland Trail Blazers": "拓荒者", "Sacramento Kings": "國王",
    "San Antonio Spurs": "馬刺", "Toronto Raptors": "暴龍", "Utah Jazz": "爵士",
    "Washington Wizards": "巫師"
}

ABBR_MAP = {
    "ATL": "老鷹", "BOS": "塞爾提克", "BKN": "籃網", "CHA": "黃蜂", "CHI": "公牛",
    "CLE": "騎士", "DAL": "獨行俠", "DEN": "金塊", "DET": "活塞", "GS": "勇士", "GSW": "勇士",
    "HOU": "火箭", "IND": "溜馬", "LAC": "快艇", "LAL": "湖人", "MEM": "灰熊", "MIA": "熱火",
    "MIL": "公鹿", "MIN": "灰狼", "NO": "鵜鶘", "NOP": "鵜鶘", "NY": "尼克", "NYK": "尼克",
    "OKC": "雷霆", "ORL": "魔術", "PHI": "76人", "PHX": "太陽", "PHO": "太陽",
    "POR": "拓荒者", "SAC": "國王", "SA": "馬刺", "SAS": "馬刺", "TOR": "暴龍",
    "UTA": "爵士", "UTAH": "爵士", "WSH": "巫師", "WAS": "巫師"
}

STAR_KEYWORDS = [
    "Banchero", "Wagner", "Suggs", "Carter", "Bane",
    "Mitchell", "Mobley", "Allen", "Harden", "Garland", "Thomas",
    "Sengun", "Durant", "Thompson", "Şengün",
    "Wembanyama", "Fox", "Harper", "Castle", "Johnson", "Vassell",
    "Doncic", "Reaves", "James", "Ayton", "Knecht",
    "Jokic", "Murray", "Gordon", "Braun", "Watson",
    "SGA", "Gilgeous-Alexander", "Chet", "Holmgren", "Williams",
    "Tatum", "Brown", "White", "Pritchard", "Holiday", "Porzingis",
    "Brunson", "Towns", "Anunoby", "Bridges", "Hart",
    "Curry", "Butler", "Green", "Kuminga", "Moody",
    "Edwards", "Gobert", "Randle", "McDaniels", "Conley",
    "LeBron", "Hachimura",
    "Giannis", "Lillard", "Portis", "Kuzma", "Turner",
    "Kawhi", "George", "Zubac", "Powell",
    "Embiid", "Maxey", "McCain",
    "DeRozan", "Sabonis", "LaVine",
    "Morant", "Jackson", "Edey",
    "Zion", "Ingram", "Murphy", "McCollum",
    "Booker", "Beal", "Nurkic",
    "Markkanen", "Clarkson", "Kessler", "Sexton",
    "Cunningham", "Ivey", "Duren", "Harris",
    "LaMelo", "Ball", "Miller",
    "Trae", "Young", "Capela", "Okongwu",
    "Barnes", "Quickley", "Barrett", "Poeltl", "Dick",
    "Hansen", "Yang", "Sharpe", "Camara"
]

def fetch_json(url):
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            time.sleep(1)
    return None

def cn_from_str(name):
    if not name:
        return ""
    if name in TEAM_MAP:
        return TEAM_MAP[name]
    for k, v in TEAM_MAP.items():
        if k in name or name in k:
            return v
    up = name.upper().strip()
    if up in ABBR_MAP:
        return ABBR_MAP[up]
    return name

def cn_name(team):
    full = team.get("displayName", "")
    short = team.get("shortDisplayName", "")
    abbr = team.get("abbreviation", "")
    if full in TEAM_MAP:
        return TEAM_MAP[full]
    for k, v in TEAM_MAP.items():
        if k in full or k in short:
            return v
    return ABBR_MAP.get(abbr, short or full)

def season_start_year():
    now = datetime.datetime.now(TZ_OFFSET)
    return now.year if now.month >= 8 else now.year - 1

def is_cup_championship(ev, comp):
    texts = [str(ev.get("name") or ""), str(ev.get("shortName") or "")]
    for n in (ev.get("notes") or []):
        texts.append(str(n.get("headline") or ""))
    for n in (comp.get("notes") or []):
        texts.append(str(n.get("headline") or ""))
    t = " ".join(texts).lower()
    return ("cup championship" in t) or ("in-season tournament championship" in t)

def fetch_day(date_str):
    url = f"https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={date_str}"
    data = fetch_json(url)
    return data.get("events", []) if data else []

def parse_odds(comp):
    odds_list = comp.get("odds") or []
    for o in odds_list:
        ou = o.get("overUnder")
        if ou not in (None, ""):
            try:
                return float(ou)
            except Exception:
                pass
    return None

def get_key_players_map():
    base_year = season_start_year()
    candidates = [base_year + 1, base_year]
    team_players = {}

    for season in candidates:
        url = (
            "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/statistics/byathlete"
            f"?region=us&lang=en&contentorigin=espn&page=1&limit=1000"
            f"&sort=offensive.avgPoints:desc&season={season}&seasontype=2"
        )
        data = fetch_json(url)
        if not data or not data.get("athletes"):
            continue

        temp = {}
        for a in data.get("athletes") or []:
            ath = a.get("athlete") or {}
            team_raw = (
                a.get("teamName") or a.get("teamShortName") or
                ath.get("teamName") or ath.get("teamShortName") or ""
            )
            team_cn = cn_from_str(team_raw)
            name = a.get("displayName") or ath.get("displayName") or ""
            if not team_cn or not name:
                continue

            stats = {}
            for cat in (a.get("categories") or []):
                for st in (cat.get("statistics") or []):
                    k = st.get("name") or st.get("shortName")
                    v = st.get("value")
                    if k and v is not None:
                        try:
                            stats[k] = float(v)
                        except Exception:
                            pass
            for st in (a.get("statistics") or []):
                k = st.get("name") or st.get("shortName")
                v = st.get("value")
                if k and v is not None:
                    try:
                        stats[k] = float(v)
                    except Exception:
                        pass

            ppg = stats.get("avgPoints") or stats.get("offensive.avgPoints") or 0.0
            mpg = stats.get("avgMinutes") or stats.get("general.avgMinutes") or 0.0
            temp.setdefault(team_cn, []).append({"name": name, "ppg": ppg, "mpg": mpg})

        if temp:
            team_players = temp
            break

    key_map = {}
    for team_cn, plist in team_players.items():
        plist.sort(key=lambda x: (x["ppg"], x["mpg"]), reverse=True)
        top = plist[:8]
        keys = [p["name"] for p in top if p["ppg"] >= 11.0 or p["mpg"] >= 22.0]
        if len(keys) < 5:
            keys = [p["name"] for p in top[:5]]
        key_map[team_cn] = keys
    return key_map

def is_key_player(name, key_names):
    if not name:
        return False
    low = name.lower()
    if key_names:
        for k in key_names:
            kl = k.lower()
            if kl in low or low in kl:
                return True
            parts = kl.split()
            if parts and len(parts[-1]) >= 3 and parts[-1] in low:
                return True
    for sw in STAR_KEYWORDS:
        if sw.lower() in low:
            return True
    return False

def fetch_injuries(key_map):
    data = fetch_json("https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/injuries")
    out = {}
    if not data:
        return out
    for t in data.get("injuries") or []:
        cn = cn_name(t)
        keys = key_map.get(cn) or []
        items = []
        out_key, q_key, total_out = 0, 0, 0
        for it in t.get("injuries") or []:
            ath = it.get("athlete") or {}
            name = ath.get("displayName") or it.get("fullName") or ""
            status = str(it.get("status") or (it.get("type") or {}).get("description") or "")
            low = status.lower()
            is_out = ("out" in low) or ("injured" in low) or ("surgery" in low)
            is_q = ("question" in low) or ("day-to-day" in low) or ("gtd" in low) or ("doubt" in low)
            if is_out:
                total_out += 1
            key_hit = is_key_player(name, keys)
            if is_out and key_hit:
                out_key += 1
            elif is_q and key_hit:
                q_key += 1
            if name:
                tag = "*" if key_hit else ""
                items.append(f"{name}{tag}({status})")

        if not keys and total_out > 0:
            out_key = min(total_out, 2)

        out[cn] = {
            "out": min(out_key, 3),
            "q": min(q_key, 2),
            "total_out": total_out,
            "list": items[:10]
        }
    return out

def stats_last10(games, team_cn):
    gs = [g for g in games if team_cn in (g["home"], g["away"])]
    gs.sort(key=lambda x: x["dt"])
    recent = gs[-10:]
    if not recent:
        return {"n": 0, "w": 0, "l": 0, "pf": 112.0, "pa": 112.0, "net": 0.0, "total": 224.0}
    w = 0
    pf_sum, pa_sum = 0.0, 0.0
    for g in recent:
        if g["home"] == team_cn:
            pf, pa = g["hs"], g["as"]
        else:
            pf, pa = g["as"], g["hs"]
        pf_sum += pf
        pa_sum += pa
        if pf > pa:
            w += 1
    n = len(recent)
    pf = round(pf_sum / n, 1)
    pa = round(pa_sum / n, 1)
    return {"n": n, "w": w, "l": n - w, "pf": pf, "pa": pa, "net": round(pf - pa, 1), "total": round(pf + pa, 1)}

def predict(h, a, b2b_h, b2b_a, h_inj, a_inj):
    h_wp = h["w"] / max(1, h["n"])
    a_wp = a["w"] / max(1, a["n"])
    net_diff = h["net"] - a["net"]
    wp_diff = h_wp - a_wp

    prob = 0.5 + net_diff * 0.011 + wp_diff * 0.18 + 0.03
    prob -= min(h_inj.get("out", 0), 3) * 0.035 + min(h_inj.get("q", 0), 2) * 0.01
    prob += min(a_inj.get("out", 0), 3) * 0.035 + min(a_inj.get("q", 0), 2) * 0.01

    if b2b_a:
        prob += 0.025
    if b2b_h:
        prob -= 0.025

    prob = max(0.08, min(0.92, prob))
    pred_total = round((h["pf"] + h["pa"] + a["pf"] + a["pa"]) / 2.0, 1)
    return round(prob, 4), pred_total

def make_picks(prob, diff):
    if prob >= 0.60:
        win_pick = "主"
    elif prob <= 0.40:
        win_pick = "客"
    else:
        win_pick = "觀望"

    if diff is not None:
        if diff >= 4.5:
            ou_pick = "大"
        elif diff <= -4.5:
            ou_pick = "小"
        else:
            ou_pick = "觀望"
    else:
        ou_pick = "觀望"

    score = 0.0
    if win_pick != "觀望":
        score += abs(prob - 0.5) * 100
    if ou_pick != "觀望" and diff is not None:
        score += abs(diff)
    return win_pick, ou_pick, round(score, 2)

def load_history():
    hist_map = {}
    if os.path.exists("history.json"):
        try:
            with open("history.json", "r", encoding="utf-8") as f:
                hdata = json.load(f)
            for rec in hdata.get("records", []):
                if rec.get("id"):
                    hist_map[str(rec["id"])] = rec
        except Exception:
            hist_map = {}
    return hist_map

def save_history(hist_map, now_tw):
    recs = list(hist_map.values())
    recs.sort(key=lambda x: x.get("ts", ""), reverse=True)
    recs = recs[:400]
    with open("history.json", "w", encoding="utf-8") as f:
        json.dump({"updated": now_tw.strftime("%Y-%m-%d %H:%M"), "records": recs}, f, ensure_ascii=False, indent=2)

def main():
    now_tw = datetime.datetime.now(TZ_OFFSET)
    start_date = datetime.date(season_start_year(), 10, 1)
    end_date = now_tw.date() + datetime.timedelta(days=3)

    day_list = []
    d = start_date
    while d <= end_date:
        day_list.append(d.strftime("%Y%m%d"))
        d += datetime.timedelta(days=1)

    all_events = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(fetch_day, day_list))
    for evs in results:
        all_events.extend(evs)

    completed_games = []
    upcoming_games = []
    seen_ids = set()

    for ev in all_events:
        eid = ev.get("id")
        if eid in seen_ids:
            continue
        seen_ids.add(eid)

        comp = (ev.get("competitions") or [{}])[0]
        status = (comp.get("status") or {}).get("type") or {}
        season_type = (ev.get("season") or {}).get("type")
        if season_type and season_type != 2:
            continue
        if is_cup_championship(ev, comp):
            continue

        home = next((c for c in comp.get("competitors", []) if c.get("homeAway") == "home"), None)
        away = next((c for c in comp.get("competitors", []) if c.get("homeAway") == "away"), None)
        if not home or not away:
            continue

        try:
            dt = datetime.datetime.fromisoformat(ev["date"].replace("Z", "+00:00"))
        except Exception:
            continue

        h_cn = cn_name(home.get("team") or {})
        a_cn = cn_name(away.get("team") or {})

        if status.get("completed"):
            try:
                hs = float(home.get("score"))
                as_ = float(away.get("score"))
            except Exception:
                continue
            completed_games.append({
                "id": eid, "dt": dt, "home": h_cn, "away": a_cn,
                "hs": hs, "as": as_, "ou": parse_odds(comp)
            })
        else:
            upcoming_games.append({
                "id": eid, "dt": dt, "home": h_cn, "away": a_cn,
                "ou": parse_odds(comp)
            })

    completed_games.sort(key=lambda x: x["dt"])
    upcoming_games.sort(key=lambda x: x["dt"])

    today_date = now_tw.date()
    tomorrow_date = today_date + datetime.timedelta(days=1)
    today_games = []
    for g in upcoming_games:
        g_tw_date = g["dt"].astimezone(TZ_OFFSET).date()
        if g_tw_date in (today_date, tomorrow_date):
            today_games.append(g)

    key_map = get_key_players_map()
    injuries = fetch_injuries(key_map)
    hist_map = load_history()

    last_game_date = {}
    for g in completed_games:
        et_date = g["dt"].astimezone(ET_OFFSET).date()
        for t in (g["home"], g["away"]):
            if t not in last_game_date or et_date > last_game_date[t]:
                last_game_date[t] = et_date

    output_games = []
    for g in today_games:
        h_stat = stats_last10(completed_games, g["home"])
        a_stat = stats_last10(completed_games, g["away"])
        h_inj = injuries.get(g["home"], {"out": 0, "q": 0, "total_out": 0, "list": []})
        a_inj = injuries.get(g["away"], {"out": 0, "q": 0, "total_out": 0, "list": []})

        game_et_date = g["dt"].astimezone(ET_OFFSET).date()
        b2b_h = 1 if last_game_date.get(g["home"]) == game_et_date - datetime.timedelta(days=1) else 0
        b2b_a = 1 if last_game_date.get(g["away"]) == game_et_date - datetime.timedelta(days=1) else 0

        prob, pred_total = predict(h_stat, a_stat, b2b_h, b2b_a, h_inj, a_inj)
        ou = g["ou"]
        diff = round(pred_total - ou, 1) if ou is not None else None
        win_pick, ou_pick, score = make_picks(prob, diff)

        g_tw_dt = g["dt"].astimezone(TZ_OFFSET)
        g_tw_date = g_tw_dt.date()
        day_tag = "今日" if g_tw_date == today_date else "明日"

        output_games.append({
            "date": g_tw_dt.strftime("%m/%d %H:%M"),
            "ts": g_tw_dt.strftime("%Y%m%d%H%M"),
            "tw_date": g_tw_date.strftime("%m/%d"),
            "day_tag": day_tag,
            "away": g["away"], "home": g["home"],
            "home_stat": h_stat, "away_stat": a_stat,
            "home_inj": h_inj, "away_inj": a_inj,
            "b2b_home": b2b_h, "b2b_away": b2b_a,
            "prob": prob, "pred_total": pred_total,
            "ou_line": ou, "diff": diff,
            "win_pick": win_pick, "ou_pick": ou_pick,
            "score": score
        })

        gid = str(g["id"])
        if gid not in hist_map:
            hist_map[gid] = {
                "id": gid,
                "tw_date": g_tw_date.strftime("%Y-%m-%d"),
                "date": g_tw_dt.strftime("%m/%d %H:%M"),
                "ts": g_tw_dt.strftime("%Y%m%d%H%M"),
                "away": g["away"], "home": g["home"],
                "prob": prob, "win_pick": win_pick,
                "pred_total": pred_total, "ou_line": ou,
                "diff": diff, "ou_pick": ou_pick,
                "score": score, "completed": False,
                "win_hit": None, "ou_hit": None
            }
        else:
            rec = hist_map[gid]
            if not rec.get("completed") and rec.get("ou_line") is None and ou is not None:
                rec["ou_line"] = ou
                rec["diff"] = diff
                rec["ou_pick"] = ou_pick

    # 把已完賽結果自動填回 history
    for g in completed_games:
        gid = str(g["id"])
        actual_winner = "主" if g["hs"] > g["as"] else "客"
        actual_total = g["hs"] + g["as"]
        if gid in hist_map:
            rec = hist_map[gid]
            rec["completed"] = True
            rec["hs"] = g["hs"]
            rec["as"] = g["as"]
            rec["actual_winner"] = actual_winner
            rec["actual_total"] = actual_total

            wp = rec.get("win_pick", "觀望")
            if wp == "主":
                rec["win_hit"] = (actual_winner == "主")
            elif wp == "客":
                rec["win_hit"] = (actual_winner == "客")
            else:
                rec["win_hit"] = None

            ou_pick = rec.get("ou_pick", "觀望")
            ou_line = rec.get("ou_line")
            if ou_pick == "大" and ou_line is not None:
                rec["ou_hit"] = actual_total > ou_line
            elif ou_pick == "小" and ou_line is not None:
                rec["ou_hit"] = actual_total < ou_line
            else:
                rec["ou_hit"] = None

    save_history(hist_map, now_tw)

    # 即時記錄統計（有存到 history 的）
    live_win_sig = 0
    live_win_hit = 0
    live_ou_sig = 0
    live_ou_hit = 0
    live_records = []

    for rec in hist_map.values():
        if rec.get("completed"):
            if rec.get("win_pick") in ("主", "客") and rec.get("win_hit") is not None:
                live_win_sig += 1
                if rec["win_hit"]:
                    live_win_hit += 1
            if rec.get("ou_pick") in ("大", "小") and rec.get("ou_hit") is not None:
                live_ou_sig += 1
                if rec["ou_hit"]:
                    live_ou_hit += 1
            live_records.append(rec)

    live_records.sort(key=lambda x: x.get("ts", ""), reverse=True)
    live_records = live_records[:80]

    live_summary = {
        "win_sig": live_win_sig,
        "win_hit": live_win_hit,
        "win_rate": round(live_win_hit / live_win_sig * 100, 1) if live_win_sig else None,
        "ou_sig": live_ou_sig,
        "ou_hit": live_ou_hit,
        "ou_rate": round(live_ou_hit / live_ou_sig * 100, 1) if live_ou_sig else None,
    }

    # 近 30 天模型回測
    cutoff = now_tw.date() - datetime.timedelta(days=30)
    bt = {"win_sig": 0, "win_hit": 0, "ou_sig": 0, "ou_hit": 0}
    bt_details = []

    for g in completed_games:
        g_date = g["dt"].astimezone(TZ_OFFSET).date()
        if g_date < cutoff:
            continue
        prior_games = [x for x in completed_games if x["dt"] < g["dt"]]
        if len(prior_games) < 20:
            continue
        h_stat = stats_last10(prior_games, g["home"])
        a_stat = stats_last10(prior_games, g["away"])
        if h_stat["n"] < 5 or a_stat["n"] < 5:
            continue

        prob, pred_total = predict(h_stat, a_stat, 0, 0, {"out": 0, "q": 0}, {"out": 0, "q": 0})
        actual_home_win = g["hs"] > g["as"]
        actual_winner = "主" if actual_home_win else "客"
        actual_total = g["hs"] + g["as"]

        win_pick = "主" if prob >= 0.60 else ("客" if prob <= 0.40 else "觀望")
        win_hit = None
        if win_pick == "主":
            win_hit = actual_home_win
            bt["win_sig"] += 1
            if win_hit:
                bt["win_hit"] += 1
        elif win_pick == "客":
            win_hit = not actual_home_win
            bt["win_sig"] += 1
            if win_hit:
                bt["win_hit"] += 1

        ou_line = g["ou"]
        diff = round(pred_total - ou_line, 1) if ou_line is not None else None
        ou_pick = "觀望"
        if diff is not None:
            if diff >= 4.5:
                ou_pick = "大"
            elif diff <= -4.5:
                ou_pick = "小"
        ou_hit = None
        if ou_line is not None:
            if ou_pick == "大":
                ou_hit = actual_total > ou_line
                bt["ou_sig"] += 1
                if ou_hit:
                    bt["ou_hit"] += 1
            elif ou_pick == "小":
                ou_hit = actual_total < ou_line
                bt["ou_sig"] += 1
                if ou_hit:
                    bt["ou_hit"] += 1

        g_tw_dt = g["dt"].astimezone(TZ_OFFSET)
        bt_details.append({
            "date": g_tw_dt.strftime("%m/%d %H:%M"),
            "ts": g_tw_dt.strftime("%Y%m%d%H%M"),
            "away": g["away"], "home": g["home"],
            "prob": prob,
            "win_pick": win_pick,
            "win_hit": win_hit,
            "actual_winner": actual_winner,
            "hs": g["hs"], "as": g["as"],
            "pred_total": pred_total,
            "ou_line": ou_line,
            "diff": diff,
            "ou_pick": ou_pick,
            "actual_total": actual_total,
            "ou_hit": ou_hit
        })

    bt_details.sort(key=lambda x: x.get("ts", ""), reverse=True)
    bt_details = bt_details[:80]

    bt_out = {
        "win_sig": bt["win_sig"],
        "win_hit": bt["win_hit"],
        "win_rate": round(bt["win_hit"] / bt["win_sig"] * 100, 1) if bt["win_sig"] else None,
        "ou_sig": bt["ou_sig"],
        "ou_hit": bt["ou_hit"],
        "ou_rate": round(bt["ou_hit"] / bt["ou_sig"] * 100, 1) if bt["ou_sig"] else None,
    }

    output = {
        "updated": now_tw.strftime("%Y-%m-%d %H:%M"),
        "games": output_games,
        "backtest": bt_out,
        "live_summary": live_summary,
        "live_records": live_records,
        "backtest_details": bt_details
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("完成，場次:", len(output_games), "即時記錄:", live_summary, "回測:", bt_out)

if __name__ == "__main__":
    main()
