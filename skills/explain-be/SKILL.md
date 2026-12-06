---
name: explain-be
description: Explain backend code (any language) in plain words for non-tech readers, plus TypeScript/Angular analogies for frontend devs
disable-model-invocation: true
argument-hint: <file[:lines] | pasted snippet | "how does X work">
---

# Explain backend code

Target: $ARGUMENTS. This can be a file, a line range, a pasted snippet, or a feature question. If it's empty, ask which code to explain.

This run is read-only: read and explain, and leave every file unchanged. Write in the same language the user wrote the request in.

## 1. Trace the whole picture

Read the target, then follow every call it makes into this codebase: models, services, jobs, mailers, callbacks, config, routes. Keep going until you can name all three of these:

- **Trigger**: what starts it, such as a user clicking something, an API call, a schedule or another job.
- **Inputs**: what data it receives.
- **Effects**: what it changes or produces, such as database writes, emails, background jobs or the API response.

## 2. Write the explanation

Use these sections in this order. Skip a section only if it would be empty.

### In one sentence
Say what it does for a real person, with no code words. Example: "When a trainer marks an assessment, the student gets an email with the result."

### The story
Write 3–6 numbered steps in business terms that a non-tech reader can follow. Use an everyday comparison when it makes a step click, like a receptionist or a mail sorter.

### Flow
Draw a short chain, `trigger → file → file → result`, with `path:line` refs. If the flow has branches, retries or background jobs, draw it instead as a small ASCII box-and-arrow diagram in a code block, with each label in plain words. If an API endpoint is involved, show the frontend side: the HTTP method and URL that reaches it, and the JSON it returns written as a TypeScript `interface`.

### Syntax decoder
Make a table with three columns: the backend snippet (taken from this code), its TypeScript/Angular equivalent, and what it means in plain words. Include only constructs that actually appear in the target. If the core logic is short (15 lines or fewer), also rewrite it in TypeScript.

### Watch out
List behaviour a reader would miss just from reading the code:
- framework conventions that call methods with no visible call site
- callbacks and hooks
- implicit returns
- work that runs later in a background job
- multi-tenant scoping
- nil/null handling

## 3. Check before sending

The explanation is done when a non-tech reader could retell the story without hitting an unexplained word. Give every piece of jargon a plain meaning the first time it appears (for example, "job = a task the server runs later, in the background"). Use concrete sample values (a student named Anna, a score of 8/10) wherever they make it easier to follow.

End with one line of suggested follow-ups. For example: "Ask: what breaks if I remove X? / show me the test / where does the frontend call this?"
