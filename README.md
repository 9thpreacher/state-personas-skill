# State Personas Agent Skill (`state-forecast` / `国家推演`)

> **Turn any AI coding/chat agent into a plain-language National Personality Behavioral Forecaster — zero extra API keys required.**
>
> **让任意 AI 助手变身“国家性格行为推演台”的跨平台双语技能包 —— 无需额外配置大模型 API Key，敲一个关键词就能跑。**

---

## English Guide

### What It Does
Compatible with **Antigravity, Claude Code, Codex, and Cursor**, this skill pairs a local deterministic geopolitical/personality engine (8 major nations: `CHN, USA, RUS, DEU, JPN, GBR, IND, SGP`) with your own chat agent's natural-language reasoning:
1. **Trusted-Source Outlook Alerts**: Summarizes live macro, currency, trade-tension, and conflict signals into plain-English **personality-driven action alerts** ("Likely Moves" vs. "Unlikely Moves") and an 8-nation pulse.
2. **Any-Event Behavioral Inquiry**: Understands complex real or hypothetical geopolitical/economic scenarios, runs the local deterministic engine for bounded probabilities and red-line triggers (never hallucinating numbers!), and outputs concrete, jargon-free behavioral predictions.

### Trigger Keywords
Once installed, just type any of these in chat:
- **`state-forecast alerts`** — Recent trusted-source alerts & 8-nation mood/action pulse.
- **`state-forecast <any event>`** — e.g., `state-forecast How does Germany react if the EU replaces EV tariffs with minimum price floors under automaker pressure?`
- **`nation-persona <any event>`** — Alternative English trigger.

### One-Command Installation
```bash
# Antigravity (Global)
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.gemini/config/skills/state-personas

# Claude Code
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.claude/skills/state-personas

# Codex
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.codex/skills/state-personas
```

*(Full simulator, Web UI, 213-month benchmarks & 7–8 nation falsification lab live in [`9thpreacher/state-personas`](https://github.com/9thpreacher/state-personas).)*

---

## 中文指南

### 核心能力
支持 **Antigravity、Claude Code、Codex、Cursor**，直接复用你当前对话框里的大模型，**不需要另外买或配 API Key**：
1. **近期可信信源提醒**：读取最新官方宏观、汇率、贸易与冲突数据，按 8 国性格画像输出大白话的**下一步具体动作提醒（会做什么 / 不会做什么）**。
2. **任意事件行为推演**：用你当前大模型精准理解复杂长句与转折，调用本地确定性 Python 性格引擎算出概率、死穴红线与四维动作（绝不凭空编造概率），再用零黑话的大白话输出该国最可能的应对清单。

### 触发关键词
安装后在聊天里直接敲关键词即可唤醒：
- **`国家推演 近期提醒`** — 查看近期可信信源提醒与 8 国当下脾气/动作倾向。
- **`国家推演 <任意事件>`** — 例如：`国家推演 如果欧盟把对华电动车关税改成最低限价，同时欧洲车企游说柏林，德国和中国会怎么应对？`
- **`国家性格 <任意事件>`** — 备用中文触发词。

### 一键安装命令
```bash
# Antigravity（全局）
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.gemini/config/skills/state-personas

# Claude Code
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.claude/skills/state-personas

# Codex
git clone https://github.com/9thpreacher/state-personas-skill.git ~/.codex/skills/state-personas
```

（完整 Web 控制台、213 月第三方盲测与 7–8 国科学证伪实验室见主仓库：[`9thpreacher/state-personas`](https://github.com/9thpreacher/state-personas)。）
