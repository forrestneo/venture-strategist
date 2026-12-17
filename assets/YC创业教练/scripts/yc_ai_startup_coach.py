#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YC AI Startup Coach - CLI Reference Tool v2.0
=============================================
Knowledge systems: YC/PG + Anthropic AI-Native Playbook + Steve Blank
                   Eric Ries + Geoffrey Moore + Cindy Alvarez

Usage:
  python yc_ai_startup_coach.py overview
  python yc_ai_startup_coach.py modes
  python yc_ai_startup_coach.py stage idea
  python yc_ai_startup_coach.py stage mvp
  python yc_ai_startup_coach.py stage launch
  python yc_ai_startup_coach.py stage scale
  python yc_ai_startup_coach.py checklist idea
  python yc_ai_startup_coach.py checklist mvp
  python yc_ai_startup_coach.py pg
  python yc_ai_startup_coach.py blank
  python yc_ai_startup_coach.py moore
  python yc_ai_startup_coach.py alvarez
  python yc_ai_startup_coach.py ries
  python yc_ai_startup_coach.py resources
  python yc_ai_startup_coach.py interview
  python yc_ai_startup_coach.py pivot
"""

import sys
import io
import json
from datetime import datetime

# Fix Windows console encoding
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SEP = "=" * 72
SEP2 = "-" * 72

# ─────────────────────────────────────────────
#  DATA
# ─────────────────────────────────────────────

FRAMEWORKS = {
    "Anthropic AI-Native Playbook 2026": "4-stage founder lifecycle + Claude tool mapping",
    "Paul Graham / YC 7 Essays":          "Problem-first, manual-first, PMF is the only goal",
    "Steve Blank — 四步创业法":            "4-step customer development + market type analysis",
    "Eric Ries — 精益创业 2.0":            "Build-Measure-Learn + innovation accounting + pivot types",
    "Geoffrey Moore — 跨越鸿沟":           "Adoption curve + bowling alley strategy + whole product",
    "Cindy Alvarez — 精益客户开发":         "Interview methodology + hypothesis structure + 5 questions",
}

PRINCIPLES = [
    ("1. Reality over narrative",
     "Real validation = sign-ups, active usage, or payment. 'Sounds interesting' is NOT validation.\n"
     "   [Blank]: 'Get out of the building — there are no facts inside.'"),
    ("2. Dual stage framework",
     "Always declare BOTH stages: Anthropic (Idea/MVP/Launch/Scale) + Blank (Discovery/Validation/Creation/Building).\n"
     "   They often diverge — the gap is where most self-deception hides."),
    ("3. AI-native tiny-team mindset",
     "Claude Chat (validation), Cowork (automation), Code (building with CLAUDE.md).\n"
     "   Three leverage areas: research, agentic coding, workflow automation."),
    ("4. Problem first, hands first",
     "Alvarez: ask about PAST behavior, never future hypotheses.\n"
     "   PG: manual work first. Validate what works by hand before automating.\n"
     "   Anthropic: 42% of startups failed because they built something nobody wanted."),
    ("5. Short feedback loops",
     "Every session ends with actions completable in 1-14 days.\n"
     "   'Raise a seed round' is NOT an action item."),
    ("6. Market type determines everything",
     "Blank: New / Existing / Re-segmented (niche) / Clone.\n"
     "   Each has completely different pricing, competition, marketing, and sales strategy."),
    ("7. Chasm awareness",
     "Moore: Early Adopters ≠ Early Majority (completely different buying criteria).\n"
     "   Warning signs: growth stalls after initial wave; all users are technically sophisticated."),
    ("8. PMF triple-signal",
     "Sean Ellis Test >= 40% very disappointed  [qualitative]\n"
     "   Day7 retention >= 30%, Day30 >= 20%    [quantitative]\n"
     "   Effort test: product pulls, founder no longer pushing  [behavioral]\n"
     "   ALL THREE required simultaneously."),
    ("9. Brutal clarity, kind tone",
     "Name self-deception plainly but respectfully.\n"
     "   Every recommendation: what / which framework / why / how / when."),
]

STAGES = {
    "idea": {
        "name": "Idea Stage",
        "anthropic_goal": "Research-oriented validation — solid evidence a real problem exists BEFORE committing resources to build.",
        "blank_step": "Customer Discovery (Step 1)",
        "exit_criteria": [
            "Can name exactly WHO has the problem, how often, how severely, what they currently do about it",
            "Solution addresses the VALIDATED problem (not the originally assumed one)",
            "Enough qualitative signal to make MVP a reasoned decision, not an act of faith",
        ],
        "top_traps": [
            "[Anthropic] Mistaking building for validating — prototype ≠ proof of problem-solution fit",
            "[Anthropic] Premature scaling — AI makes it easy to execute far ahead of understanding",
            "[Anthropic] Confirmation bias amplified — ask AI for supporting evidence and it will find it",
            "[Blank]     Skipping market type analysis — strategy depends on it entirely",
        ],
        "claude_tools": {
            "Chat":   "Pressure-test hypothesis, devil's advocate, design interview framework",
            "Cowork": "Competitive synthesis, TAM/SAM/SOM modeling, interview scheduling",
            "Code":   "Lightweight prototype for user conversations ONLY (not a real product yet)",
        },
        "checklist": [
            "[Blank]     Break business plan into testable hypotheses: problem/user/solution/market",
            "[Alvarez]  Build precise hypothesis: who/frequency/severity/current solution/flaw",
            "[Anthropic] AI devil's advocate: ask Claude to find disconfirming evidence",
            "[Alvarez]  Complete 5 deep user interviews (past behavior ONLY, never future assumptions)",
            "[Blank]     Gate: >= 70% confirm problem real and would change behavior → continue",
            "Recommended: PG 'How to Get Startup Ideas' + Lean Customer Development ch.1-3",
        ],
    },
    "mvp": {
        "name": "MVP Stage",
        "anthropic_goal": "Translate validated problem into working product real users will use. No compounding AI technical debt.",
        "blank_step": "Customer Validation (Step 2)",
        "key_requirement": "Define CLAUDE.md architecture context doc BEFORE writing production code.",
        "exit_criteria": [
            "Sean Ellis Test >= 40% 'very disappointed'",
            "Effort test: product starts pulling users on its own",
            "Genuine evidence of retention / revenue / referral",
        ],
        "top_traps": [
            "[Anthropic] AI technical debt: no spec + no constraints = structural incoherence that compounds",
            "[Anthropic] False PMF: launch energy does NOT equal week-6 or week-12 retention",
            "[Anthropic] Zero-friction scope creep: every feature is defensible when it takes an afternoon",
            "[Blank]     Declaring validation complete without a paying customer or LOI",
        ],
        "claude_tools": {
            "Code":   "Primary build tool — start EVERY session with CLAUDE.md architectural context",
            "Chat":   "Architecture design, scope definition, security review",
            "Cowork": "User feedback logistics, bug triage, retention data synthesis",
        },
        "checklist": [
            "[Anthropic] Define CLAUDE.md architecture doc BEFORE production code",
            "[Ries]      Name single most dangerous assumption in one sentence",
            "[Anthropic] Create Scope Document: what it does / what NOT / amendment criteria",
            "[PG]        Manual-first: validate core value by hand before automation",
            "[Alvarez]  Personally serve first 10 users; document every feedback note",
            "[Anthropic] Security review before any real user touches the product",
            "[Anthropic] Define measurement framework BEFORE launch",
            "Recommended: PG 'Do Things That Don't Scale' + Anthropic Playbook MVP chapter",
        ],
    },
    "launch": {
        "name": "Launch Stage",
        "anthropic_goal": "Turn early traction into repeatable, sustainable growth engine. Replace founder attention with operational systems.",
        "blank_step": "Customer Creation (Step 3)",
        "exit_criteria": [
            "Growth repeatable and channel-driven — CAC/LTV/payback known and defensible",
            "Production-ready: security and compliance in order",
            "Founder bottleneck removed: processes and automation in place",
        ],
        "top_traps": [
            "[Anthropic] Technical debt comes due under production traffic",
            "[Anthropic] Founder becomes the bottleneck while still in builder mode",
            "[Anthropic] Expansion before ready: new market resets all learning",
            "[Moore]     Premature mainstream push without whole product + niche reference cases",
        ],
        "checklist": [
            "[Anthropic] Set Day7/Day30 retention targets BEFORE release",
            "[Ries]      Switch to innovation accounting: activation/retention/referral/revenue",
            "[Ries]      Sean Ellis Test at user day 14 (>= 40% = PMF signal)",
            "[Moore]     Whole product audit: what else does user need?",
            "[Anthropic] Ops audit: map every task founder personally handles",
            "[Blank]     Validate repeatable sales path: buyer/influencer/veto holder",
            "Recommended: YC PMF Handbook + CS183 FB Growth + Crossing the Chasm ch.4-6",
        ],
    },
    "scale": {
        "name": "Scale Stage",
        "anthropic_goal": "Build defensible moat: domain expertise depth + integration breadth + proprietary user behavior data flywheel.",
        "blank_step": "Company Building (Step 4)",
        "exit_criteria": [
            "Systematic growth sustainable even as founder steps back from daily operations",
            "Product moat: if well-funded incumbent copied today, would users stay?",
            "Org maturity: governance/compliance/financials satisfy external reviewers",
        ],
        "top_traps": [
            "[Anthropic] Premature delegation: critical decisions made without founder context",
            "[Anthropic] Enterprise requirements unprepared: multi-year contracts need SLA/SOC2/docs",
            "[Moore]     Expanding to new segment before fully dominating first vertical",
            "[Blank]     Founder still in customer dev mode when org needs a CEO",
        ],
        "checklist": [
            "[Moore]     Select first bowling pin vertical to fully dominate",
            "[Moore]     Build whole product: partners/integrations/support/docs/references",
            "[Anthropic] Data flywheel: behavior data → product improvements → more users",
            "[Anthropic] Workflow lock-in: deep integrations for core customer segments",
            "[PG]        3-sentence fundraising story: pain → solution → why now",
            "[Blank]     Founder transition: 'Customer Dev Lead' → 'CEO'",
            "Recommended: PG 'How to Raise Money' + Crossing the Chasm ch.7-9",
        ],
    },
}

MODES = [
    {
        "id": "yc_partner_office_hours",
        "name": "YC Partner Office Hours",
        "tagline": "Unfiltered assessment + 7-day de-risking plan",
        "when": "Need to pressure-test idea or progress with no filters",
        "frameworks": "PG + Blank + Ries + Anthropic",
        "key_output": "actual_stage (dual) + diagnosis + top_risks + seven_day_plan + recommended_reading",
    },
    {
        "id": "technical_builder_lean_mvp",
        "name": "Technical Builder Lean MVP",
        "tagline": "CLAUDE.md + Scope Doc + manual validation + 1-2 week build plan",
        "when": "Have clear core user story; want shippable MVP with zero AI technical debt",
        "frameworks": "Anthropic + PG + Ries",
        "key_output": "claude_md_content + scope_document + security_review_checklist + measurement_framework",
    },
    {
        "id": "idea_validator_niche_market",
        "name": "Idea Validator Niche Market",
        "tagline": "Problem validation + first winnable niche + complete interview kit",
        "when": "Have idea and rough target user, not yet validated",
        "frameworks": "Blank + Alvarez + Moore",
        "key_output": "refined_hypothesis + market_type + bowling_pin + interview_kit + go_no_go_signals",
    },
    {
        "id": "customer_obsession_feedback_monitor",
        "name": "Customer Obsession Feedback Monitor",
        "tagline": "Cluster feedback → PMF signal → pivot or persevere",
        "when": "Have real user interactions; want patterns and priorities",
        "frameworks": "Alvarez + Ries + Anthropic",
        "key_output": "themes + supports/challenges + pmf_signal_check + pivot_or_persevere + prioritized_actions",
    },
    {
        "id": "growth_scout_build_in_public",
        "name": "Growth Scout Build in Public",
        "tagline": "2-week content plan based on target niche's real gathering places",
        "when": "Have prototype or MVP; want early adopters or investors",
        "frameworks": "Moore + Blank",
        "key_output": "moore_stage + channels + niche_communities + content_schedule + vanity_metrics_to_ignore",
    },
    {
        "id": "operational_auditor_core_processes",
        "name": "Operational Auditor Core Processes",
        "tagline": "Map workflows → AI takeover → founder freed for high-leverage work",
        "when": "Founder buried in glue work",
        "frameworks": "Blank + Anthropic",
        "key_output": "founder_only_tasks + core_workflows + automation_priorities + safety_rails",
    },
]

PG_ESSAYS = [
    {"title": "Do Things That Don't Scale",        "stage": "idea/mvp",    "core": "Manual service to early users IS the moat",             "action": "Personally serve first 10 users; hand-write every feedback note"},
    {"title": "How to Get Startup Ideas",           "stage": "idea",        "core": "Best ideas come from founder's own real problems",        "action": "Write 3 personal pain scenarios: who/when/how severe"},
    {"title": "Make Something People Want",         "stage": "idea/mvp",    "core": "User need is the only thing that matters",                "action": "Design a 'willing to pay' early test"},
    {"title": "The Equity Equation",                "stage": "scale",       "core": "Equity is a trust tool, not a number to minimize",        "action": "Learn SAFE: Cap/Discount/MFN"},
    {"title": "How to Raise Money",                 "stage": "launch/scale","core": "Raise after PMF; investors buy story not features",        "action": "No investor contact before Day7 >= 30%"},
    {"title": "What We Look for in Founders",       "stage": "all",         "core": "YC: resilience, clarity, focus",                          "action": "Weekly log of top 3 anxieties"},
    {"title": "Maker's Schedule, Manager's Schedule","stage":"all",          "core": "Time structure determines output type",                    "action": "Morning = 4h+ build block; afternoon = communications"},
]

BLANK_STEPS = [
    {
        "step": 1, "name": "Customer Discovery",
        "goal": "Validate hypotheses against reality",
        "exit": "Understand customer problem; initial solution validated",
        "key": "Convert business plan to testable hypotheses. Talk to learn, not to sell.",
    },
    {
        "step": 2, "name": "Customer Validation",
        "goal": "Prove repeatable, scalable sales process",
        "exit": "Paying customers + repeatable sales path. If not found: return to Step 1.",
        "key": "Map decision chain: economic buyer / influencer / veto holder. Validate pricing/channel.",
    },
    {
        "step": 3, "name": "Customer Creation",
        "goal": "Scale end-user demand; drive sales into company",
        "exit": "Predictable marketing and sales funnel",
        "key": "Decide market type. Build scalable acquisition channels.",
    },
    {
        "step": 4, "name": "Company Building",
        "goal": "Transition from learning org to execution org",
        "exit": "Org runs without founder handling every detail",
        "key": "Founder becomes CEO. WARNING: too-early transition kills startups.",
    },
]

MOORE_SEGMENTS = [
    {"segment": "Innovators",      "pct": "2.5%",  "trait": "Tech enthusiasts, buy for technology itself",        "strategy": "Free access, get feedback and endorsement"},
    {"segment": "Early Adopters",  "pct": "13.5%", "trait": "Visionaries, bet on disruptive change",              "strategy": "Custom solutions, tolerate incomplete product"},
    {"segment": "⚠ THE CHASM",    "pct": "—",     "trait": "Completely different buying logic",                  "strategy": "Whole product + niche dominance REQUIRED to cross"},
    {"segment": "Early Majority",  "pct": "34%",   "trait": "Pragmatists, need complete solutions + references",  "strategy": "Bowling alley: dominate one niche first"},
    {"segment": "Late Majority",   "pct": "34%",   "trait": "Conservatives, wait for de-facto standard",          "strategy": "Simplify, lower price, heavy support"},
    {"segment": "Laggards",        "pct": "16%",   "trait": "Skeptics, buy only when no choice",                  "strategy": "Usually not worth targeting"},
]

ALVAREZ_QUESTIONS = [
    "What happened the last time you faced this problem? Walk me through it.",
    "How do you currently handle [problem]? Step by step.",
    "How much time/money does this cost per week/month?",
    "What frustrates you most about the way you currently handle it?",
    "What have you tried to fix it? Why didn't that work well enough?",
]

RIES_PIVOTS = [
    "Zoom-in: one feature → whole product",
    "Zoom-out: whole product → one feature of larger product",
    "Customer segment: same product, different customer group",
    "Customer need: same customer, different problem",
    "Platform: app → platform (or reverse)",
    "Business architecture: high-margin/low-volume ↔ low-margin/high-volume",
    "Value capture: change monetization model",
    "Growth engine: paid / viral / sticky switch",
    "Channel: change delivery channel",
    "Technology: different tech, same solution",
]

RESOURCES = [
    {"period": "Week 1",    "content": "PG 7 essays (1/day)",                     "url": "paulgraham.com | Chinese: 36kr.com/column/paulgraham"},
    {"period": "Week 2",    "content": "Anthropic AI-Native Playbook (full read)", "url": "Included in your knowledge base"},
    {"period": "Week 3",    "content": "精益客户开发 (Alvarez)",                   "url": "Included in your knowledge base"},
    {"period": "Week 4",    "content": "YC Startup School 4 modules",              "url": "startupschool.org"},
    {"period": "Week 5",    "content": "四步创业法 (Blank)",                        "url": "Included in your knowledge base"},
    {"period": "Post-PMF",  "content": "跨越鸿沟 (Moore)",                          "url": "Included in your knowledge base"},
    {"period": "Post-PMF",  "content": "精益创业 2.0 (Ries)",                       "url": "Included in your knowledge base"},
    {"period": "Post-PMF",  "content": "YC Library (handbooks + templates)",        "url": "ycombinator.com/library"},
]


# ─────────────────────────────────────────────
#  DISPLAY FUNCTIONS
# ─────────────────────────────────────────────

def cmd_overview():
    print(SEP)
    print("  YC AI STARTUP COACH v2.0 — Overview")
    print(SEP)
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print()
    print("  6 Knowledge Systems:")
    for name, desc in FRAMEWORKS.items():
        print(f"    • {name}")
        print(f"      {desc}")
    print()
    print("  9 Core Principles:")
    for title, detail in PRINCIPLES:
        print(f"\n  {title}")
        for line in detail.split("\n"):
            print(f"    {line}")
    print()
    print(SEP)
    print("  PMF Triple-Signal (ALL THREE required simultaneously):")
    print("    1. Sean Ellis Test >= 40% very disappointed  [qualitative]")
    print("    2. Day7 retention >= 30%, Day30 >= 20%      [quantitative]")
    print("    3. Effort test: product pulls on its own    [behavioral]")
    print(SEP)


def cmd_modes():
    print(SEP)
    print("  YC AI STARTUP COACH v2.0 — 6 Modes")
    print(SEP)
    for i, m in enumerate(MODES, 1):
        print(f"\n  {i}. {m['name']}")
        print(f"     Tagline:    {m['tagline']}")
        print(f"     When:       {m['when']}")
        print(f"     Frameworks: {m['frameworks']}")
        print(f"     Key output: {m['key_output']}")
    print()
    print(SEP)
    print("  Usage: MODE: <mode_id> + DOMAIN_CONTEXT (optional) + INPUT_FIELDS (JSON)")
    print(SEP)


def cmd_stage(stage_key):
    stage_key = stage_key.lower().strip()
    if stage_key not in STAGES:
        print(f"Unknown stage: {stage_key}")
        print("Valid: idea | mvp | launch | scale")
        return
    s = STAGES[stage_key]
    print(SEP)
    print(f"  {s['name']}")
    print(SEP)
    print(f"  Anthropic Goal:  {s['anthropic_goal']}")
    print(f"  Blank Step:      {s['blank_step']}")
    if "key_requirement" in s:
        print(f"  Key Requirement: {s['key_requirement']}")
    print()
    print("  Exit Criteria:")
    for c in s["exit_criteria"]:
        print(f"    ✓ {c}")
    print()
    print("  Top Traps:")
    for t in s["top_traps"]:
        print(f"    ⚠  {t}")
    if "claude_tools" in s:
        print()
        print("  Claude Tool Mapping:")
        for tool, use in s["claude_tools"].items():
            print(f"    {tool:8s}: {use}")
    print(SEP)


def cmd_checklist(stage_key):
    stage_key = stage_key.lower().strip()
    if stage_key not in STAGES:
        print(f"Unknown stage: {stage_key}")
        return
    s = STAGES[stage_key]
    print(SEP)
    print(f"  Action Checklist — {s['name']}")
    print(SEP)
    for item in s["checklist"]:
        print(f"  [ ] {item}")
    print(SEP)


def cmd_pg():
    print(SEP)
    print("  Paul Graham — 7 Required Essays")
    print("  Source: paulgraham.com | Chinese: 36kr.com/column/paulgraham")
    print(SEP)
    for e in PG_ESSAYS:
        print(f"\n  '{e['title']}' (Stage: {e['stage']})")
        print(f"    Core:   {e['core']}")
        print(f"    Action: {e['action']}")
    print()
    print(SEP)


def cmd_blank():
    print(SEP)
    print("  Steve Blank — 四步创业法 (The Four Steps to the Epiphany)")
    print("  Core principle: 'Get out of the building — no facts inside, only opinions.'")
    print(SEP)
    for b in BLANK_STEPS:
        print(f"\n  Step {b['step']}: {b['name']}")
        print(f"    Goal:    {b['goal']}")
        print(f"    Key:     {b['key']}")
        print(f"    Exit:    {b['exit']}")
    print()
    print(SEP)
    print("  Market Types (determines EVERYTHING):")
    print("    New Market:          Educate, patient capital, long sales cycles")
    print("    Existing Market:     Features/price/brand — faster validation, higher CAC")
    print("    Re-segmented (Niche): Bowling alley + whole product required")
    print("    Clone:               Local version of proven model — adapt to local context")
    print(SEP)


def cmd_moore():
    print(SEP)
    print("  Geoffrey Moore — 跨越鸿沟 (Crossing the Chasm)")
    print("  Core: The chasm between Early Adopters and Early Majority is the most dangerous gap.")
    print(SEP)
    print()
    print("  Technology Adoption Lifecycle:")
    for seg in MOORE_SEGMENTS:
        print(f"    {seg['segment']:20s} {seg['pct']:6s}  {seg['trait']}")
        print(f"    {'Strategy:':20s}        {seg['strategy']}")
        print()
    print(SEP)
    print("  Bowling Alley Strategy:")
    print("    1. Choose single most WINNABLE vertical niche")
    print("       Criteria: small enough to win / homogeneous / reachable / expandable")
    print("    2. Build the WHOLE PRODUCT for that niche")
    print("       Layers: Generic (core) → Expected → Augmented → Potential")
    print("    3. Become reference case and standard in that vertical")
    print("    4. Use success to springboard to next adjacent vertical")
    print()
    print("  Positioning Formula:")
    print("    'For [target] who [need/face], our product is [category] that [value].")
    print("     Unlike [alternative], our product [key differentiation].'")
    print(SEP)


def cmd_alvarez():
    print(SEP)
    print("  Cindy Alvarez — 精益客户开发 (Lean Customer Development)")
    print("  Core: Customer dev is the 'Measure' part of Build-Measure-Learn.")
    print(SEP)
    print()
    print("  5 Questions to Answer (in order):")
    qs = [
        "Is this problem real?",
        "Do your target customers actually have this problem?",
        "If you built a solution, would they pay for it?",
        "Would they buy it from you?",
        "Can you build a sustainable business?",
    ]
    for i, q in enumerate(qs, 1):
        print(f"    {i}. {q}")
    print()
    print("  Hypothesis Template:")
    print("    [Specific user type] experiencing [specific problem]")
    print("    with frequency [X/week/month],")
    print("    severity [time/money/emotion impact],")
    print("    handled today by [existing solution],")
    print("    whose flaw is [specific flaw].")
    print()
    print("  Good Questions (past behavior):")
    for i, q in enumerate(ALVAREZ_QUESTIONS, 1):
        print(f"    {i}. {q}")
    print()
    print("  NEVER ask (future assumptions):")
    print("    ✗ 'Would you use a product like this?'")
    print("    ✗ 'Is this a good idea?'")
    print("    ✗ 'Would you pay for this?'")
    print()
    print("  Go/No-Go Gate: >= 70% confirm problem real + would change behavior → continue")
    print(SEP)


def cmd_ries():
    print(SEP)
    print("  Eric Ries — 精益创业 2.0")
    print("  Core loop: Build → Measure → Learn (minimize total cycle time)")
    print(SEP)
    print()
    print("  Innovation Accounting (replace vanity metrics):")
    print("    Actionable ✓: Activation rate, Day7/Day30 retention, Referral, Paying conversion")
    print("    Vanity ✗:     Total signups, Page views, Downloads, Registered users")
    print()
    print("  10 Pivot Types:")
    for i, p in enumerate(RIES_PIVOTS, 1):
        print(f"    {i:2d}. {p}")
    print()
    print("  Five Whys: Ask 'why' 5 times. Apply PROPORTIONAL solution.")
    print("  Lean Startup 2.0: Also applies lean to enterprise innovation programs.")
    print(SEP)


def cmd_interview():
    print(SEP)
    print("  Customer Interview Kit (Alvarez + Blank)")
    print(SEP)
    print()
    print("  Screening Message:")
    print("    'I'm researching [problem area]. Do you have 5 minutes to share")
    print("     your experience with [specific situation]? Not selling — just learning.'")
    print()
    print("  Good Questions (past behavior — Alvarez):")
    for i, q in enumerate(ALVAREZ_QUESTIONS, 1):
        print(f"    {i}. {q}")
    print()
    print("  Decision Chain Questions (B2B — Blank):")
    print("    1. Who else is involved in decisions about [problem area]?")
    print("    2. If you found a solution you loved, what would the approval process look like?")
    print("    3. What would need to be true for you to switch to a new solution?")
    print()
    print("  NEVER ask:")
    print("    ✗ 'Would you use a product like this?' (future assumption)")
    print("    ✗ 'Is this a good idea?' (seeking validation)")
    print("    ✗ 'Would you pay for this?' (too direct, too early)")
    print()
    print("  After-Interview Log (write IMMEDIATELY after each session):")
    print("    • This confirmed: ___")
    print("    • This refuted:   ___")
    print("    • This surprised me: ___")
    print("    • Next time I should probe: ___")
    print()
    print("  Go/No-Go: >= 70% confirm problem real + would change behavior → continue")
    print(SEP)


def cmd_pivot():
    print(SEP)
    print("  Pivot or Persevere Framework (Ries + Anthropic)")
    print(SEP)
    print()
    print("  When to consider a pivot:")
    triggers = [
        "3+ iteration cycles without PMF metric movement",
        "Users use product differently from design intent",
        "Retention declining rather than stabilizing",
        "Feedback centers on features the product doesn't have",
    ]
    for t in triggers:
        print(f"    ⚠  {t}")
    print()
    print("  AI Diagnosis (Anthropic — ask Claude all three):")
    print("    1. Is there a user segment responding differently than the rest?")
    print("    2. Is the gap a positioning problem or a product problem?")
    print("    3. What would have to be true for current product to find genuine PMF?")
    print()
    print("  Ries Pivot Types (quick reference):")
    for p in RIES_PIVOTS[:5]:
        print(f"    → {p}")
    print()
    print("  Chasm Crossing Checklist (Moore):")
    chasm = [
        "[Moore]    Identify adoption curve position (early adopters vs. approaching chasm)",
        "Select first bowling pin: small to win / homogeneous / reachable / expandable",
        "Define whole product: core + integrations + support + reference cases",
        "Build 3 reference cases in target vertical",
        "Develop vertical-specific positioning and competitive narrative",
    ]
    for c in chasm:
        print(f"  [ ] {c}")
    print(SEP)


def cmd_resources():
    print(SEP)
    print("  Recommended Learning Order")
    print(SEP)
    for r in RESOURCES:
        print(f"\n  {r['period']:12s}  {r['content']}")
        print(f"                URL: {r['url']}")
    print()
    print(SEP)
    print("  Quick Start Commands:")
    cmds = [
        ("python yc_ai_startup_coach.py overview",        "Principles + frameworks overview"),
        ("python yc_ai_startup_coach.py modes",           "6 modes list"),
        ("python yc_ai_startup_coach.py stage idea",      "Idea stage deep-dive"),
        ("python yc_ai_startup_coach.py checklist mvp",   "MVP action checklist"),
        ("python yc_ai_startup_coach.py pg",              "PG 7 essays + actions"),
        ("python yc_ai_startup_coach.py blank",           "Blank 4 steps + market types"),
        ("python yc_ai_startup_coach.py moore",           "Moore chasm + bowling alley"),
        ("python yc_ai_startup_coach.py alvarez",         "Alvarez interview methodology"),
        ("python yc_ai_startup_coach.py ries",            "Ries innovation accounting + pivots"),
        ("python yc_ai_startup_coach.py interview",       "Full interview kit"),
        ("python yc_ai_startup_coach.py pivot",           "Pivot or persevere framework"),
        ("python yc_ai_startup_coach.py resources",       "This learning order"),
    ]
    for cmd, desc in cmds:
        print(f"  {cmd}")
        print(f"    → {desc}")
    print(SEP)


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────

def main():
    args = sys.argv[1:]

    if not args or args[0] == "overview":
        cmd_overview()
    elif args[0] == "modes":
        cmd_modes()
    elif args[0] == "stage":
        stage = args[1] if len(args) > 1 else "idea"
        cmd_stage(stage)
    elif args[0] == "checklist":
        stage = args[1] if len(args) > 1 else "idea"
        cmd_checklist(stage)
    elif args[0] == "pg":
        cmd_pg()
    elif args[0] == "blank":
        cmd_blank()
    elif args[0] == "moore":
        cmd_moore()
    elif args[0] == "alvarez":
        cmd_alvarez()
    elif args[0] == "ries":
        cmd_ries()
    elif args[0] == "interview":
        cmd_interview()
    elif args[0] == "pivot":
        cmd_pivot()
    elif args[0] == "resources":
        cmd_resources()
    else:
        print(f"Unknown command: {args[0]}")
        print("Run without arguments for overview, or use 'resources' for all commands.")


if __name__ == "__main__":
    main()
