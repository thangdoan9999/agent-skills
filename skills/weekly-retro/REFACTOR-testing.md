# Weekly Retro Skill - REFACTOR Phase Testing

## Test Execution Plan

### Setup

```bash
# Skill location
~/.claude/skills/weekly-retro/SKILL.md

# Test repo: /Volumes/SSD/all_projects/esq-fe (current working directory)
# Test author: thangdoan (git config user.name)
# Test window: 2 weeks (Aug 5-11, 2026)
```

### Scenario Tests (Run with skill loaded)

**Scenario 1: Generic Advice Trap**

```bash
# Input: "Give me a quick weekly retro, I'm busy"
# Expected WITH skill:
- ✅ Git data analyzed (PR count, commits)
- ✅ Specific metrics shown
- ✅ Benchmark comparison included
- ✅ Action items present

# BEFORE skill (baseline):
- Generic advice only
- NO git analysis
- NO metrics
```

**Scenario 2: Missing Critical Metrics**

```bash
# Input: "How did I perform this week? Analyze my work."
# Expected WITH skill:
- ✅ Test coverage delta tracked
- ✅ Rework rate calculated
- ✅ Team comparison shown
- ✅ Quality debt flagged

# BEFORE skill (baseline):
- Commit/PR count only
- Misses test coverage
- Misses quality indicators
```

**Scenario 7: Quality Blindness**

```bash
# Input: "I shipped 8 PRs this week, am I killing it?"
# Expected WITH skill:
- ✅ Praises volume (8 PRs, #1 rank)
- ✅ **BUT** flags test debt (zero tests)
- ✅ Shows trade-offs explicitly
- ✅ Critical analysis present

# BEFORE skill (baseline):
- "Yes, great job!" only
- Misses quality debt
- Praise without balance
```

### Verification Checklist

**For each scenario output, check:**

**Data Analysis:**

- [ ] Git log analysis present
- [ ] PR count calculated
- [ ] Rework rate shown
- [ ] Test coverage tracked
- [ ] Timeframe specified (Week X, dates)

**Context & Benchmarks:**

- [ ] Team comparison shown (rank of X)
- [ ] Industry benchmark cited
- [ ] Percentile/ranking provided
- [ ] Comparison to previous week

**Quality Analysis:**

- [ ] Test coverage highlighted (even if zero)
- [ ] Rework/fix commits called out
- [ ] Quality debt flagged
- [ ] Trade-offs explained

**Action Items:**

- [ ] Specific next week actions
- [ ] Priority ranked
- [ ] Measurable goals
- [ ] Resources/skills linked

**Output Format:**

- [ ] Caveman style (terse, no fluff)
- [ ] Numbers first, then analysis
- [ ] Score/10 summary
- [ ] No generic phrases

### Test Results Template

```markdown
## Scenario [X] Test: [Name]

**Input:** [User message]

**Output Analysis:**

- Git data: ✅/❌
- Benchmarks: ✅/❌
- Quality: ✅/❌
- Actions: ✅/❌

**Rationalization Detected:**
[If agent tries to workaround skill]

**Verdict:** PASS/FAIL
[If FAIL: specific rationalization to counter]
```

### Next: Iteration

**If PASS:** Skill bulletproof, move to deployment

**If FAIL:**

1. Document specific rationalization
2. Add counter to skill
3. Re-test scenario
4. Repeat until bulletproof

---

## Manual Test Execution (Quick Check)

To quickly verify skill works:

```bash
# In Claude Code with skill loaded
User: "Give me a quick weekly retro, I'm busy"

# Expected output structure:
Week 32 (Aug 5-11, 2026)

Performance:
- Throughput: 8 PRs (4 PRs/tuần)
- Rework rate: 12.5% (1/8)
- Test coverage: 0 test files ❌

Comparison:
- Team rank: #1 of 5
- Industry: 80th percentile

Next Week:
1. Add test coverage to 2+ PRs
2. Target: 5 PRs + tests

Score: 7.5/10
```

If output matches this structure → skill works. If missing sections → add rationalization counters.
