# Moderation

Who reviews a report, how fast, what they can do, and how a user appeals.

## What can be reported

| Surface | Endpoint | Reason required |
|---|---|---|
| A shared workout or one of its comments | `POST /api/v1/community/{share_id}/report` | enum: spam, abuse, harmful_health_advice, sexual, other |
| A circle post or a peer | `POST /api/v1/peer-support/report` | free text, 1–500 characters |
| A forum post (when forums ship) | same shape as community | enum |

A report is one row: reporter, reported author (or post), reason, timestamp,
status `open|actioned|dismissed`. Reporting yourself is refused; reporting the
same person twice for the same circle returns the first report id instead of a
second row.

## Who reviews

The moderator on rotation (engineering owner today; a named moderation role once
there is one). Access is through the admin endpoints, which require an
operator account — there is no in-app moderator screen, and there must not be
until audit and appeal exist in the same surface.

## Service levels

| Severity | Example | First look | Action |
|---|---|---|---|
| Urgent | Threat of harm, self-harm content, sexual content involving a minor | 1 hour | Hide immediately, escalate to the incident lead (`docs/RUNBOOK-INCIDENT.md`) |
| High | Harassment, doxxing, harmful health advice | 24 hours | Hide the post, warn or suspend the author |
| Normal | Spam, off-topic | 72 hours | Hide if repeated, otherwise dismiss |

`HIDE_AFTER_REPORTS = 3` hides a community post from everyone automatically. That
is a stopping gap, not a decision: the moderator still reviews and either keeps
it hidden or restores it.

## Actions available

- Hide a post or comment (`community_reports` status → `actioned`).
- Block: the reporter's own list; a block holds across feed, comments and circles.
- Suspend an account (disable sign-in) — operator action, recorded in the audit ledger.
- Dismiss with a reason (kept for the appeal).

Every action writes an audit row (`community_report`, `peer_support_report`,
`account_suspend`) with the actor.

## Appeal

A user who posted something hidden can ask once. The appeal goes to the incident
lead, who is not the moderator who actioned it. The decision and its reason are
appended to the same report row. The user is told the outcome in plain language;
the reporter is never told the outcome.

## Data and retention

Reports outlive the post they are about: 365 days for peer reports, and until the
audit window closes (400 days) for community reports. The reporter's identity is
visible to the moderator and to nobody else. Reports contain no health values.

## What is deliberately not automated

- No classifier hides content without a human review; a false positive on
  "harmful health advice" can silence a person describing their own illness.
- No shadow-ban. A hidden post is hidden for everyone, or the author is told.
- No automatic account deletion from reports alone.
