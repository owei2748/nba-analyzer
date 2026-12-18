# -*- coding: utf-8 -*-
import json
import math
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

def ml_to_dec(ml):
    if ml is None:
        return None
    s = str(ml).upper().strip()
    if s in ("EVEN", "EV", "EVENODDS"):
        return 2.0
    s = s.replace("+", "")
    try:
        val = float(s)
        if val > 0:
            return round(1.0 + val / 100.0, 3)
        else:
            return round(1.0 + 100.0 / abs(val), 3)
    except Exception:
        return None

def extract_odds(comp, home_team, away_team):
    odds_list = comp.get("odds") or []
    res = {"ou_line": None, "home_spread": None, "home_dec": None, "away_dec": None, "home_imp": None, "away_imp": None}
    if not odds_list:
        return res

    for o in odds_list:
        if res["ou_line"] is None and o.get("overUnder") not in (None, ""):
            try:
                res["ou_line"] = float(o.get("overUnder"))
            except Exception:
                pass

        hml = (o.get("homeTeamOdds") or {}).get("moneyLine")
        aml = (o.get("awayTeamOdds") or {}).get("moneyLine")
        if res["home_dec"] is None:
            res["home_dec"] = ml_to_dec(hml)
        if res["away_dec"] is None:
            res["away_dec"] = ml_to_dec(aml)

        if res["home_spread"] is None:
            home_abbr = str(home_team.get("abbreviation") or "").upper()
            away_abbr = str(away_team.get("abbreviation") or "").upper()
            home_cn = cn_name(home_team)
            away_cn = cn_name(away_team)
            details = str(o.get("details") or "").strip()
            home_fav = (o.get("homeTeamOdds") or {}).get("favorite")

            if details:
                parts = details.split()
                if len(parts) >= 2:
                    team_tok = parts[0].upper()
                    try:
                        num = float(parts[1].replace("+", ""))
                        if team_tok == home_abbr or team_tok in home_cn or home_cn in team_tok:
                            res["home_spread"] = num
                        elif team_tok == away_abbr or team_tok in away_cn or away_cn in team_tok:
                            res["home_spread"] = -num
                    except Exception:
                        pass

            if res["home_spread"] is None and o.get("spread") not in (None, ""):
                try:
                    sp = abs(float(o.get("spread")))
                    if home_fav is True:
                        res["home_spread"] = -sp
                    elif home_fav is False:
                        res["home_spread"] = sp
                    elif hml is not None:
                        if str(hml).startswith("-"):
                            res["home_spread"] = -sp
                        elif str(hml).startswith("+"):
                            res["home_spread"] = sp
                except Exception:
                    pass

    if res["home_dec"] and res["away_dec"] and res["home_dec"] > 1 and res["away_dec"] > 1:
        raw_h = 1.0 / res["home_dec"]
        raw_a = 1.0 / res["away_dec"]
        res["home_imp"] = round(raw_h / (raw_h + raw_a), 4)
        res["away_imp"] = round(raw_a / (raw_h + raw_a), 4)

    return res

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
        key_map[team_cn] = plist[:10]
    return key_map

def player_tier(name, key_list):
    if not name:
        return 0
    low = name.lower()
    matched_ppg = None
    matched_mpg = None
    if key_list:
        for p in key_list:
            kl = p["name"].lower()
            if kl in low or low in kl or (kl.split() and len(kl.split()[-1]) >= 3 and kl.split()[-1] in low):
                matched_ppg = p.get("ppg", 0.0)
                matched_mpg = p.get("mpg", 0.0)
                break
    star_hit = any(sw.lower() in low for sw in STAR_KEYWORDS)
    if matched_ppg is not None:
        if matched_ppg >= 20.0 or (star_hit and (matched_ppg >= 15.0 or matched_mpg >= 28.0)):
            return 2
        if matched_ppg >= 12.0 or matched_mpg >= 24.0:
            return 1
        return 0
    if star_hit:
        return 2
    return 0

def fetch_injuries(key_map):
    data = fetch_json("https://site.web.api.espn.com/apis/site/v2/sports/basketball/nba/injuries")
    out = {}
    if not data:
        return out
    for t in data.get("injuries") or []:
        cn = cn_name(t)
        keys = key_map.get(cn) or []
        items = []
        out_count, q_count, q_star = 0, 0, 0
        impact = 0.0

        for it in t.get("injuries") or []:
            ath = it.get("athlete") or {}
            name = ath.get("displayName") or it.get("fullName") or ""
            status = str(it.get("status") or (it.get("type") or {}).get("description") or "")
            low = status.lower()
            is_out = ("out" in low) or ("injured" in low) or ("surgery" in low)
            is_q = ("question" in low) or ("day-to-day" in low) or ("gtd" in low) or ("doubt" in low)

            tier = player_tier(name, keys)
            if is_out:
                out_count += 1
                if tier == 2:
                    impact += 3.0
                elif tier == 1:
                    impact += 1.5
            elif is_q:
                q_count += 1
                if tier == 2:
                    q_star += 1
                    impact += 0.8
                elif tier == 1:
                    impact += 0.4

            if name:
                tag = "*" if tier > 0 else ""
                items.append(f"{name}{tag}({status})")

        impact = min(impact, 5.0)
        out[cn] = {
            "out": min(out_count, 3),
            "q": min(q_count, 2),
            "q_star": min(q_star, 2),
            "total_out": out_count,
            "impact": round(impact, 1),
            "list": items[:10]
        }
    return out

def calc_stats(games, team_cn, limit=None):
    gs = [g for g in games if team_cn in (g["home"], g["away"])]
    gs.sort(key=lambda x: x["dt"])
    if limit:
        gs = gs[-limit:]
    if not gs:
        return {"n": 0, "w": 0, "l": 0, "pf": 112.0, "pa": 112.0, "net": 0.0, "total": 224.0}
    w = 0
    pf_sum, pa_sum, capped_sum, tot_sum = 0.0, 0.0, 0.0, 0.0
    for g in gs:
        if g["home"] == team_cn:
            pf, pa = g["hs"], g["as"]
        else:
            pf, pa = g["as"], g["hs"]
        pf_sum += pf
        pa_sum += pa
        tot_sum += (pf + pa)
        margin = pf - pa
        capped_sum += max(-15.0, min(15.0, margin))
        if pf > pa:
            w += 1
    n = len(gs)
    pf = round(pf_sum / n, 1)
    pa = round(pa_sum / n, 1)
    return {
        "n": n, "w": w, "l": n - w,
        "pf": pf, "pa": pa,
        "net": round(capped_sum / n, 1),
        "total": round(tot_sum / n, 1)
    }

def predict_market_anchored(h_last, a_last, h_season, a_season, odds, b2b_h, b2b_a, h_rest, a_rest, h_4in3, a_4in3, h_inj, a_inj):
    spread = odds["home_spread"]
    ou_line = odds["ou_line"]
    h_imp = odds["home_imp"]
    a_imp = odds["away_imp"]

    # 近況相對整季的走勢修正（很小幅，避免亂翻盤口）
    h_mom = h_last["net"] - h_season["net"]
    a_mom = a_last["net"] - a_season["net"]
    mom_adj = max(-2.0, min(2.0, (h_mom - a_mom) * 0.25))

    rest_adj = 0.0
    if b2b_h: rest_adj -= 1.5
    if b2b_a: rest_adj += 1.5
    if h_4in3: rest_adj -= 0.8
    if a_4in3: rest_adj += 0.8
    if h_rest >= 2 and a_rest == 0: rest_adj += 0.5
    if a_rest >= 2 and h_rest == 0: rest_adj -= 0.5
    rest_adj = max(-2.5, min(2.5, rest_adj))

    # 傷病只給很小修正，因為盤口已消化大部分；有球星成疑另外標記避開
    inj_adj = max(-2.0, min(2.0, a_inj.get("impact", 0.0) * 0.4 - h_inj.get("impact", 0.0) * 0.4))

    if spread is not None:
        market_margin_home = -float(spread)
        pred_margin = market_margin_home + mom_adj + rest_adj + inj_adj
        if h_imp is not None:
            base_prob = h_imp
            prob = base_prob + (pred_margin - market_margin_home) / 25.0
        else:
            prob = 1.0 / (1.0 + math.exp(-pred_margin / 6.5))
        prob = max(0.10, min(0.90, prob))
    else:
        h_mix_net = 0.70 * h_season["net"] + 0.30 * h_last["net"]
        a_mix_net = 0.70 * a_season["net"] + 0.30 * a_last["net"]
        pred_margin = (h_mix_net - a_mix_net) + 2.5 + mom_adj + rest_adj + inj_adj
        prob = 1.0 / (1.0 + math.exp(-pred_margin / 7.5))
        prob = max(0.15, min(0.85, prob))

    # 大小分：以盤口為錨，近10實際總分只做 35% 修正，且限制在 ±4.5 內
    recent_tot_avg = (h_last["total"] + a_last["total"]) / 2.0
    season_tot_avg = (h_season["total"] + a_season["total"]) / 2.0
    if ou_line is not None:
        blend = 0.65 * float(ou_line) + 0.35 * (0.7 * recent_tot_avg + 0.3 * season_tot_avg)
        injury_drag = (h_inj.get("impact", 0.0) + a_inj.get("impact", 0.0)) * 0.25
        pred_total = blend - injury_drag
        pred_total = max(float(ou_line) - 4.5, min(float(ou_line) + 4.5, pred_total))
    else:
        pred_total = 0.7 * recent_tot_avg + 0.3 * season_tot_avg - (h_inj.get("impact", 0.0) + a_inj.get("impact", 0.0)) * 0.25

    return round(prob, 4), round(pred_total, 1), round(pred_margin, 1)

def evaluate_picks(prob, pred_margin, pred_total, spread_line, ou_line, home_dec, away_dec, home_imp, away_imp, h_last, a_last, h_inj, a_inj):
    # 預設全部觀望
    win_pick = "觀望"
    spread_pick = "觀望"
    spread_diff = None
    spread_text = ""
    ou_pick = "觀望"
    ou_diff = round(pred_total - ou_line, 1) if ou_line is not None else None
    ml_pick = "觀望"
    ml_edge = None

    gtg_risk = (h_inj.get("q_star", 0) > 0) or (a_inj.get("q_star", 0) > 0)

    # 1) 獨贏/讓分高勝率共振：只做盤口強方（讓分 >= 3.5），不反市場
    if spread_line is not None:
        s = float(spread_line)
        market_margin = -s  # 正數=主隊讓分
        spread_diff = round(pred_margin - market_margin, 1)

        if abs(s) >= 3.5:
            favorite_is_home = s < 0
            if favorite_is_home:
                fav_last, fav_season = h_last, None
                fav_ok = (h_last["w"] / max(1, h_last["n"]) >= 0.5) and (h_last["net"] >= -3.0)
                if fav_ok and not gtg_risk:
                    win_pick = "主"
                    if spread_diff >= 1.0:
                        spread_pick = "主"
                        spread_text = f"主 {s:+.1f}"
            else:
                fav_ok = (a_last["w"] / max(1, a_last["n"]) >= 0.5) and (a_last["net"] >= -3.0)
                if fav_ok and not gtg_risk:
                    win_pick = "客"
                    if spread_diff <= -1.0:
                        spread_pick = "客"
                        spread_text = f"客 {-s:+.1f}"

    # 2) 大小分：只在盤口與近期總分同向、且差距 2.5~5.0 才推
    if ou_line is not None and ou_diff is not None:
        recent_h_dir = h_last["total"] - ou_line
        recent_a_dir = a_last["total"] - ou_line
        if 2.5 <= abs(ou_diff) <= 5.0:
            if ou_diff > 0 and (recent_h_dir > -2.0 and recent_a_dir > -2.0):
                ou_pick = "大"
            elif ou_diff < 0 and (recent_h_dir < 2.0 and recent_a_dir < 2.0):
                ou_pick = "小"

    # 3) 2.x 高賠：先關閉自動推（NBA 統計模型很容易反市場），避免亂報
    ml_pick = "觀望"
    ml_edge = None

    anomaly = False
    if spread_diff is not None and abs(spread_diff) > 6.0:
        anomaly = True
    if ou_diff is not None and abs(ou_diff) > 5.5:
        anomaly = True

    confs = []
    if spread_pick != "觀望" and spread_diff is not None:
        confs.append(1.2 + abs(spread_diff) / 5.0)
    if win_pick != "觀望" and spread_line is not None and abs(spread_line) >= 3.5:
        confs.append(1.0 + min(2.0, abs(spread_line) / 8.0))
    if ou_pick != "觀望" and ou_diff is not None:
        confs.append(1.1 + abs(ou_diff) / 5.0)

    confidence = round(max(confs), 2) if confs else 0.0

    return {
        "win_pick": win_pick,
        "spread_pick": spread_pick,
        "spread_diff": spread_diff,
        "spread_text": spread_text,
        "ou_pick": ou_pick,
        "ou_diff": ou_diff,
        "ml_pick": ml_pick,
        "ml_edge": ml_edge,
        "gtg_risk": gtg_risk,
        "anomaly": anomaly,
        "confidence_score": confidence
    }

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
    recs = recs[:500]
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
        state = status.get("state")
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

        h_team = home.get("team") or {}
        a_team = away.get("team") or {}
        h_cn = cn_name(h_team)
        a_cn = cn_name(a_team)
        odds = extract_odds(comp, h_team, a_team)

        if status.get("completed"):
            try:
                hs = float(home.get("score"))
                as_ = float(away.get("score"))
            except Exception:
                continue
            completed_games.append({
                "id": eid, "dt": dt, "home": h_cn, "away": a_cn,
                "hs": hs, "as": as_, "odds": odds
            })
        elif state == "pre":
            upcoming_games.append({
                "id": eid, "dt": dt, "home": h_cn, "away": a_cn,
                "odds": odds
            })

    completed_games.sort(key=lambda x: x["dt"])
    upcoming_games.sort(key=lambda x: x["dt"])

    today_date = now_tw.date()
    tomorrow_date = today_date + datetime.timedelta(days=1)
    upcoming_today = []
    for g in upcoming_games:
        g_tw_date = g["dt"].astimezone(TZ_OFFSET).date()
        if g_tw_date in (today_date, tomorrow_date):
            upcoming_today.append(g)

    key_map = get_key_players_map()
    injuries = fetch_injuries(key_map)
    hist_map = load_history()

    team_game_dates = {}
    for g in completed_games:
        et_date = g["dt"].astimezone(ET_OFFSET).date()
        for t in (g["home"], g["away"]):
            team_game_dates.setdefault(t, []).append(et_date)
    for t in team_game_dates:
        team_game_dates[t].sort()

    output_games = []
    normal_candidates = []
    watch_candidates = []
    sleep_cutoff = now_tw + datetime.timedelta(hours=6)

    for g in upcoming_today:
        h_last = calc_stats(completed_games, g["home"], limit=10)
        a_last = calc_stats(completed_games, g["away"], limit=10)
        h_season = calc_stats(completed_games, g["home"])
        a_season = calc_stats(completed_games, g["away"])

        h_inj = injuries.get(g["home"], {"out": 0, "q": 0, "q_star": 0, "total_out": 0, "impact": 0.0, "list": []})
        a_inj = injuries.get(g["away"], {"out": 0, "q": 0, "q_star": 0, "total_out": 0, "impact": 0.0, "list": []})

        game_et_date = g["dt"].astimezone(ET_OFFSET).date()
        h_dates = [x for x in team_game_dates.get(g["home"], []) if x < game_et_date]
        a_dates = [x for x in team_game_dates.get(g["away"], []) if x < game_et_date]
        h_last_date = h_dates[-1] if h_dates else None
        a_last_date = a_dates[-1] if a_dates else None

        h_rest = (game_et_date - h_last_date).days - 1 if h_last_date else 7
        a_rest = (game_et_date - a_last_date).days - 1 if a_last_date else 7
        b2b_h = 1 if h_rest == 0 else 0
        b2b_a = 1 if a_rest == 0 else 0

        h_recent_dates = [x for x in h_dates if (game_et_date - datetime.timedelta(days=4)) <= x < game_et_date]
        a_recent_dates = [x for x in a_dates if (game_et_date - datetime.timedelta(days=4)) <= x < game_et_date]
        h_4in3 = 1 if len(h_recent_dates) >= 3 else 0
        a_4in3 = 1 if len(a_recent_dates) >= 3 else 0

        odds = g["odds"]
        prob, pred_total, pred_margin = predict_market_anchored(
            h_last, a_last, h_season, a_season, odds,
            b2b_h, b2b_a, h_rest, a_rest, h_4in3, a_4in3, h_inj, a_inj
        )

        picks = evaluate_picks(
            prob, pred_margin, pred_total,
            odds["home_spread"], odds["ou_line"],
            odds["home_dec"], odds["away_dec"],
            odds["home_imp"], odds["away_imp"],
            h_last, a_last, h_inj, a_inj
        )

        g_tw_dt = g["dt"].astimezone(TZ_OFFSET)
        g_tw_date = g_tw_dt.date()
        day_tag = "今日" if g_tw_date == today_date else "明日"

        game_obj = {
            "id": str(g["id"]),
            "date": g_tw_dt.strftime("%m/%d %H:%M"),
            "ts": g_tw_dt.strftime("%Y%m%d%H%M"),
            "tw_date": g_tw_date.strftime("%m/%d"),
            "day_tag": day_tag,
            "away": g["away"], "home": g["home"],
            "home_stat": h_last, "away_stat": a_last,
            "home_season": h_season, "away_season": a_season,
            "home_inj": h_inj, "away_inj": a_inj,
            "b2b_home": b2b_h, "b2b_away": b2b_a,
            "rest_home": h_rest, "rest_away": a_rest,
            "four_in_three_home": h_4in3, "four_in_three_away": a_4in3,
            "prob": prob,
            "pred_margin": pred_margin,
            "pred_total": pred_total,
            "ou_line": odds["ou_line"],
            "diff": picks["ou_diff"],
            "spread_line": odds["home_spread"],
            "spread_diff": picks["spread_diff"],
            "home_dec": odds["home_dec"],
            "away_dec": odds["away_dec"],
            "home_imp": odds["home_imp"],
            "away_imp": odds["away_imp"],
            "win_pick": picks["win_pick"],
            "ou_pick": picks["ou_pick"],
            "spread_pick": picks["spread_pick"],
            "spread_text": picks["spread_text"],
            "ml_pick": picks["ml_pick"],
            "ml_edge": picks["ml_edge"],
            "gtg_risk": picks["gtg_risk"],
            "anomaly": picks["anomaly"],
            "score": picks["confidence_score"]
        }
        output_games.append(game_obj)

        if g["dt"] >= sleep_cutoff and not picks["gtg_risk"]:
            base_info = {
                "id": game_obj["id"],
                "date": game_obj["date"],
                "ts": game_obj["ts"],
                "away": g["away"], "home": g["home"],
                "prob": prob, "pred_margin": pred_margin, "pred_total": pred_total,
                "ou_line": odds["ou_line"], "ou_diff": picks["ou_diff"],
                "spread_line": odds["home_spread"], "spread_diff": picks["spread_diff"],
                "home_dec": odds["home_dec"], "away_dec": odds["away_dec"]
            }

            def add_cand(market, pick, line_text, edge, conf):
                cand = dict(base_info)
                cand.update({
                    "market": market, "pick": pick, "line_text": line_text,
                    "edge": edge, "confidence_score": round(conf, 2),
                    "anomaly": picks["anomaly"]
                })
                if picks["anomaly"]:
                    watch_candidates.append(cand)
                else:
                    normal_candidates.append(cand)

            if picks["win_pick"] in ("主", "客") and odds["home_spread"] is not None and abs(odds["home_spread"]) >= 3.5:
                pick_side = picks["win_pick"]
                dec = odds["home_dec"] if pick_side == "主" else odds["away_dec"]
                add_cand("強隊獨贏", pick_side, f"盤口 {odds['home_spread']:+.1f} / 賠率 {dec or '-'}", picks["spread_diff"] or 0, picks["confidence_score"])
            elif picks["spread_pick"] != "觀望":
                add_cand("讓分", picks["spread_pick"], picks["spread_text"], picks["spread_diff"] or 0, picks["confidence_score"])

            if picks["ou_pick"] != "觀望" and picks["ou_diff"] is not None:
                add_cand("大小分", picks["ou_pick"], f"{odds['ou_line']}（差 {picks['ou_diff']:+.1f}）", picks["ou_diff"], picks["confidence_score"])

        gid = str(g["id"])
        if gid not in hist_map:
            hist_map[gid] = {
                "id": gid,
                "tw_date": g_tw_date.strftime("%Y-%m-%d"),
                "date": game_obj["date"],
                "ts": game_obj["ts"],
                "away": g["away"], "home": g["home"],
                "prob": prob,
                "win_pick": picks["win_pick"],
                "pred_margin": pred_margin,
                "spread_line": odds["home_spread"],
                "spread_pick": picks["spread_pick"],
                "spread_diff": picks["spread_diff"],
                "pred_total": pred_total,
                "ou_line": odds["ou_line"],
                "diff": picks["ou_diff"],
                "ou_pick": picks["ou_pick"],
                "ml_pick": picks["ml_pick"],
                "home_dec": odds["home_dec"],
                "away_dec": odds["away_dec"],
                "score": picks["confidence_score"],
                "completed": False,
                "win_hit": None,
                "ou_hit": None,
                "spread_hit": None,
                "ml_hit": None
            }
        else:
            rec = hist_map[gid]
            if not rec.get("completed"):
                if rec.get("ou_line") is None and odds["ou_line"] is not None:
                    rec["ou_line"] = odds["ou_line"]
                    rec["diff"] = picks["ou_diff"]
                    rec["ou_pick"] = picks["ou_pick"]
                if rec.get("spread_line") is None and odds["home_spread"] is not None:
                    rec["spread_line"] = odds["home_spread"]
                    rec["spread_pick"] = picks["spread_pick"]
                    rec["spread_diff"] = picks["spread_diff"]
                if rec.get("win_pick") == "觀望" and picks["win_pick"] in ("主", "客"):
                    rec["win_pick"] = picks["win_pick"]
                    rec["prob"] = prob

    # 睡前精選：最多 2 場，同場只留最高信心市場
    normal_candidates.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    top_picks = []
    seen_matches = set()
    for c in normal_candidates:
        mkey = c["date"] + "|" + c["away"] + "|" + c["home"]
        if mkey in seen_matches:
            continue
        seen_matches.add(mkey)
        top_picks.append(c)
        if len(top_picks) >= 2:
            break

    watch_candidates.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    watch_picks = []
    seen_w = set()
    for c in watch_candidates:
        mkey = c["date"] + "|" + c["away"] + "|" + c["home"]
        if mkey in seen_w:
            continue
        seen_w.add(mkey)
        watch_picks.append(c)
        if len(watch_picks) >= 3:
            break

    # 回填完賽
    for g in completed_games:
        gid = str(g["id"])
        actual_winner = "主" if g["hs"] > g["as"] else "客"
        actual_total = g["hs"] + g["as"]
        margin_home = g["hs"] - g["as"]

        if gid in hist_map:
            rec = hist_map[gid]
            rec["completed"] = True
            rec["hs"] = g["hs"]
            rec["as"] = g["as"]
            rec["actual_winner"] = actual_winner
            rec["actual_total"] = actual_total
            rec["actual_margin_home"] = margin_home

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

            sp_pick = rec.get("spread_pick", "觀望")
            sp_line = rec.get("spread_line")
            if sp_pick in ("主", "客") and sp_line is not None:
                market_margin_home = -sp_line
                if sp_pick == "主":
                    rec["spread_hit"] = margin_home > market_margin_home
                else:
                    rec["spread_hit"] = margin_home < market_margin_home
            else:
                rec["spread_hit"] = None

            ml_pick = rec.get("ml_pick", "觀望")
            if ml_pick in ("主", "客"):
                rec["ml_hit"] = (ml_pick == actual_winner)
            else:
                rec["ml_hit"] = None

    save_history(hist_map, now_tw)

    live = {"win_sig": 0, "win_hit": 0, "ou_sig": 0, "ou_hit": 0, "spread_sig": 0, "spread_hit": 0, "ml_sig": 0, "ml_hit": 0}
    live_records = []
    for rec in hist_map.values():
        if not rec.get("completed"):
            continue
        if rec.get("win_pick") in ("主", "客") and rec.get("win_hit") is not None:
            live["win_sig"] += 1
            if rec["win_hit"]: live["win_hit"] += 1
        if rec.get("ou_pick") in ("大", "小") and rec.get("ou_hit") is not None:
            live["ou_sig"] += 1
            if rec["ou_hit"]: live["ou_hit"] += 1
        if rec.get("spread_pick") in ("主", "客") and rec.get("spread_hit") is not None:
            live["spread_sig"] += 1
            if rec["spread_hit"]: live["spread_hit"] += 1
        if rec.get("ml_pick") in ("主", "客") and rec.get("ml_hit") is not None:
            live["ml_sig"] += 1
            if rec["ml_hit"]: live["ml_hit"] += 1
        live_records.append(rec)

    live_records.sort(key=lambda x: x.get("ts", ""), reverse=True)
    live_records = live_records[:100]

    live_summary = {
        "win_sig": live["win_sig"], "win_hit": live["win_hit"],
        "win_rate": round(live["win_hit"] / live["win_sig"] * 100, 1) if live["win_sig"] else None,
        "ou_sig": live["ou_sig"], "ou_hit": live["ou_hit"],
        "ou_rate": round(live["ou_hit"] / live["ou_sig"] * 100, 1) if live["ou_sig"] else None,
        "spread_sig": live["spread_sig"], "spread_hit": live["spread_hit"],
        "spread_rate": round(live["spread_hit"] / live["spread_sig"] * 100, 1) if live["spread_sig"] else None,
        "ml_sig": live["ml_sig"], "ml_hit": live["ml_hit"],
        "ml_rate": round(live["ml_hit"] / live["ml_sig"] * 100, 1) if live["ml_sig"] else None
    }

    # 近30天回測：獨贏強隊共振（只用場前資料）
    cutoff = now_tw.date() - datetime.timedelta(days=30)
    bt = {"win_sig": 0, "win_hit": 0, "ou_sig": 0, "ou_hit": 0, "spread_sig": 0, "spread_hit": 0, "ml_sig": 0, "ml_hit": 0}
    bt_details = []
    for g in completed_games:
        g_date = g["dt"].astimezone(TZ_OFFSET).date()
        if g_date < cutoff:
            continue
        prior_games = [x for x in completed_games if x["dt"] < g["dt"]]
        if len(prior_games) < 30:
            continue
        h_last = calc_stats(prior_games, g["home"], limit=10)
        a_last = calc_stats(prior_games, g["away"], limit=10)
        h_season = calc_stats(prior_games, g["home"])
        a_season = calc_stats(prior_games, g["away"])
        if h_last["n"] < 5 or a_last["n"] < 5:
            continue

        odds = g["odds"]
        prob, pred_total, pred_margin = predict_market_anchored(
            h_last, a_last, h_season, a_season, odds,
            0, 0, 1, 1, 0, 0,
            {"out": 0, "q": 0, "q_star": 0, "impact": 0.0},
            {"out": 0, "q": 0, "q_star": 0, "impact": 0.0}
        )
        picks = evaluate_picks(
            prob, pred_margin, pred_total,
            odds["home_spread"], odds["ou_line"],
            odds["home_dec"], odds["away_dec"],
            odds["home_imp"], odds["away_imp"],
            h_last, a_last,
            {"out": 0, "q": 0, "q_star": 0, "impact": 0.0},
            {"out": 0, "q": 0, "q_star": 0, "impact": 0.0}
        )

        actual_home_win = g["hs"] > g["as"]
        actual_winner = "主" if actual_home_win else "客"
        actual_total = g["hs"] + g["as"]
        margin_home = g["hs"] - g["as"]

        win_pick = picks["win_pick"]
        win_hit = None
        if win_pick == "主":
            win_hit = actual_home_win
            bt["win_sig"] += 1
            if win_hit: bt["win_hit"] += 1
        elif win_pick == "客":
            win_hit = not actual_home_win
            bt["win_sig"] += 1
            if win_hit: bt["win_hit"] += 1

        ou_pick = picks["ou_pick"]
        ou_line = odds["ou_line"]
        ou_diff = picks["ou_diff"]
        ou_hit = None
        if ou_line is not None:
            if ou_pick == "大":
                ou_hit = actual_total > ou_line
                bt["ou_sig"] += 1
                if ou_hit: bt["ou_hit"] += 1
            elif ou_pick == "小":
                ou_hit = actual_total < ou_line
                bt["ou_sig"] += 1
                if ou_hit: bt["ou_hit"] += 1

        spread_line = odds["home_spread"]
        sp_pick = picks["spread_pick"]
        sp_diff = picks["spread_diff"]
        sp_hit = None
        if sp_pick in ("主", "客") and spread_line is not None:
            market_margin_home = -spread_line
            if sp_pick == "主":
                sp_hit = margin_home > market_margin_home
            else:
                sp_hit = margin_home < market_margin_home
            bt["spread_sig"] += 1
            if sp_hit: bt["spread_hit"] += 1

        g_tw_dt = g["dt"].astimezone(TZ_OFFSET)
        bt_details.append({
            "date": g_tw_dt.strftime("%m/%d %H:%M"),
            "ts": g_tw_dt.strftime("%Y%m%d%H%M"),
            "away": g["away"], "home": g["home"],
            "prob": prob,
            "win_pick": win_pick, "win_hit": win_hit,
            "actual_winner": actual_winner,
            "hs": g["hs"], "as": g["as"],
            "pred_margin": pred_margin,
            "spread_line": spread_line, "spread_pick": sp_pick, "spread_diff": sp_diff, "spread_hit": sp_hit,
            "pred_total": pred_total,
            "ou_line": ou_line, "diff": ou_diff, "ou_pick": ou_pick, "actual_total": actual_total, "ou_hit": ou_hit,
            "ml_pick": "觀望", "ml_hit": None
        })

    bt_details.sort(key=lambda x: x.get("ts", ""), reverse=True)
    bt_details = bt_details[:100]

    bt_out = {
        "win_sig": bt["win_sig"], "win_hit": bt["win_hit"],
        "win_rate": round(bt["win_hit"] / bt["win_sig"] * 100, 1) if bt["win_sig"] else None,
        "ou_sig": bt["ou_sig"], "ou_hit": bt["ou_hit"],
        "ou_rate": round(bt["ou_hit"] / bt["ou_sig"] * 100, 1) if bt["ou_sig"] else None,
        "spread_sig": bt["spread_sig"], "spread_hit": bt["spread_hit"],
        "spread_rate": round(bt["spread_hit"] / bt["spread_sig"] * 100, 1) if bt["spread_sig"] else None,
        "ml_sig": bt["ml_sig"], "ml_hit": bt["ml_hit"],
        "ml_rate": round(bt["ml_hit"] / bt["ml_sig"] * 100, 1) if bt["ml_sig"] else None
    }

    output = {
        "updated": now_tw.strftime("%Y-%m-%d %H:%M"),
        "games": output_games,
        "top_picks": top_picks,
        "watch_picks": watch_picks,
        "backtest": bt_out,
        "live_summary": live_summary,
        "live_records": live_records,
        "backtest_details": bt_details
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("完成，場次:", len(output_games), "精選:", len(top_picks), "需核對:", len(watch_picks), "回測:", bt_out)

if __name__ == "__main__":
    main()
