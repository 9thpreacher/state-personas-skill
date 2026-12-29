---
name: state-personas
description: >-
  Bilingual (ZH/EN) geopolitical and national-behavior forecasting skill powered by the
  State Personas quantitative engine and 8-nation personality profiles (CHN, USA, RUS, DEU,
  JPN, GBR, IND, SGP). Activate whenever the user triggers the keywords "国家推演", "国家性格",
  "state-forecast", or "nation-persona", or asks for trusted-source geopolitical/macro alerts
  or how a major nation will react to a specific real or hypothetical event.
---

# State Personas Forecast Skill (国家性格推演技能)

Use this skill to deliver **plain-language, personality-driven behavioral predictions** backed
by the local deterministic Python simulator and live official macro/conflict/academic data—never
by ungrounded guessing.

## Trigger Keywords

- **Chinese**: `国家推演`, `国家性格` (e.g., `国家推演 近期提醒`, `国家推演 欧盟把对华电动车关税改成最低限价，德国和中国会怎么反应？`)
- **English**: `state-forecast`, `nation-persona` (e.g., `state-forecast alerts`, `state-forecast How does Japan respond if the BOJ hikes 50bp?`)

## Core Operating Rules

1. **Always run the local quantitative engine first** via `./scripts/forecast_cli.py` so every
   probability, 4-axis action score, and red-line trigger is grounded in real data and the
   nation's pre-registered personality card (`00-bible/nation-cards.json`). Never invent numbers.
2. **Match the user's language automatically** (`--lang zh` for Chinese prompts, `--lang en` for
   English prompts).
3. **Zero technical jargon in user-facing replies**: NEVER expose internal acronyms (`TPU`, `EPU`,
   `GPR`, `WUI`, `ESI`, `O_eff`, `N_eff`, `FRED`, `GDELT`, `Brier`, `AUC`, `ISTJ`, `ENTP`)
   unless the user explicitly asks for backend econometric metrics. Translate everything into
   concrete personality nicknames and plain-language actions.
4. **Stay scientifically honest**: Frame predictions as behavioral probabilities and directional
   tendencies, clearly noting uncertainty when a question touches opaque internal politics.

## Workflow

### Mode A: Recent Trusted-Source Forecast Alerts (近期形势提醒)

When the user asks for recent alerts / 近期提醒 / 全球脉搏, run this skill's bundled CLI script `./scripts/forecast_cli.py`:

```bash
python3 <skill-dir>/scripts/forecast_cli.py alerts --lang en
# Use --lang zh for Chinese, and add --refresh only when inside the full state-personas repo and asked for fresh feeds.
```

Present the JSON output cleanly following [output-templates.md](./references/output-templates.md):
- Top 4 active outlook alerts with **Personality Lens**, **Likely Moves**, **Unlikely Moves**, and
  honest historical track-record note.
- Compact 8-nation current mood & action-tendency summary.

### Mode B: Event Inquiry & Behavioral Prediction (任意事件推演)

When the user asks how a nation will react to a specific real or hypothetical event:

1. **Analyze complex phrasing first (your LLM advantage!)**: If the user's event has nuanced
   conditions, irony, or multi-step clauses that simple keyword rules might misread, estimate
   bounded shock overrides (`--iso`, `--tariff`, `--tech`, `--geo`, `--domestic`, `--truce`,
   `--gfc`, `--redline`) and pass them along with `--event`:

```bash
# Simple direct query (auto-detects country & shocks):
python3 <skill-dir>/scripts/forecast_cli.py ask \
  --event "<user event>" \
  --iso AUTO \
  --lang en

# Nuanced query with explicit shock quantification (recommended for complex multi-clause events):
python3 <skill-dir>/scripts/forecast_cli.py ask \
  --event "<user event>" \
  --iso DEU \
  --tariff 35 --domestic 15 --truce 0.15 \
  --lang en
```

2. **Verify the returned JSON** (`nation_profile`, `baseline_prediction`, `post_event_prediction`,
   `plain_judgment`, `forward_8q_cascade`).
3. **Write a crisp, scenario-specific plain-language brief** anchored strictly to those computed
   numbers, using the exact structure in [output-templates.md](./references/output-templates.md):
   - **One-line Headline Verdict + Hardline Probability Shift** (before -> after)
   - **Which Psychological Nerve Was Hit** (and whether a core red line was crossed)
   - **Most Likely Moves vs. Unlikely Moves** (tailored directly to the user's exact scenario)
   - **Why This Personality Reacts This Way + 2–4 Quarter Turning Point**

## Validation

Confirm the skill CLI works end-to-end before answering:
- `python3 <skill-dir>/scripts/forecast_cli.py alerts --lang en` returns valid JSON with 4 alerts and 8 nations.
- `python3 <skill-dir>/scripts/forecast_cli.py ask --event "US imposes 80% tariff and AI chip ban" --iso CHN --lang en` returns valid JSON with `plain_judgment` and `post_event_prediction`.
