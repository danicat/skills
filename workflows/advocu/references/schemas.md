# Advocu Personal API Schema Reference (GDE)

Base URL: `https://api.advocu.com/personal-api/v1/gde`

Required headers on every request:
- `Content-Type: application/json`
- `Authorization: Bearer <ADVOCU_API_TOKEN>`
- `User-Agent: advocu-cli/0.1.0` (Cloudflare rejects default `Python-urllib/*` User-Agents with `HTTP 403 Error 1010`)

Rate limit: **30 requests per minute** per IP address (`HTTP 429` when exceeded).

---

## 1. `GET /activities`

Returns a pageable list of existing activities sorted by submission date ascending.

### Query parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `from` | string | none | Submission date from (inclusive), ISO-8601 UTC (e.g. `2026-01-01T00:00:00Z`) |
| `to` | string | none | Submission date to (exclusive), ISO-8601 UTC (e.g. `2026-01-01T00:00:00Z`) |
| `updatedAfter` | string | none | Filter activities updated after this timestamp (e.g. `2026-01-01T00:00:00Z`) |
| `page` | integer | `0` | Zero-based page index (`>= 0`) |
| `size` | integer | `10` | Page size (`1` to `100`) |

### Response

- `content`: `array[Activity]` (top-level object contains `content` only; paginate until `len(content) < size` or empty)
- Each `Activity` contains `activityId`, `type`, `data`, `submissionDate`, `updatedDate`, and `archiveDate` (nullable). Server-populated read-only fields inside `data` (such as `description_plain_text` and `imageUrl`) appear on reads and should not be sent on writes.
- Activity types returned: `content-creation`, `github-repository` (includes `RepositoryData`), `interaction-with-googlers`, `mentoring`, `product-feedback-given`, `public-speaking`, `stories`, `workshop`, `youtube-video` (includes `VideoData`).

---

## 2. `PATCH /activities/{activityId}`

Updates an existing activity by `activityId`. Supported for all 7 non-synced activity types (not `github-repository` or `youtube-video`).

### Request body

```json
{
  "data": {
    "title": "Updated title"
  }
}
```

`data` holds an `ActivityUpdateData` object matching the activity's type.

### Response fields

| Field | Type | Required | Notes |
| :--- | :--- | :--- | :--- |
| `activityId` | string | yes | Activity identifier |
| `type` | string | yes | Activity type slug |
| `data` | `ActivityData` | yes | Updated activity fields and `metrics` |
| `submissionDate` | string | yes | ISO-8601 UTC timestamp |
| `updatedDate` | string | yes | ISO-8601 UTC timestamp |
| `archiveDate` | string | optional | ISO-8601 UTC timestamp |

---

## 3. `POST /activity-drafts/*`

All 7 draft endpoints accept a JSON object (all fields optional for partial drafts) and return:

```json
{
  "id": "<created-draft-id>"
}
```

Common patterns across endpoints:
- `activityDate`: `YYYY-MM-DD` (`^[0-9]{4}-[0-9]{2}-[0-9]{2}$`)
- `activityUrl`: max 500 characters, `^https?:\/\/(www\.)?.*$`
- `tags`: array of strings from Advocu's 86-value GDE tag enum (`min items 0`)
- `metrics`: type-specific `Metrics` JSON object (inspect in Advocu `Settings > Integrations > Personal API` or via `GET /activities`)
- `private`: boolean

### `POST /activity-drafts/content-creation`

| Field | Type | Restrictions |
| :--- | :--- | :--- |
| `contentType` | string | enum (7 values: `"Articles"`, `"Books"`, `"Code contribution"`, `"Demos"`, `"Newsletters"`, `"Podcasts"`, `"Videos"`) |
| `title` | string | min 3, max 200 |
| `description` | string | max 2000 |
| `tags` | array[string] | enum (86 values; verified examples: `"AI"`, `"AI - Gemini"`, `"Google Cloud"`, `"Build with AI"`), min items 0 |
| `metrics` | object | `Metrics` (`content-creation`; verified key: `{"readers": <int>}`) |
| `activityDate` | string | `YYYY-MM-DD` (date published) |
| `activityUrl` | string | max 500, `http(s)://...` |
| `additionalInfo` | string | max 2000 |
| `private` | boolean | - |

### `POST /activity-drafts/interaction-with-googlers`

| Field | Type | Restrictions |
| :--- | :--- | :--- |
| `title` | string | min 3, max 200 |
| `description` | string | max 2000 |
| `format` | string | enum (8 values) |
| `interactionType` | string | enum (6 values) |
| `tags` | array[string] | enum (86 values), min items 0 |
| `metrics` | object | `Metrics` (`interaction-with-googlers`) |
| `activityDate` | string | `YYYY-MM-DD` (interaction date) |
| `additionalInfo` | string | max 2000 |
| `additionalLinks` | string | max 2000 (note: no `activityUrl` field) |
| `private` | boolean | - |

### `POST /activity-drafts/product-feedback-given`

| Field | Type | Restrictions |
| :--- | :--- | :--- |
| `title` | string | min 3, max 200 |
| `description` | string | max 2000 |
| `contentType` | string | enum (2 values) |
| `productDescription` | string | max 500 (what product it was about) |
| `tags` | array[string] | enum (86 values), min items 0 |
| `metrics` | object | `Metrics` (`product-feedback-given`) |
| `activityDate` | string | `YYYY-MM-DD` (participation date) |
| `additionalInfo` | string | max 2000 |
| `private` | boolean | - |

### `POST /activity-drafts/stories`

| Field | Type | Restrictions |
| :--- | :--- | :--- |
| `title` | string | min 3, max 200 |
| `description` | string | max 2000 |
| `whyIsSignificant` | string | max 2000 |
| `significanceType` | string | enum (6 values) |
| `activityUrl` | string | max 500, `http(s)://...` |
| `tags` | array[string] | enum (86 values), min items 0 |
| `metrics` | object | `Metrics` (`stories`) |
| `additionalInfo` | string | max 2000 |
| `private` | boolean | - (note: no `activityDate` field) |

### Event-based drafts: `public-speaking`, `workshop`, `mentoring`

Endpoints:
- `POST /activity-drafts/public-speaking`
- `POST /activity-drafts/workshop`
- `POST /activity-drafts/mentoring`

All three share the same fields and conditional location rules:

| Field | Type | Accepted If | Restrictions |
| :--- | :--- | :--- | :--- |
| `title` | string | always | min 3, max 200 |
| `description` | string | always | max 2000 |
| `tags` | array[string] | always | enum (86 values), min items 0 |
| `metrics` | object | always | Type-specific `Metrics` object |
| `eventFormat` | string | always | enum (3 values; includes `In-Person` and `Hybrid`) |
| `country` | string | `eventFormat` in `In-Person`, `Hybrid` | min 1, max 100 |
| `city` | string | `eventFormat` in `In-Person`, `Hybrid` | min 1, max 100 |
| `cityPlaceId` | string | `eventFormat` in `In-Person`, `Hybrid` | min 1, max 500 (Google Place ID) |
| `cityState` | string | `eventFormat` in `In-Person`, `Hybrid` | min 1, max 100 (e.g. `California`) |
| `inPersonAttendees` | integer | `eventFormat` equals `Hybrid` | minimum `0` |
| `activityDate` | string | always | `YYYY-MM-DD` |
| `activityUrl` | string | always | max 500, `http(s)://...` |
| `additionalInfo` | string | always | max 2000 |
| `private` | boolean | always | - |
