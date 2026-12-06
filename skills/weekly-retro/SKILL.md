---
name: weekly-retro
description: Use when analyzing weekly developer performance, conducting retrospective, or assessing engineering productivity. Use when user asks "how did I do", "am I performing well", "weekly retro", "performance analysis", or wants improvement insights. Use when velocity/quality trade-offs need evaluation or when benchmarking against team/industry standards.
---

# Weekly Retro

## Overview

Data-driven weekly performance analysis for developers using git history and quality metrics, benchmarked against verifiable sources (DORA, SPACE, DX). **Insights without data is fluff** — always ground analysis in hard numbers.

**Core principle:** Show what happened, why it matters, and what to do next — in that order.

## When to Use

```dot
digraph when_to_use {
    "User asks about performance?" [shape=diamond];
    "Timeframe mentioned?" [shape=diamond];
    "Wants improvement ideas?" [shape=diamond];

    "User asks about performance?" -> "Timeframe mentioned?" [label="yes"];
    "Timeframe mentioned?" -> "Wants improvement ideas?" [label="explicit (week/2 weeks)"];
    "Wants improvement ideas?" -> "Use weekly-retro" [label="yes"];
    "Wants improvement ideas?" -> "Use other analysis" [label="no/raw data request"];
    "Timeframe mentioned?" -> "Clarify timeframe first" [label="vague (lately/recently)"];
    "User asks about performance?" -> "Use other tool" [label="no"];
}
```

**Trigger phrases:**

- "How did I do this week?"
- "Am I performing well?"
- "Weekly retro", "retrospective"
- "Performance analysis"
- "What should I improve?"
- "Am I a top performer?"
- "Analyze my work"

**NOT for:**

- Code quality review (use security-reviewer, convention-reviewer)
- Git blame/history queries (use git log directly)
- Feature planning (use brainstorming, planning skills)
- One-off metrics ("how many commits")

## Core Pattern

**Before (generic fluff — WRONG):**

> "You had a solid week. Focus on testing more next sprint. Consider improving code quality."

**After (data-driven — RIGHT):**

> "Week 32 (Aug 5-11, 2026):
>
> **Performance:** 8 PRs merged (4 PRs/tuần) → #1 on team, 8 PRs above team average (2 PRs/tuần)
> **Quality debt:** Zero test files touched ❌ | 12.5% rework rate (1/8 commits)
> **Benchmark:** 4 PRs/tuần = 133% team avg, 80% industry elite
>
> **Next week:**
>
> 1. Add test coverage to 2+ PRs (critical debt)
> 2. Reduce rework: review before merge
> 3. Target: 5 PRs + test coverage"

## Quick Reference

**Primary Metrics (Required):**

| Metric                  | How to measure                                                                 | What it shows        | Benchmark                              | Source                                                                     |
| ----------------------- | ------------------------------------------------------------------------------ | -------------------- | -------------------------------------- | -------------------------------------------------------------------------- |
| **Throughput**          | `git log --since="$W weeks ago" --author=$A \| grep -o '#[0-9]*' \| wc -l`     | PRs/tuần             | No official threshold; track own trend | Proxy — no world standard. Treat as trend, not grade                       |
| **Rework rate**         | bug/fix commits / total commits                                                | Quality debt         | Elite: <15%, high: 15-25%, low: >25%   | DORA "deployment rework rate" (2024 metric) + classic Accelerate CFR tiers |
| **Test coverage delta** | test files touched via `--name-only`                                           | Test files touched   | Any addition = good, zero = red flag   | Heuristic — no official benchmark                                          |
| **Cycle time**          | PR open → merge days (avg)                                                     | Velocity speed       | Elite: <1 day, high: 1-7 days          | DORA "lead time for changes" (classic Accelerate tiers)                    |
| **Team comparison**     | Per-dev commit count/tuần via `git log --pretty=format:%an \| sort \| uniq -c` | Relative performance | Rank #1-#N                             | Internal benchmark only                                                    |

**AI-Specific Metrics (if detectable):**

| Metric          | How to measure               | What it shows     | Benchmark     | Source                       |
| --------------- | ---------------------------- | ----------------- | ------------- | ---------------------------- |
| **AI adoption** | % PRs with AI-generated code | Tool utilization  | None reliable | No verified public benchmark |
| **AI rework**   | Follow-up edits to AI code   | AI quality impact | None reliable | No verified public benchmark |

**Benchmark honesty:** only DORA metrics carry verified thresholds. Classic Accelerate (2019-2020) tiers — elite/high/medium/low for deployment frequency, lead time, change failure rate (CFR), time-to-restore — are the published numbers. DORA 2024 replaced MTTR with "failed deployment recovery time" and added "deployment rework rate" (5 metrics, no public thresholds). PR throughput and test-coverage thresholds are self-invented; report them as trend, never as grade.

**Quality Indicators (Always show):**

- Test coverage added (yes/no + count)
- Rework commits (count + %)
- Bug fixes vs features
- Code churn (if detectable)

**Context Required (Never skip):**

- Timeframe: "Week X (dates)"
- Team rank: "#1 of 5 devs"
- Industry percentile: "Top 25% performer"
- Comparison to baseline: "↑ 2 PRs vs last week"

## Implementation

### Analysis Script

Portable bash (macOS + Linux, no `bc` dependency). Save as `weekly-retro.sh`, run `./weekly-retro.sh [git-author] [weeks-ago]`:

```bash
#!/bin/bash
# weekly-retro.sh - PR/rework/test metrics for one git author
# Usage: ./weekly-retro.sh [git-author] [weeks-ago]
AUTHOR=${1:-$(git config user.name)}
WEEKS=${2:-1}

# BSD (macOS) vs GNU date
if date -v-1d +%Y >/dev/null 2>&1; then
  SINCE_DATE=$(date -v-${WEEKS}w +%Y-%m-%d)
else
  SINCE_DATE=$(date -d "$WEEKS weeks ago" +%Y-%m-%d)
fi
END_DATE=$(date +%Y-%m-%d)

PR_COUNT=$(git log --since="$WEEKS weeks ago" --author="$AUTHOR" --pretty=format:%s | grep -o '#[0-9]*' | wc -l | tr -d ' ')
TOTAL=$(git log --since="$WEEKS weeks ago" --author="$AUTHOR" --oneline | wc -l | tr -d ' ')
REWORK=$(git log --since="$WEEKS weeks ago" --author="$AUTHOR" --pretty=format:%s | grep -E '\[b\]|\[fix\]|fix:' | wc -l | tr -d ' ')
TEST_FILES=$(git log --since="$WEEKS weeks ago" --author="$AUTHOR" --name-only --pretty=format: | grep '\.test\.' | wc -l | tr -d ' ')
PCT=$(awk -v r="$REWORK" -v t="$TOTAL" 'BEGIN{ if (t>0) printf "%.1f", r*100/t; else print "0" }')

echo "=== Week $(date +%V) ($SINCE_DATE to $END_DATE) ==="
echo "Author: $AUTHOR"
echo "Throughput: $PR_COUNT PRs referenced (~$((PR_COUNT / WEEKS)) PRs/week)"
echo "Rework:    $REWORK/$TOTAL commits (${PCT}%)"
echo "Tests:     $TEST_FILES test files touched"

# Team comparison (manual - add your team)
# git shortlog -sn --since="1 week ago"
```

### Output Template (Table format — insight in one glance)

```markdown
## Week [X] ([Start Date] - [End Date])

| Metric        | Value                  | Benchmark               | Verdict             |
| ------------- | ---------------------- | ----------------------- | ------------------- |
| Throughput    | [X] PRs ([X]/tuần)     | DORA proxy — trend only | [✅/⚠️/❌ + 1 word] |
| Rework rate   | [X]% ([X]/[X] commits) | DORA CFR: <15% elite    | [✅/⚠️/❌ + 1 word] |
| Test coverage | [X] files              | any = good, zero = flag | [✅/❌]             |
| Team rank     | #[X] of [X] devs       | internal                | [✅/⚠️]             |
| Work mix      | [X] feature / [X] bug  | forward progress        | [✅/⚠️]             |

### SPACE Self-Check (human factors — git can't measure these)

| Factor        | 1-5 | Note                                    |
| ------------- | --- | --------------------------------------- |
| Satisfaction  | [ ] | Feel about the work this week?          |
| Communication | [ ] | Reviews given, docs, unblocking others? |
| Efficiency    | [ ] | Deep-focus time vs context switching?   |

### Insight (1-2 lines)

[The single most important takeaway. Numbers already in table — don't repeat them.]

### Improvement Points

1. [Weakness from data] - [why it costs you]
2. [Weakness from data or SPACE] - [why it costs you]

### High-Impact Actions (prioritized by productivity leverage)

1. [Highest-leverage action] - [expected productivity gain]
2. [Second] - [expected gain]
3. [Third / stretch] - [expected gain]

**Score:** [X]/10. [One-line assessment].
```

**Table rules:** Value column = raw numbers only. Verdict column = ✅/⚠️/❌ + single word (elite / monitor / debt). Never put prose in the table. The Insight line is the only place for interpretation.

**SPACE rules:** git measures Performance (quality) and Activity (quantity). Satisfaction, Communication, Efficiency are self-rated 1-5 — fill from user input; if unknown, ask, don't guess.

**High-impact rules:** prioritize by leverage, not by effort. Ask "which ONE change removes the most rework/friction?" Lead with that. Cap at 3 actions — a long list gets ignored. Prefer actions that prevent future work (tests, early review) over actions that add work (more PRs).

### Example Output

```markdown
## Week 32 (Aug 5-11, 2026)

| Metric        | Value             | Benchmark               | Verdict  |
| ------------- | ----------------- | ----------------------- | -------- |
| Throughput    | 8 PRs (4/tuần)    | DORA proxy — trend only | ✅ elite |
| Rework rate   | 12.5% (1/8)       | DORA CFR <15%           | ✅ elite |
| Test coverage | 0 files           | zero = flag             | ❌ debt  |
| Team rank     | #1 of 5           | internal                | ✅ lead  |
| Work mix      | 7 feature / 1 bug | forward progress        | ✅ clean |

### SPACE Self-Check

| Factor        | 1-5 | Note                                    |
| ------------- | --- | --------------------------------------- |
| Satisfaction  | 4   | Shipped flagship feature, felt in flow  |
| Communication | 4   | Unblocked 2 juniors, reviewed 5 PRs     |
| Efficiency    | 3   | 3 context switches/day from async pings |

### Insight

Velocity leads team, but zero tests added all week = accruing risk. Volume without quality check will compound.

### Improvement Points

1. Zero tests while shipping 8 PRs - every untested change is future debugging cost
2. Efficiency 3/5 - context switching is silently eating deep-work time

### High-Impact Actions (prioritized by productivity leverage)

1. Write tests on the next 2 PRs - prevents the rework this sprint keeps producing
2. Batch async communication (2 deep-work blocks/day) - recovers lost focus time
3. Review-before-merge habit - cuts bug-fix commits, the biggest rework driver

**Score:** 7.5/10. Velocity excellent, test coverage zero.
```

## Common Mistakes

| Mistake                          | Why wrong                      | Fix                                                         |
| -------------------------------- | ------------------------------ | ----------------------------------------------------------- |
| Generic advice ("ship faster")   | No data, no context            | Always show numbers first                                   |
| Praise only ("great job!")       | Misses quality debt            | Show trade-offs explicitly                                  |
| Missing benchmarks               | Numbers meaningless            | Compare team + industry                                     |
| No action items                  | Insight without application    | Specific next week steps                                    |
| Vague timeframe ("lately")       | Data not comparable            | Use Week X (dates)                                          |
| Wrong metrics                    | Measures wrong thing           | Use DORA + SPACE + Flow                                     |
| Grading individual vs DORA tiers | DORA benchmarks are TEAM-level | Treat as personal quality signal, not grade                 |
| Equating git activity with value | Commits ≠ impact               | Pair Activity with SPACE factors; never read as leaderboard |
| Long action list                 | Gets ignored                   | Cap 3, order by productivity leverage                       |

## Rationalization Table

| Excuse                                | Reality                                                             |
| ------------------------------------- | ------------------------------------------------------------------- |
| "Quick overview" is enough            | Quick without data = fluff. Git log takes 10 seconds.               |
| "They know their performance"         | No benchmarks = no context. Is 8 PRs good? Show comparison.         |
| "Test coverage not mentioned"         | User asked "am I doing well?" — zero tests = doing poorly. Flag it. |
| "Too detailed for quick retro"        | Detailed is the only value. Surface analysis = zero insight.        |
| "Team comparison creates competition" | Context is mandatory. #1 of 5 is fact, not competition.             |
| "Action items optional"               | Retro without actions = journaling, not improvement.                |

## Red Flags - STOP and Start Over

- Generic phrases without numbers: "solid performance", "good velocity"
- Praise without quality analysis: "killing it", "top performer" (without test debt flag)
- Benchmarks missing: numbers without "vs team avg" or "vs industry"
- No next steps: analysis ends without "Next week:"
- Vague timeframe: "lately", "recently" instead of "Week 32 (Aug 5-11, 2026)"

**All of these mean:** Delete response. Start over with git data + benchmarks + actions.

## Framework Reference

**DORA — Google Accelerate State of DevOps (2024 update, dora.dev):**

5 metrics, grouped throughput + instability:

- Change lead time
- Deployment frequency
- Failed deployment recovery time (replaced MTTR)
- Change fail rate
- Deployment rework rate (new 2024)

Published elite/high/medium/low tiers come from classic Accelerate (2019-2020) reports:
| Metric | Elite | High | Medium | Low |
| ------ | ----- | ---- | ------ | --- |
| Deployment frequency | On-demand (multiple/day) | 1/day – 1/week | 1/week – 1/month | 1/month – 1/6 months |
| Lead time for changes | < 1 day | 1 day – 1 week | 1 week – 1 month | 1 month – 6 months |
| Change failure rate | 0–15% | 16–30% | 31–45% | 46–60% |
| Time to restore service | < 1 hour | < 1 day | < 1 week | > 6 months |

**SPACE Framework (Microsoft Research) — the right lens for an individual dev:**

Created specifically because DORA misses human factors. DORA metrics measure team delivery systems; SPACE captures what an individual dev actually experiences.

| Factor        | What it measures                                 | Source                        |
| ------------- | ------------------------------------------------ | ----------------------------- |
| Satisfaction  | Sense of accomplishment, healthy vs burnt out    | Self-rated 1-5                |
| Performance   | Quality of output (rework, bugs, review quality) | Git proxy + self              |
| Activity      | Quantity: commits, PRs, reviews                  | Git                           |
| Communication | Reviews given, docs, unblocking others           | Self-rated + git review count |
| Efficiency    | Deep-focus time, context switching, flow         | Self-rated                    |

**Rules:**

- DORA tiers are TEAM benchmarks — never grade an individual against them. Treat CFR/rework as personal quality signal only.
- Git measures Activity fully, Performance partially. Satisfaction, Communication, Efficiency MUST come from the dev, not inferred.
- Activity (git) ≠ value. A dev shipping few commits may be doing the highest-value work (design, mentoring, unblocking). Never let the table read like a leaderboard.

**DX Core 4 (DX.ai):**

- Speed, Effectiveness (DXI), Quality, Business Impact

**Flow Metrics (from Flow Framework):**

- Flow efficiency, Cycle time, WIP, Flow load

**AI Impact (DX.ai / LinearB research):**

- AI adoption rate, AI rework %, Code churn. No verified universal thresholds yet — report as trend.

---

**Remember:** Data first, context second, actions third. Skip any = waste everyone's time.
