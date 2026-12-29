#!/usr/bin/env python3
"""Dual-Mode Bilingual CLI for the `state-personas` Agent Skill (ZH / EN).

Works seamlessly in TWO environments with zero third-party pip dependencies:
  1. Full Repo Mode (inside `9thpreacher/state-personas`): imports the full live `simulator/`
     engine (FRED, GDELT 2.0, AER GPR, JME TPU, 8-nation panel).
  2. Standalone Skill Mode (installed alone from `9thpreacher/state-personas-skill` into
     ~/.gemini/config/skills/state-personas, ~/.claude/skills/state-personas, etc.):
     runs the exact self-contained Python personality math against bundled `resources/`
     (`nation-cards.json` + `baseline_snapshot.json`).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

_THIS_FILE = Path(__file__).resolve()
_SKILL_ROOT = _THIS_FILE.parents[1]
_RESOURCES_DIR = _SKILL_ROOT / "resources"
EIGHT_NATIONS = ("CHN", "USA", "RUS", "DEU", "JPN", "GBR", "IND", "SGP")

# Detect if full simulator repo is available alongside this skill
_FULL_ENGINE_AVAILABLE = False
for _cand in (_SKILL_ROOT.parents[1], _SKILL_ROOT.parent):
    if (_cand / "simulator" / "event_oracle.py").exists():
        if str(_cand) not in sys.path:
            sys.path.insert(0, str(_cand))
        try:
            from simulator.engine import (  # type: ignore
                _clamp,
                compute_effective_ocean,
                compute_esi,
                load_nation_card,
                predict_multidimensional_response,
            )
            from simulator.event_oracle import (  # type: ignore
                _build_nation_baseline_env,
                _build_plain_judgment,
                _get_calibrated_chn_traits,
                _load_bible_card_meta,
                detect_country_from_text,
                predict_black_swan_reaction,
            )
            from simulator.live_feeds import parse_event_text_to_shock  # type: ignore
            from simulator.models import EnvironmentState  # type: ignore
            from simulator.simple_alerts import build_simple_alerts_payload  # type: ignore

            _FULL_ENGINE_AVAILABLE = True
        except Exception:
            _FULL_ENGINE_AVAILABLE = False
        break


def _clamp_local(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(v)))


def _sigmoid_local(x: float) -> float:
    x = _clamp_local(x, -25.0, 25.0)
    return 1.0 / (1.0 + math.exp(-x))


def _load_standalone_resources() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    snap = json.loads((_RESOURCES_DIR / "baseline_snapshot.json").read_text(encoding="utf-8"))
    cards_raw = json.loads((_RESOURCES_DIR / "nation-cards.json").read_text(encoding="utf-8"))
    cards = {n["iso_code"]: n for n in cards_raw.get("nations", [])}
    return snap, cards


def _detect_country_standalone(event_text: str) -> str:
    low = (event_text or "").strip().lower()
    if any(k in low for k in ("中国", "对华", "中美", "台海", "南海", "两会", "政治局", "人民币", "稀土", "china", "beijing", "chn")):
        return "CHN"
    if any(k in low for k in ("美国宣布", "美方宣布", "美国加征", "美方加征", "美国断供", "美方断供")) and not any(
        k in low for k in ("美国会", "美方会", "美国通胀", "美联储", "美国经济")
    ):
        return "CHN"
    for iso, kws in [
        ("RUS", ("俄罗斯", "俄乌", "普京", "莫斯科", "卢布", "russia", "moscow", "kremlin")),
        ("JPN", ("日本", "日元", "日银", "东京", "japan", "boj", "tokyo")),
        ("DEU", ("德国", "柏林", "欧元区", "德意志", "germany", "berlin")),
        ("GBR", ("英国", "英镑", "伦敦", "britain", "london", "uk ")),
        ("IND", ("印度", "莫迪", "新德里", "卢比", "india", "modi", "delhi")),
        ("SGP", ("新加坡", "淡马锡", "新元", "singapore", "sgp")),
        ("USA", ("美国", "美联储", "白宫", "华盛顿", "特朗普", "美元", "美债", "usa", "fed ", "washington")),
    ]:
        if any(k in low for k in kws):
            return iso
    return "CHN"


def _parse_event_standalone(event_text: str) -> Dict[str, Any]:
    txt = (event_text or "").strip()
    low = txt.lower()
    war_kws = (
        "打起来", "开战", "开打", "开火", "交火", "动武", "攻打", "武统", "入侵", "空袭",
        "轰炸", "导弹打击", "宣战", "热战", "爆发战争", "爆发冲突", "打仗", "武装冲突",
        "at war", "war breaks out", "invades", "invasion", "airstrike", "missile strike",
        "armed conflict", "shooting war", "opened fire", "kinetic war", "military strike",
    )
    war_active = any(k in low for k in war_kws) or bool(re.search(r"(?:和|跟|与|对|同).{1,10}(?:打起来|开战|开打|交火|开火|动武|打仗)", txt))
    if war_active and any(k in low for k in ("停火", "结束战争", "和谈", "ceasefire", "peace deal")):
        war_active = False
    amp = 1.35 if (war_active or any(k in low for k in ("全面", "极限", "100%", "三位数", "突发", "彻底", "封锁", "all-out", "total", "sweeping"))) else (
        0.65 if any(k in low for k in ("温和", "小幅", "局部", "mild", "modest", "limited")) else 1.0
    )
    tariff = min(100.0, 55.0 * amp) if any(k in low for k in ("关税", "贸易战", "301", "tariff", "trade war", "levy")) else 0.0
    tech = min(100.0, 65.0 * amp) if any(k in low for k in ("芯片", "半导体", "算力", "断供", "制裁", "chip", "semiconductor", "sanction", "embargo")) else 0.0
    geo = 100.0 if war_active else (min(100.0, 75.0 * amp) if any(k in low for k in ("台海", "台湾", "南海", "主权", "军演", "封锁", "战争", "冲突", "霍尔木兹", "航运", "taiwan", "blockade", "military", "war", "hormuz")) else 0.0)
    truce = 0.0 if war_active else (min(0.55, 0.35 * amp) if any(k in low for k in ("休战", "降税", "协议", "免签", "缓和", "停火", "和谈", "truce", "rollback", "deal", "ceasefire", "price floor")) else 0.0)
    gfc = min(0.45, 0.25 * amp) if any(k in low for k in ("加息", "强美元", "贬值", "油价", "通胀", "rate hike", "oil shock", "inflation")) else (
        -0.20 if any(k in low for k in ("降息", "宽松", "rate cut", "dovish")) else 0.0
    )
    dom = min(55.0, 32.0 * amp) if any(k in low for k in ("失业", "通缩", "违约", "地方债", "衰退", "赤字", "unemployment", "deflation", "recession")) else (
        -25.0 if any(k in low for k in ("特别国债", "财政发钱", "消费补贴", "救市", "stimulus")) else 0.0
    )
    pct_m = re.search(r"(\d{2,3})\s*%", txt)
    if pct_m and tariff > 0:
        tariff = min(100.0, float(pct_m.group(1)))
    if war_active:
        domain = "kinetic_war"
    elif truce > 0 and truce * 100.0 >= max(tariff, tech, geo) * 0.45:
        domain = "deescalation"
    elif geo > 0 and geo >= max(tariff, tech):
        domain = "geopolitical_tension"
    elif tariff > 0 or tech > 0:
        domain = "trade_tech"
    elif abs(gfc) > 0:
        domain = "financial_macro"
    elif abs(dom) > 0:
        domain = "domestic_crisis"
    else:
        domain = "general"
    ext_delta = 0.65 if war_active else round(_clamp_local(0.35 * (tariff / 100.0) + 0.45 * (tech / 100.0) + 0.48 * (geo / 100.0) - 0.30 * truce, -0.30, 0.65), 4)
    return {
        "event_domain": domain,
        "war_active": war_active,
        "tariff_shock": round(tariff, 1),
        "tech_embargo": round(tech, 1),
        "geopolitical_friction": round(geo, 1),
        "domestic_stress_shock": round(dom, 1),
        "delta_truce_window": round(truce, 3),
        "delta_gfc": round(gfc, 3),
        "delta_external_shock": ext_delta,
        "trauma_trigger": bool(war_active or tech >= 50.0 or geo >= 70.0),
    }


def _standalone_response(card: Dict[str, Any], env: Dict[str, Any]) -> Tuple[float, Dict[str, float], float, Dict[str, float]]:
    oc = card["ocean"]
    O = float(oc.get("openness", oc.get("O", 0.5)))
    C = float(oc.get("conscientiousness", oc.get("C", 0.5)))
    E = float(oc.get("extraversion", oc.get("E", 0.5)))
    A = float(oc.get("agreeableness", oc.get("A", 0.5)))
    N = float(oc.get("neuroticism", oc.get("N", 0.5)))
    if card["iso_code"] == "CHN":
        O, N = 0.462, 0.648
    cr = card.get("circadian_rhythm", card.get("polity_tide", {}))
    alpha = float(cr.get("alpha", 0.35))
    tau = float(cr.get("tau_months", 12.0))
    esi = 0.28 * env["misery_index"] + 0.28 * env["debt_service_ratio"] + 0.24 * env["fiscal_tightness"] + 0.20 * env["asset_wealth_drag"]
    cushion = env["real_cushion"]
    n_eff = _clamp_local(N + 0.32 * (esi - 0.45) + 0.14 * max(0.0, 0.45 - cushion), 0.10, 0.98)
    o_eff = _clamp_local(O - 0.28 * (esi - 0.45) + (0.24 * (0.34 - cushion) if cushion < 0.34 else 0.0), 0.10, 0.95)
    m_cycle = 1.0 + alpha * math.exp(-env["months_to_cycle_node"] / max(1.0, tau))
    ext_s = env["external_shock"]
    trauma = bool(env["trauma_trigger"])
    hijack = _clamp_local((0.45 if trauma else 0.0) + max(0.0, (ext_s - 0.58) * 1.1) + max(0.0, (esi - 0.62) * 0.8), 0.0, 1.0)

    drive = (
        -0.55
        + 1.55 * n_eff * ext_s * m_cycle
        + 0.70 * (1.0 - A) * ext_s
        + 0.50 * (1.0 - o_eff) * env["proxy_stress"]
        + (1.25 if trauma else 0.0)
        - 1.10 * env["rival_pain"] * (0.35 + o_eff)
        - (0.55 * (0.36 - cushion) if cushion < 0.36 else 0.0)
    )
    prob = _clamp_local(_sigmoid_local(drive), 0.05, 0.95)
    action_4d = {
        "domestic_control": round(_clamp_local(0.32 + 0.35 * C + 0.25 * env["proxy_stress"] + 0.18 * hijack - 0.15 * o_eff, 0.05, 0.96), 4),
        "industrial_mobilization": round(_clamp_local(0.28 + 0.30 * C + 0.32 * ext_s + (0.25 if trauma else 0.0), 0.05, 0.96), 4),
        "external_counterstrike": round(_clamp_local(0.22 + 0.40 * (1.0 - A) + 0.38 * ext_s + (0.28 if trauma else 0.0) - 0.22 * env["rival_pain"], 0.05, 0.96), 4),
        "tactical_openness": round(_clamp_local(0.30 + 0.42 * o_eff + 0.30 * env["rival_pain"] - 0.30 * ext_s - (0.24 if trauma else 0.0), 0.05, 0.95), 4),
    }
    return prob, action_4d, round(esi, 4), {"O_eff": round(o_eff, 4), "N_eff": round(n_eff, 4), "hijack": round(hijack, 4)}


def _run_ask_standalone(args: argparse.Namespace) -> Dict[str, Any]:
    snap, cards = _load_standalone_resources()
    req_iso = (args.iso or "AUTO").strip().upper()
    iso = _detect_country_standalone(args.event) if req_iso == "AUTO" else (req_iso if req_iso in EIGHT_NATIONS else "CHN")
    card = cards[iso]
    base_rec = snap["nation_baselines"][iso]
    base_env = dict(base_rec["env"])
    parsed = _parse_event_standalone(args.event)

    if args.tariff is not None:
        parsed["tariff_shock"] = round(_clamp_local(args.tariff, 0.0, 100.0), 1)
    if args.tech is not None:
        parsed["tech_embargo"] = round(_clamp_local(args.tech, 0.0, 100.0), 1)
    if args.geo is not None:
        parsed["geopolitical_friction"] = round(_clamp_local(args.geo, 0.0, 100.0), 1)
    if args.domestic is not None:
        parsed["domestic_stress_shock"] = round(_clamp_local(args.domestic, -30.0, 55.0), 1)
    if args.truce is not None:
        parsed["delta_truce_window"] = round(_clamp_local(args.truce, 0.0, 0.55), 3)
    if args.gfc is not None:
        parsed["delta_gfc"] = round(_clamp_local(args.gfc, -0.25, 0.45), 3)
    parsed["delta_external_shock"] = round(
        _clamp_local(
            0.35 * (parsed["tariff_shock"] / 100.0)
            + 0.45 * (parsed["tech_embargo"] / 100.0)
            + 0.40 * (parsed["geopolitical_friction"] / 100.0)
            - 0.30 * parsed["delta_truce_window"],
            -0.30,
            0.65,
        ),
        4,
    )
    parsed["trauma_trigger"] = bool(args.redline or parsed["tech_embargo"] >= 50.0 or parsed["geopolitical_friction"] >= 70.0)

    post_env = dict(base_env)
    post_env["external_shock"] = round(_clamp_local(base_env["external_shock"] + parsed["delta_external_shock"], 0.05, 1.0), 4)
    post_env["rival_pain"] = round(_clamp_local(base_env["rival_pain"] + parsed["delta_truce_window"], 0.05, 1.0), 4)
    post_env["global_liquidity_squeeze"] = round(_clamp_local(base_env["global_liquidity_squeeze"] + parsed["delta_gfc"], 0.10, 1.0), 4)
    dom_shift = parsed["domestic_stress_shock"] / 100.0
    post_env["misery_index"] = round(_clamp_local(base_env["misery_index"] + 0.65 * dom_shift, 0.10, 0.98), 4)
    post_env["proxy_stress"] = round(_clamp_local(base_env["proxy_stress"] + 0.70 * dom_shift, 0.15, 0.98), 4)
    post_env["real_cushion"] = round(_clamp_local(base_env["real_cushion"] - 0.55 * dom_shift - 0.25 * max(0.0, parsed["delta_external_shock"]), 0.16, 0.88), 4)
    post_env["trauma_trigger"] = bool(base_env.get("trauma_trigger") or parsed["trauma_trigger"])

    base_p, base_4d, _, _ = _standalone_response(card, base_env)
    eval_env = dict(post_env)
    if eval_env["trauma_trigger"]:
        eval_env["real_cushion"] = max(0.40, base_env["real_cushion"])
    post_p, post_4d, esi_post, eff = _standalone_response(card, eval_env)
    if parsed.get("war_active"):
        post_p = max(post_p, 0.88)
        post_4d = {
            "domestic_control": max(post_4d["domestic_control"], 0.88),
            "industrial_mobilization": max(post_4d["industrial_mobilization"], 0.88),
            "external_counterstrike": max(post_4d["external_counterstrike"], 0.90),
            "tactical_openness": min(post_4d["tactical_openness"], 0.12),
        }

    is_en = args.lang == "en"
    prof = (snap["profiles_en"] if is_en else snap["profiles_zh"])[iso]
    cname = prof["name"] if is_en else card["name_zh"]
    nick = prof["nickname"]
    if parsed.get("war_active"):
        likely = (
            [
                f"Shift immediately into wartime mobilization and strategic defense rather than peacetime commercial bargaining",
                f"Lock down domestic financial, currency, energy, and supply-chain guardrails to prevent internal disorder",
                f"Signal high-intensity deterrence and asymmetric counter-levers against external intervention",
            ]
            if is_en
            else [
                "立即切入战时/准战时最高动员与战略资源统筹，暂停和平期日常经济算盘",
                "对内第一时间启动金融稳定、资本外汇管制、能源粮食储备调度与舆论稳盘",
                "针对第三方军事介入或极端金融冻结，亮出高烈度威慑与不对称反制底牌",
            ]
        )
        headline = (
            f"Wartime survival mode: {cname} ({nick}) is likely to {likely[0]}."
            if is_en
            else f"战时最高动员：{cname}（{nick}）大概率{likely[0]}。"
        )
    else:
        likely = []
        if post_env["trauma_trigger"] or post_4d["external_counterstrike"] >= 0.55:
            likely.append(prof["hardline_do"])
        if post_4d["domestic_control"] >= 0.58:
            likely.append(prof["control_do"])
        if post_4d["tactical_openness"] >= 0.48 or parsed["delta_truce_window"] > 0.15:
            likely.append(prof["open_do"])
        if post_env["real_cushion"] < 0.38 or esi_post >= 0.62:
            likely.append(prof["crunch_do"])
        if len(likely) < 2:
            likely.append(prof["control_do"] if post_p >= 0.5 else prof["open_do"])
        likely = list(dict.fromkeys(likely))[:3]

        headline = (
            f"{'Red line hit' if post_env['trauma_trigger'] else ('Pragmatic pivot' if parsed['delta_truce_window'] > 0.15 else 'Expected stance')}: {cname} ({nick}) is likely to {likely[0]}."
            if is_en
            else f"{'踩中红线' if post_env['trauma_trigger'] else ('务实接招' if parsed['delta_truce_window'] > 0.15 else '综合应对')}：{cname}（{nick}）大概率{likely[0]}。"
        )
    return {
        "mode": "standalone_skill_engine",
        "event_text": args.event,
        "nation_profile": {"iso_code": iso, "name": cname, "persona_nickname": nick, "months_to_cycle_node": round(base_env["months_to_cycle_node"], 1)},
        "parsed_shock": parsed,
        "baseline_prediction": {"hardline_probability": round(base_p, 4), "action_4d": base_4d},
        "post_event_prediction": {"hardline_probability": round(post_p, 4), "action_4d": post_4d, "trauma_active": post_env["trauma_trigger"], "hijack_intensity": eff["hijack"]},
        "plain_judgment": {
            "lang": args.lang,
            "country_name": cname,
            "persona_nickname": nick,
            "persona_tagline": prof["tagline"],
            "headline_verdict": headline,
            "core_redline": prof["redline_plain"],
            "likely_actions": likely,
        },
        "data_feed_status": {"mode": "bundled_snapshot", "fetched_at_utc": base_rec.get("fetched_at_utc", "")},
    }


def _run_ask_full(args: argparse.Namespace) -> Dict[str, Any]:
    has_override = any(getattr(args, f) is not None for f in ("tariff", "tech", "geo", "domestic", "truce", "gfc")) or args.redline
    if not has_override:
        return predict_black_swan_reaction(
            event_text=args.event,
            use_live_data=not args.offline,
            iso_code=args.iso,
            lang=args.lang,
            llm_config=None,
        )

    req_iso = (args.iso or "AUTO").strip().upper()
    resolved_iso = detect_country_from_text(args.event) if req_iso == "AUTO" else (req_iso if req_iso in EIGHT_NATIONS else "CHN")
    traits = _get_calibrated_chn_traits() if resolved_iso == "CHN" else load_nation_card(resolved_iso)
    card_meta = _load_bible_card_meta(resolved_iso)
    base_env, snap = _build_nation_baseline_env(resolved_iso, use_live_data=not args.offline, months_to_cycle_node=16.0)
    parsed = parse_event_text_to_shock(args.event)

    if args.tariff is not None:
        parsed["tariff_shock"] = round(_clamp(args.tariff, 0.0, 100.0), 1)
    if args.tech is not None:
        parsed["tech_embargo"] = round(_clamp(args.tech, 0.0, 100.0), 1)
    if args.geo is not None:
        parsed["geopolitical_friction"] = round(_clamp(args.geo, 0.0, 100.0), 1)
    if args.domestic is not None:
        parsed["domestic_stress_shock"] = round(_clamp(args.domestic, -30.0, 55.0), 1)
    if args.truce is not None:
        parsed["delta_truce_window"] = round(_clamp(args.truce, 0.0, 0.55), 3)
    if args.gfc is not None:
        parsed["delta_gfc"] = round(_clamp(args.gfc, -0.25, 0.45), 3)

    parsed["delta_external_shock"] = round(
        _clamp(
            0.35 * (parsed["tariff_shock"] / 100.0)
            + 0.45 * (parsed["tech_embargo"] / 100.0)
            + 0.40 * (parsed["geopolitical_friction"] / 100.0)
            - 0.30 * parsed["delta_truce_window"],
            -0.30,
            0.65,
        ),
        4,
    )
    parsed["trauma_trigger"] = bool(args.redline or parsed["tech_embargo"] >= 55.0 or parsed["geopolitical_friction"] >= 70.0)

    post_env = EnvironmentState(**base_env.__dict__)
    post_env.external_shock = round(_clamp(base_env.external_shock + parsed["delta_external_shock"], 0.05, 1.0), 4)
    post_env.rival_pain = round(_clamp(base_env.rival_pain + parsed["delta_truce_window"], 0.05, 1.0), 4)
    post_env.global_liquidity_squeeze = round(_clamp(base_env.global_liquidity_squeeze + parsed["delta_gfc"], 0.10, 1.0), 4)
    dom_shift = parsed["domestic_stress_shock"] / 100.0
    post_env.misery_index = round(_clamp(base_env.misery_index + 0.65 * dom_shift, 0.10, 0.98), 4)
    post_env.proxy_stress = round(_clamp(base_env.proxy_stress + 0.70 * dom_shift, 0.15, 0.98), 4)
    post_env.real_cushion = round(_clamp(base_env.real_cushion - 0.55 * dom_shift - 0.25 * max(0.0, parsed["delta_external_shock"]), 0.16, 0.88), 4)
    post_env.trauma_trigger = bool(base_env.trauma_trigger or parsed["trauma_trigger"])

    active = {"v1_base_ocean", "v2_econ_scarcity_signaling", "v3_rival_asymmetry", "v4_global_financial_cycle"}
    base_prob, base_4d, _ = predict_multidimensional_response(traits, base_env, active_theories=active, use_dynamic_hijack=True)
    post_prob, post_4d, bd_post = predict_multidimensional_response(traits, post_env, active_theories=active, use_dynamic_hijack=True)
    esi_post = compute_esi(post_env.misery_index, post_env.debt_service_ratio, post_env.fiscal_tightness, post_env.asset_wealth_drag)
    eff_post = compute_effective_ocean(traits, esi_post, post_env.real_cushion)

    plain = _build_plain_judgment(
        resolved_iso, traits, args.event, parsed, base_env, post_env, base_prob, post_prob, base_4d, post_4d, esi_post, eff_post, lang=args.lang, llm_cfg=None
    )
    return {
        "mode": "full_simulator_engine",
        "event_text": args.event,
        "nation_profile": {"iso_code": resolved_iso, "name_zh": traits.name_zh, "archetype_zh": card_meta.get("archetype_zh", ""), "months_to_cycle_node": round(base_env.months_to_cycle_node, 1)},
        "parsed_shock": parsed,
        "baseline_prediction": {"hardline_probability": round(_clamp(base_prob, 0.05, 0.95), 4), "action_4d": base_4d},
        "post_event_prediction": {"hardline_probability": round(_clamp(post_prob, 0.05, 0.95), 4), "action_4d": post_4d, "trauma_active": post_env.trauma_trigger, "hijack_intensity": bd_post.get("hijack_intensity", 0.0)},
        "plain_judgment": plain,
        "data_feed_status": {"mode": snap["mode"], "fetched_at_utc": snap["fetched_at_utc"]},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="State Personas Bilingual Skill CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_al = sub.add_parser("alerts", help="Get recent trusted-source personality forecast alerts")
    p_al.add_argument("--lang", choices=["zh", "en"], default="zh")
    p_al.add_argument("--refresh", action="store_true", help="Pull fresh live feeds (full simulator mode)")

    p_ask = sub.add_parser("ask", help="Predict how a nation reacts to a specific event")
    p_ask.add_argument("--event", required=True, help="Free-text real or hypothetical event")
    p_ask.add_argument("--iso", default="AUTO", help="AUTO or one of CHN, USA, RUS, DEU, JPN, GBR, IND, SGP")
    p_ask.add_argument("--lang", choices=["zh", "en"], default="zh")
    p_ask.add_argument("--offline", action="store_true", help="Use cached baseline only")
    p_ask.add_argument("--tariff", type=float, default=None, help="Optional tariff shock 0..100")
    p_ask.add_argument("--tech", type=float, default=None, help="Optional tech/sanctions shock 0..100")
    p_ask.add_argument("--geo", type=float, default=None, help="Optional geopolitical/security shock 0..100")
    p_ask.add_argument("--domestic", type=float, default=None, help="Optional domestic macro shock -30..55")
    p_ask.add_argument("--truce", type=float, default=None, help="Optional de-escalation window 0..0.55")
    p_ask.add_argument("--gfc", type=float, default=None, help="Optional rate/FX/oil liquidity pressure -0.25..0.45")
    p_ask.add_argument("--redline", action="store_true", help="Mark core sovereignty/existential red line crossed")

    args = parser.parse_args()
    if args.cmd == "alerts":
        if _FULL_ENGINE_AVAILABLE:
            out = build_simple_alerts_payload(refresh=args.refresh, lang=args.lang)
        else:
            snap, _ = _load_standalone_resources()
            out = snap["alerts_en" if args.lang == "en" else "alerts_zh"]
    else:
        out = _run_ask_full(args) if _FULL_ENGINE_AVAILABLE else _run_ask_standalone(args)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
