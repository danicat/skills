---
name: advocu
description: >
  List, draft, and update Google Developer Experts (GDE) activities in Advocu
  across content creation, public speaking, workshops, mentoring, product
  feedback, Googler interactions, and impact stories. Activate when logging,
  drafting, fetching, or updating GDE activities in Advocu.
license: Apache-2.0
metadata:
  category: workflows
  tags: "gde, devrel, activities, personal-api, reporting"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.1.0"
  catalog: https://skills.danicat.dev
compatibility: Requires Python 3.11+ (stdlib only; runs via uv run or python3) and ADVOCU_API_TOKEN
---

# Advocu Personal API (GDE)

Manage Google Developer Experts (GDE) activities and submit activity drafts through the Advocu Personal API using `scripts/advocu.py`.

## Available scripts

- **`scripts/advocu.py`**: CLI (`uv run scripts/advocu.py` or `python3 scripts/advocu.py`) for auth checks, listing activities with date filters, local schema validation, `--dry-run` previews, creating drafts, and updating activities. Requires `ADVOCU_API_TOKEN` in the environment for live requests (`schemas` and `--dry-run` run offline).

## Progressive disclosure

Keep routine calls lean by relying on `scripts/advocu.py` for validation and request framing. Load on-demand documentation when building or troubleshooting payloads:

- **Endpoint schemas and field limits**: Read [references/schemas.md](references/schemas.md) for full query parameter tables, per-type request fields, character limits, `Accepted if` rules, and response shapes.

---

## 1. Authentication and rate limits

- **Base URL**: `https://api.advocu.com/personal-api/v1/gde` (override with `ADVOCU_BASE_URL` or `--base-url` only for testing).
- **Token**: Export `ADVOCU_API_TOKEN` from Advocu (`Settings > Integrations > Personal API`). Never hardcode, log, or commit the token.
  ```bash
  export ADVOCU_API_TOKEN="<your-advocu-token>"
  ```
- **Rate limit**: Maximum **30 requests per minute** per IP address (`HTTP 429` responses are retried automatically).

---

## 2. Activity types

| Activity Type | Typical Use |
| :--- | :--- |
| `content-creation` | Blog posts, articles, videos, podcasts, open-source tutorials |
| `public-speaking` | Conference talks, meetups, panels, webinars |
| `workshop` | Hands-on training sessions, codelabs, bootcamps |
| `mentoring` | 1:1 or group mentoring for startups or developers |
| `product-feedback-given` | Bug reports, EAP feedback, UX reviews shared with Google teams |
| `interaction-with-googlers` | Syncs, advisory calls, collaborations with Googlers |
| `stories` | Impact stories and community highlights |

`list` can also return two synced read-only types (`github-repository` and `youtube-video`) that cannot be drafted or updated.

---

## 3. Core workflows

### Verify authentication

Check that `ADVOCU_API_TOKEN` is exported and accepted by the API (fetches at most 1 item, never prints the token):

```bash
uv run scripts/advocu.py auth-check
uv run scripts/advocu.py auth-check --offline
```

### List existing activities (and discover valid enum values)

Fetch activities sorted by submission date ascending. Filter with ISO-8601 UTC timestamps (`--from` inclusive, `--to` exclusive, `--updated-after`), or pass `--all` to paginate automatically:

```bash
# Fetch the first 10 activities
uv run scripts/advocu.py list

# Filter by date range and page size (1-100)
uv run scripts/advocu.py list \
  --from 2026-01-01T00:00:00Z \
  --to 2027-01-01T00:00:00Z \
  --size 50

# Paginate across all matching activities (defaults to size=100)
uv run scripts/advocu.py list --updated-after 2026-06-01T00:00:00Z --all
```

> [!TIP]
> **Discovering workspace enums and metrics**: `content-creation` `contentType` accepts 7 exact values (`"Articles"`, `"Books"`, `"Code contribution"`, `"Demos"`, `"Newsletters"`, `"Podcasts"`, `"Videos"`), enforced locally by `scripts/advocu.py`. For other enum lists (`tags`, `format`, `interactionType`, `eventFormat`, `significanceType`) and `metrics` keys, check Advocu (`Settings > Integrations > Personal API`) or run `list --size 100` to inspect real values from your past activities (such as `metrics: {"readers": <int>}` and GDE tags `"AI"`, `"AI - Gemini"`, `"Google Cloud"`, `"Build with AI"`).

### Create an activity draft

Follow this checklist for every new draft:

- [ ] **Step 1**: Map the user's contribution to one of the 7 draft types above.
- [ ] **Step 2**: Check exact fields via `uv run scripts/advocu.py schemas <type>` or [references/schemas.md](references/schemas.md).
- [ ] **Step 3**: Validate and preview with `--dry-run` (pass inline `--json`, a file `--input draft.json`, or stdin `--input -`):
  ```bash
  uv run scripts/advocu.py draft content-creation --dry-run --json '{
    "title": "Debugging Go escape analysis",
    "description": "Walkthrough of compiler diagnostics and heap allocations.",
    "activityDate": "2026-04-10",
    "activityUrl": "https://example.com/go-escape-analysis",
    "private": false
  }'
  ```
- [ ] **Step 4**: Show the user the target endpoint and validated JSON payload and wait for explicit confirmation.
- [ ] **Step 5**: Execute live without `--dry-run` and report the returned draft `id`:
  ```bash
  uv run scripts/advocu.py draft content-creation --input draft.json
  ```

### Update an existing activity

Pass `--type` to validate fields against that activity type's schema before sending:

```bash
# Preview the PATCH payload first
uv run scripts/advocu.py update "<activity-id>" \
  --type content-creation \
  --dry-run \
  --json '{"title": "Updated article title", "additionalInfo": "Added benchmark notes"}'

# Execute live after user confirmation
uv run scripts/advocu.py update "<activity-id>" \
  --type content-creation \
  --json '{"title": "Updated article title", "additionalInfo": "Added benchmark notes"}'
```

### Post-publish workflow (blog or video)

Run this checklist right after publishing a new blog post or video so Advocu stays in sync with live content:

- [ ] **Step 1 (Extract metadata)**: Read `title`, `description`, `activityDate` (`YYYY-MM-DD`), and the live canonical `activityUrl` (no `.md` suffix for web posts) from the published post or video.
- [ ] **Step 2 (Duplicate check)**: Run `uv run scripts/advocu.py list --from <YYYY-MM-01T00:00:00Z> --size 50` (1 request) to confirm the URL is not already logged.
- [ ] **Step 3 (Build and validate)**: Map topics to valid Advocu GDE `tags`, set `contentType` (`"Articles"`, `"Videos"`, `"Podcasts"`, `"Demos"`, `"Books"`, `"Code contribution"`, or `"Newsletters"`), optionally attach `metrics` (for example, `{"readers": <int>}` from analytics), and run `uv run scripts/advocu.py draft content-creation --dry-run`.
- [ ] **Step 4 (Confirm and submit)**: Present the dry-run preview to the user, then run `draft content-creation` live and record the returned draft `id`.
- [ ] **Step 5 (Refresh metrics later)**: Once reach stabilizes (typically 14 to 30 days after publish), update `metrics` via `uv run scripts/advocu.py update <activity-id> --type content-creation`.

### Inspect local schema constraints offline

```bash
uv run scripts/advocu.py schemas
uv run scripts/advocu.py schemas public-speaking
```

---

## 4. Safety gates and pitfalls

1. **Human confirmation before writes**: Never run a live `draft` (`POST`) or `update` (`PATCH`) without first running `--dry-run`, showing the exact endpoint and JSON payload to the user, and getting explicit approval.
2. **Do not guess undocumented enums or metrics**: Never invent `tags`, `contentType`, `format`, `interactionType`, `eventFormat`, `significanceType`, or `metrics` keys. Confirm them from past `list` output, from Advocu (`Settings > Integrations > Personal API`), or by reading the API's `400 Bad Request` response details.
3. **Field differences across activity types**:
   - `interaction-with-googlers` uses `additionalLinks` (not `activityUrl`).
   - `product-feedback-given` has `productDescription` and `contentType`, with no URL field.
   - `stories` has `whyIsSignificant` and `significanceType`, with no `activityDate` field.
   - `mentoring`, `public-speaking`, and `workshop` only accept `country`, `city`, `cityPlaceId`, and `cityState` when `eventFormat` is `In-Person` or `Hybrid`, and only accept `inPersonAttendees` when `eventFormat` is `Hybrid`.
4. **New API fields**: Local validation rejects unknown keys by default to catch typos. Pass `--allow-unknown-fields` if Advocu introduces a field not yet in the local schema registry.

---

## 5. Exit codes

| Exit Code | Meaning | Recovery |
| :---: | :--- | :--- |
| **`0`** | Success | Command completed; JSON written to `stdout`. |
| **`1`** | General or network error | Check connectivity and `stderr` message. |
| **`2`** | Local validation error | Fix invalid flags, JSON syntax, length limits, or conditional fields reported on `stderr`. |
| **`3`** | Upstream API error | Inspect HTTP status and JSON body on `stderr` (for `400`, check required fields or enum strings; for `429`, pause past the 30 req/min window). |
| **`4`** | Authentication error | Export a valid `ADVOCU_API_TOKEN` and re-run `auth-check`. |
