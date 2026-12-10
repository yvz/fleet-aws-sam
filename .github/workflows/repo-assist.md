---
description: Implement one triaged bug or feature and open a draft pull request.

on:
  workflow_call:
    inputs:
      issue_number:
        description: The specific issue approved by triage
        required: true
        type: number
      issue_kind:
        description: Triage classification
        required: true
        type: string

if: ${{ inputs.issue_number > 0 && (inputs.issue_kind == 'bug' || inputs.issue_kind == 'feature') }}

concurrency:
  group: repo-assist-issue-${{ inputs.issue_number }}
  cancel-in-progress: false
  job-discriminator: ${{ inputs.issue_number }}

timeout-minutes: 60
engine: codex

permissions:
  contents: read
  issues: read
  pull-requests: read

network:
  allowed: [defaults, python, node, github]

tools:
  github:
    toolsets: [repos, issues, pull_requests]
  bash: true

safe-outputs:
  add-comment:
    target: ${{ inputs.issue_number }}
    max: 1
  create-pull-request:
    draft: true
    title-prefix: "[repo-assist] "
    max: 1
    protected-files:
      policy: request-review

source: githubnext/agentics/workflows/repo-assist.md@139fa09ef17cde4135e696ff8e7af09bc5ddfa6e
source-sha: "139fa09ef17cde4135e696ff8e7af09bc5ddfa6e"
---

# Implement one triaged issue

Implement only issue #${{ inputs.issue_number }} in ${{ github.repository }},
classified by triage as `${{ inputs.issue_kind }}` and suitable for implementation.
Do not select other issues, rank the backlog, or perform unrelated maintenance.

1. Read AGENTS.md, the specified issue, and its comments. Confirm it is an open
   bug or feature with clear requirements and success criteria. If closed,
   already resolved, blocked, or missing essential details, stop; use noop for
   completed work or one concise issue comment explaining the blocker.
2. Check only for existing implementation PRs linked to this issue, including
   branch `repo-assist/issue-${{ inputs.issue_number }}`. If one is already open,
   use noop instead of creating a duplicate.
3. Inspect the relevant code and tests. Start from the repository's default
   branch and use branch `repo-assist/issue-${{ inputs.issue_number }}`.
   Implement the smallest complete change for this issue; follow existing style.
4. Run relevant build, formatting, lint, and test checks. Add meaningful regression
   coverage where appropriate. Fix failures caused by your changes before opening
   a PR. Document infrastructure limitations honestly. Do not deploy resources.
5. Create one draft PR using the safe output, with `Closes #${{ inputs.issue_number }}`,
   a concise change summary, test results, and disclosure that Repo Assist generated
   the changes. Post at most one issue comment linking the PR. Do not merge it.
