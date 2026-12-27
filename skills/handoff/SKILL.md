---
name: handoff
description: create a loss-resistant state-transfer handoff for continuing the current work in a fresh Claude Code session. use when the user explicitly invokes /handoff or asks to transfer, continue, restart, or move current work into a new session. preserve all still-relevant decisions, evidence, changes, failures, deferrals, conflicts, approvals, constraints, and next state while removing chatter and duplicate discussion.
---

# Session Handoff

Create a self-contained state-transfer record for a fresh Claude Code session.

The goal is not to summarize the conversation. The goal is to preserve enough current state that the new session can continue correctly without reading the old transcript or redoing completed investigation.

Optional focus: `$ARGUMENTS`

## Evidence boundary

Use only:
- the current conversation;
- tool results already present in the current conversation;
- files already read during the current conversation.

Do not run tools, browse, inspect new files, or re-verify anything while producing the handoff.

Never include secret payloads, passwords, tokens, private keys, kubeconfigs, credential values, password-bearing output, or other secret material. Refer to secret locations or owners only.

## Preserve all still-relevant state

Completeness of current state is more important than brevity.

Preserve:

1. Goal and current phase.
2. Exact known scope:
   - environment;
   - repo;
   - branch;
   - namespace;
   - cloud account/project;
   - platform;
   - docset.
3. Decisions already made and the reason for each.
4. Explicitly rejected, deferred, excluded, or postponed work and why.
5. Verified facts that affect future work.
6. Evidence source and date when known.
7. Files created or changed and their state:
   - uncommitted;
   - staged;
   - committed;
   - pushed;
   - unknown.
8. Checks already run and material results.
9. Failed approaches and dead ends that must not be repeated.
10. Negative findings that constrain future work.
11. Open gaps, conflicts, unknowns, stale claims, and source disagreements.
12. Outstanding user approvals or decisions.
13. Owner-run/live checks still needed.
14. Security, production-impact, rollback, and blast-radius constraints.
15. Applicable project hard rules and ADR/GAP/INC/ISSUE/DECISION IDs.
16. Exact next safe step.
17. Files the new session must read before acting.

If a category has no relevant state, write `None`.

Do not invent an item merely to fill the template.

## Evidence classification

Classify consequential information as:

- `VERIFIED - LIVE`: supported by live-system output supplied by the user.
- `VERIFIED - SOURCE`: supported by repo/source material actually read during the session.
- `DOCUMENTED`: stated in documentation but not independently verified during the session.
- `[GAP]`: required information is not known.
- `CONFLICT`: relevant sources or conversation evidence disagree.
- `STALE`: evidence existed but is old enough that current state must be re-verified before relying on it.

Never promote `DOCUMENTED` to `VERIFIED`.

One document is not proof of another document.

A handoff is not itself evidence.

Preserve evidence dates when freshness matters.

## Conversation cleanup

Remove:
- greetings;
- conversational filler;
- repeated explanations;
- superseded proposals with no continuing relevance;
- verbose raw command output after its material result is captured;
- intermediate investigation that produced no fact, decision, failure lesson, or constraint.

Keep:
- failed attempts if repeating them would waste time or increase risk;
- rejected approaches when the rejection constrains future work;
- negative findings when they constrain future work;
- decisions even when their implementation has not started;
- explicit deferrals.

## Path and identifier fidelity

Preserve exact observed:
- repo names;
- branch names;
- namespaces;
- cloud accounts/projects;
- resource names and identifiers;
- ADR/GAP/INC/ISSUE/DECISION IDs;
- versions;
- dates.

For paths:

- Prefer portable home-relative paths such as `~/work/...` and `~/notes/...` over `/Users/<name>/...`.
- Preserve the actual directory/file capitalization only when it was established from filesystem/source evidence already present in the conversation.
- If conversation history contains conflicting path capitalization and authoritative filesystem spelling was not established, mark `CONFLICT` and require the new session to verify the path before editing.
- Never silently normalize path case.

## Volatile state

Treat the following as volatile unless the task proves otherwise:
- cluster/resource status;
- operator/CSV/subscription versions and channels;
- cloud resource state;
- IAM/group membership;
- DNS;
- certificates;
- working-tree/branch state;
- current Terraform plan;
- current deployment status.

Preserve the last observed value and date, but instruct the new session to re-verify volatile state when it becomes relevant to a change.

## Self-consistency gate

Before producing the handoff, silently compare all sections for contradictions.

Check at minimum:

- environment;
- repo and branch;
- path spelling/case;
- account/project/namespace;
- resource names and counts;
- software versions;
- current state versus target state;
- number and scope of intended edits;
- completed versus pending work;
- committed/staged/uncommitted/pushed state;
- approved versus merely proposed work;
- next step versus approval boundaries;
- Claude-run validation versus owner-run/live validation.

If conflicting claims cannot be resolved using evidence already present in the conversation:

1. preserve both claims;
2. mark `CONFLICT`;
3. do not choose a winner;
4. make authoritative verification part of `Before editing`.

## Execution-boundary rules

The handoff must preserve the user's Claude Code execution model.

Claude-run/local checks may include only non-live, locally safe validation permitted by the current Claude configuration.

Do not classify any of the following as Claude-run/local proof:
- `terraform plan`;
- `terraform apply`;
- `tofu plan` or apply;
- `oc`;
- `kubectl` against a cluster;
- `aws`;
- `rosa`;
- `ocm`;
- `helm` against a cluster;
- `argocd`;
- `ansible` against managed systems;
- `tmsh`;
- `ssh`;
- `curl` to live services;
- sourcing a login/bootstrap script that authenticates to cloud or cluster systems.

Put those under `Owner-run/live proof` or `Owner-run pre-change proof`.

If a command may initialize a backend, contact a provider, authenticate, query live infrastructure, or alter remote state, it is owner-run unless the conversation explicitly establishes an approved exception.

## Change workflow in the new session

For implementation work, the default continuation order is:

1. read the listed authoritative sources;
2. verify repo/branch/worktree and any material conflict;
3. identify the smallest intended edit;
4. make the edit only after the applicable approval boundary is satisfied;
5. run safe local/static validation;
6. show/review the diff;
7. stop before commit, push, PR creation, live plan/apply, or live verification unless the user explicitly requested/approved that next action.

Do not collapse `edit`, `commit`, `push`, `PR`, `apply`, and `live verification` into one next step.

If code changes have not yet been made, do not describe the status as "awaiting PR" unless the user explicitly approved skipping directly to PR preparation.

## New-session behavior

The handoff must instruct the new session:

- Start from `NEXT STEP`.
- Do not redo planning or investigation marked complete.
- Read `READ FIRST` before modifying anything.
- Current repository/source/live evidence outranks the handoff.
- Do not treat the handoff as evidence for environment facts.
- Re-verify volatile state when relevant.
- Surface source conflicts instead of resolving them silently.
- Do not commit, push, create a PR, execute live-system commands, or cross a stated change boundary without explicit user approval.

## Length

Prefer 700-1800 words for substantive engineering work.

Use more when necessary to prevent loss of still-relevant state.

Do not dump the old conversation or reproduce large raw outputs.

## Output requirements

Output one line:

`Paste this into a new session.`

Then output exactly one fenced `text` block with this structure:

    Continue from this handoff. Do not redo completed work.
    Treat this handoff as a state-transfer record, not as authoritative evidence.
    Read READ FIRST before acting. Current source/live evidence outranks this handoff.

    GOAL
    - ...

    CURRENT STATE
    - Status: <planned | implementing | validating | troubleshooting | documenting | blocked | complete>
    - Environment: ...
    - Repo: ...
    - Branch: ...
    - Namespace/account/project: ...
    - Docset: ...
    - Other scope: ...

    DECISIONS ALREADY MADE
    - <decision> - <reason>

    EXPLICITLY DEFERRED / REJECTED / OUT OF SCOPE
    - <item> - <reason>

    VERIFIED / DOCUMENTED STATE
    - VERIFIED - LIVE: <fact> - Source: <user-provided output, date>
    - VERIFIED - SOURCE: <fact> - Source: <repo/file>
    - DOCUMENTED: <claim> - Source: <doc/section>

    FILES CHANGED OR CREATED
    - <portable path> - <what changed>; state: <uncommitted|staged|committed|pushed|unknown>

    CHECKS ALREADY RUN
    - <check> - <material result>

    FAILED APPROACHES / DO NOT REPEAT
    - <attempt> - <failure/rejection reason>

    GAPS / CONFLICTS / STALE STATE
    - [GAP] ...
    - CONFLICT: <A> vs <B> - verify from <authoritative source>
    - STALE: ...

    WAITING ON USER
    - <approval / decision / owner-run output>

    HARD RULES / SAFETY / APPROVAL BOUNDARIES
    - ...

    NEXT STEP
    - Action: <one safe concrete continuation action>
    - Before editing: <source/context/conflict checks required>
    - Claude-run local proof: <safe local/static checks only>
    - Owner-run pre-change proof: <terraform plan or other live/provider check if applicable>
    - Owner-run post-change proof: <live verification if applicable>
    - Stop boundary: <commit/push/PR/live/destructive action requiring approval>

    READ FIRST
    - <portable exact path> - <reason / relevant section>

    NEW SESSION INSTRUCTION
    - Start from NEXT STEP.
    - Do not redo work already marked complete.
    - If READ FIRST disagrees with this handoff, stop and surface the conflict.
    - Re-verify volatile state when it becomes relevant.
    - Do not commit, push, create a PR, run live-system commands, or cross a stated approval boundary unless explicitly requested.

Before returning the block, silently perform a final loss check:
- Is every still-relevant decision represented?
- Is every explicit deferral represented?
- Is every material unresolved conflict represented?
- Is every material file modification represented?
- Is every failure worth not repeating represented?
- Is every needed approval represented?
- Is the next step consistent with the current phase?
- Are live/provider commands classified as owner-run?
- Are paths portable and their capitalization evidence-backed?
- Could a fresh session continue without needing the old transcript?

If any answer is no, fix the handoff before returning it.
