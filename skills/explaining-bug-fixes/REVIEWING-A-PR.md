# Reviewing someone else's PR

The reader is the PR author. Each comment names one defect in their code, shows where it is, and shows the fix as exact code whenever the fix is local (see **Fix** below).

## Steps

1. **Filter the findings.** Keep a finding when it is a must-fix inside the PR's stated scope (title/ticket), or a regression this PR ships against `master`. A regression outside the scope goes in as a **Question** comment. Leaks with no visible symptom, style nits, and unproven findings stay in the chat report only. Done when every kept finding has: file:line on the PR head, a snippet of the current code, and a user-visible repro.
2. **Draft one child comment** in the format below and show it in chat. Wait for the user to approve the format.
3. **Draft the full review**: the parent plus every child. Look up the PR author with `gh pr view <n> --json author`.
4. **Post after explicit approval**, as one review (see Posting).
5. **Verify** every child landed on its intended line, then give the user the review URL. Done when the line check below lists every child at its intended `path:line`.

## Format

Every comment is built to scan, as the user approved on PR #4205 (2026-11-25):

- **One fact per line**, each line short enough to read without wrapping (~90 chars); break a long thought over two lines.
- **A blank line between every block**: title, snippet, each section, each code block.
- **Fixed labels on their own line**: `**Problem**`, `**Impact**`, `**Fix**`. The reader always finds the harm before the fix.
- **Bold + UPPERCASE only 1–2 phrases per comment**: the worst result and, at most, the key ask.

**Parent** (the review body): tag the author, open with one genuine compliment on a specific thing they built well, then list the points. It reads like a teammate's note: warm, short, casual.

````markdown
@<author> <one genuine compliment naming the concrete mechanism, see openers below>.
<second short line: what that buys the user, with the 1 bolded phrase>.

<one line acknowledging an existing review, if there is one: "I agree with #1–#4 in X's review above, so I left those out.">

A few more things before merge:

1. <symptom in plain words> (`<file>`)
2. Question: <behaviour change, as a question> (`<file>`)

3. **<title of a point with no inline comment>**
   - <problem, one line>
   - <impact, one line>
   - Fix: <one line, plus a short indented code block if the fix is code>
````

- Points with an inline comment stay one short line each; the inline carries the detail.
- A point with no line to attach to (something missing, a whole folder) gets a bold title and its own problem / impact / fix sub-bullets, so it is never just a notice.

- The compliment names one concrete thing (`dedup by event_id`, `the per-connection guard`), so it reads as earned.
- Vary the opener across reviews. The same opening on two different PRs reads as a bot. Never default to "Nice work on".
  1. Read [`opener-log.md`](opener-log.md) (create it if missing).
  2. Pick at random a shape that is not among the last 5 entries, and do not reuse any lead word from those entries ("neat", "Really like", "good call", "Thanks", "Clean").
  3. After the review is posted, append one line: `<date> | <repo>#<n> | <shape> | <first 6 words>`.

  Shapes:
  - The mechanism: "`<method>` is a neat touch: <what it achieves>."
  - What you liked: "Really like <thing>. <why it matters>."
  - A design call: "<decision> was a good call, since <consequence>."
  - Thanks with a reason: "Thanks for <thing>, it made <X> much easier to review."
  - The structure: "Clean split between <A> and <B>: <benefit>."
  - A caught edge case: "Good catch handling <edge case> in <place>, <what would have broken>."
  - Readability: "<file/flow> reads really clearly, <why: naming, small steps, comments>."
  - Learned something: "Hadn't seen <technique> used this way before, <why it fits here>."
  - Tests: "The specs for <area> cover <tricky case>, which is exactly where this could break."
- Each point is one short line; the inline comment carries the detail.

**Child** (one per finding, attached to the line where the defect is):

````markdown
**[<Area>] <symptom in user terms, short>**

```<lang>
<1-8 lines of the current code, copied verbatim from the PR head; a trailing `// <why>` on the one bad line>
```

**Problem**
- <the mechanism, one fact per line>
- <pre-existing vs introduced, if it matters>

**Impact**
- <repro as user steps> → **<THE WRONG RESULT>**.
- <who is hurt and how: users, data, cost>

<one line on how it was verified, e.g. "Reproduced with a request spec on `<sha>`.">

**Fix**
<one line: what to change>

```<lang>
<the exact replacement>
```

<one line citing an existing usage: "Same check as `<file>:<line>`.">
````

- A question title (see below) adds the author's reasoning as two short lines before **Fix**, then `If this wasn't intended:` and numbered steps.
- Keep snippet lines under ~90 characters so the `// <why>` marker stays on screen (GitHub cuts long lines off). When the bad line is longer, put the marker on its own line above it.

**Fix**: the review only comments; the author changes their own code. Show the fix as plain code blocks (```` ```html ````, ```` ```ts ````), never a ```` ```suggestion ```` block, whose "Commit suggestion" button writes into the PR.

1. **The fix is local** → a plain code block with the exact replacement lines; for an extra file (an import, a provider), one more line or block naming the file and what to add.
2. **The fix is a design change across many places** → describe it in words, naming an existing call site that already follows the pattern.

Verify suggested code against the real API (open the directive, method or helper it calls) and cite one existing usage, e.g. `Same pattern as <file>:<line>`.

- Write the title as a question when the change may be deliberate: `**Question: <behaviour change>. Is that intended?**` Then open **Fix** with `If this wasn't intended:`.
- A finding you could not prove (needs a real bucket, a staging check) is a question too: name the check the author can run in one line.
- Use plain words and short bullets, one fact per bullet. Emphasise the wrong result and the key ask per the **Emphasis** rule in `SKILL.md`.
- When the PR changed behaviour, quote the `master` rule next to the new one so the author sees the difference without checking out master.
- Write the comments in English, whatever language the chat is in.

## Posting

Post one review with all children through `gh api`. Build the JSON with a script in the scratchpad so the markdown is escaped correctly:

```bash
gh api repos/<owner>/<repo>/pulls/<n>/reviews --method POST --input review.json --jq '.html_url'
# review.json: {"commit_id": "<headRefOid>", "event": "COMMENT", "body": "<parent>",
#               "comments": [{"path": "...", "line": N, "side": "RIGHT", "body": "<child>"}]}
```

- To fix a posted child, edit it in place: `gh api repos/<owner>/<repo>/pulls/comments/<comment_id> --method PATCH -F body=@child.md`.
- Use event `COMMENT`. Use `REQUEST_CHANGES` only when the user asks for it.
- Before posting, `sed -n <line>p` each target on the PR head and confirm it matches the snippet.
- Check the lines through `pulls/<n>/comments`, filtering on `pull_request_review_id`. The `reviews/<id>/comments` endpoint returns `line: null`.

## Example child

````markdown
**[Security] Students can get the permanent link of any upload**

```ruby
json.file media.file_data   # direct upload: the public CDN URL
```

**Problem**
- `GET /api/media/:id` renders this line.
- `MediaPolicy#show?` is just `user.present?` (`media_policy.rb:14`), so students pass.
- The policy is older than this PR, but it only returned 4-hour signed URLs before.

**Impact**
- A student calls `/api/media/1`, `/2`, `/3`… and gets **EVERY FILE URL**, trainer-only included.
- The link is public and never expires.
- Withdrawn students, or anyone they share it with, keep watching.

Reproduced with a request spec on `1de6967fe`.

**Fix**
Gate direct uploads like `chunked_upload?`, and check the uploader for finalizing:

```ruby
def show?
  record.direct_upload? ? chunked_upload? : create?
end
```

Same check as `User#avatar_media_available?` (`user.rb:313`).
````
