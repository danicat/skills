---
name: pagespeed-insights
description: >
  Run Mobile and Desktop PageSpeed Insights audits to inspect CrUX Core Web
  Vitals (LCP, INP, CLS) and Lighthouse lab diagnostics (TBT, FCP, Speed Index).
  Activate when auditing a live URL, inspecting a pagespeed.web.dev report, or
  fixing Core Web Vitals.
license: Apache-2.0
metadata:
  category: analytics
  tags: "pagespeed-insights, lighthouse, core-web-vitals, crux, web-performance"
  author: Daniela Petruzalek (daniela@danicat.dev)
  version: "0.2.0"
  catalog: https://skills.danicat.dev
---

# Run PageSpeed Insights audits

Audit live public URLs or inspect saved [PageSpeed Insights](https://pagespeed.web.dev/) reports to get both 28-day real-user Core Web Vitals (CrUX) and Lighthouse lab diagnostics.

Pick the path matching your input:
- **Live URL (CLI)**: Query the PageSpeed Insights `v5` API directly for `mobile` and `desktop` JSON.
- **Saved report URL (Browser)**: Open the `pagespeed.web.dev/analysis/...` permalink and extract the embedded Mobile and Desktop JSON payloads directly (never scrape scores with `take_snapshot`).

---

## Core concepts and rules

### 1. Pick REST API for live URLs and SSR variables for saved reports
- **Rule**: Call the `v5` REST API (`runPagespeed`) for live URL audits in headless CLI workflows. Use SSR `window.__LIGHTHOUSE_MOBILE_JSON__` and `window.__LIGHTHOUSE_DESKTOP_JSON__` variables when the user shares a `pagespeed.web.dev/analysis/...` report link or when auditing inside a browser session.
- **Why it holds**: Server-side rendering (`SSR`) on `pagespeed.web.dev` embeds both Mobile and Desktop JSON payloads onto `window` during permalink load, while the `v5` REST API returns identical Lighthouse (`LHR`) and `CrUX` JSON directly over HTTP without browser tabs.
- **What it forbids**: Never call `take_snapshot` to scrape PageSpeed Insights scores or click UI tabs to inspect the second device form factor.

### 2. Reload the server-rendered report URL before reading variables
- **Rule**: When starting a browser audit on `/analysis?url=...`, wait (`15 to 30 seconds`, bounded to `90 seconds` max) for the address bar to update to `/analysis/<domain-slug>/<report-id>`, then run a full navigation (`navigate_page`) to that report URL before reading `window.__LIGHTHOUSE_*_JSON__`.
- **Why it holds**: When an interactive run finishes, the single-page app (`SPA`) updates the URL with `history.pushState` and renders from client memory. The server only writes `window.__LIGHTHOUSE_MOBILE_JSON__` and `window.__LIGHTHOUSE_DESKTOP_JSON__` on a fresh `SSR` document request.
- **What it forbids**: Never poll indefinitely past `90 seconds`, and never attempt to bypass an anti-bot or `CAPTCHA` gate; stop and report upstream error banners or access blocks directly.

### 3. Separate CrUX field Core Web Vitals from lab proxies
- **Rule**: Inspect both `CrUX` real-user 28-day `p75` field metrics (`LCP`, `INP`, and `CLS` inside `loadingExperience` and `originLoadingExperience`) and Lighthouse lab diagnostics. Split every `LCP` (`Largest Contentful Paint`) issue into its four phases (`timeToFirstByte`, `resourceLoadDelay`, `resourceLoadDuration`, `elementRenderDelay`) from `lcp-breakdown-insight` before changing code.
- **Why it holds**: `INP` (`Interaction to Next Paint`) is a Core Web Vital measured in field `CrUX` data, whereas synthetic lab runs report `TBT` (`Total Blocking Time`) as its main-thread proxy alongside `FCP` and Speed Index (`SI`). Shrinking an image file only lowers `resourceLoadDuration`, doing nothing when late discovery (`resourceLoadDelay`) or script work (`elementRenderDelay`) drives `LCP`.
- **What it forbids**: Never re-encode images or tune caching before confirming whether `resourceLoadDuration` or `timeToFirstByte` dominates `LCP`.

### 4. Match image dimensions to the painted CSS box
- **Rule**: Supply responsive `srcset` and `sizes` variants so delivered pixel dimensions match the painted CSS box (`boundingRect.width * dpr`).
- **Why it holds**: `image-delivery-insight` flags `wastedBytes` whenever intrinsic image dimensions (`naturalWidth * naturalHeight`) overshoot the rendered CSS box. Using `object-fit: cover` is fine when paired with explicit `width` and `height` attributes and responsive image candidates close to the rendered box; leaving `sizes="100vw"` on multi-column grids forces browsers to fetch oversized files.
- **What it forbids**: Never ship full-resolution source files relying solely on `object-fit: cover` to crop them down, and never set `loading="lazy"` or `decoding="async"` on the hero `LCP` image.

### 5. Keep pre-LCP network and main-thread work minimal
- **Rule**: Keep the pre-`LCP` window clear of blocking stylesheets, sync scripts, non-critical `fetch` or `XHR` requests, and forced layout reads after DOM writes.
- **Why it holds**: Background requests compete for connections and trigger extra `CORS` preflight `OPTIONS` hops when using non-simple headers like `Content-Type: application/json`, while sync scripts and layout thrashing delay painting even after bytes arrive (`elementRenderDelay`) and degrade `TBT` and `INP`.
- **What it forbids**: Never trigger analytics hydration bursts before `window.load` and `requestAnimationFrame`, and never read `offsetWidth` or `getBoundingClientRect` right after DOM mutations during initial load.

---

## End-to-end workflow

```mermaid
flowchart LR
    A["1. Live URL or saved report"] --> B["2a. Live URL: call PSI v5 API"]
    A --> C["2b. Saved URL: load SSR report"]
    B --> D["3. Extract CrUX field and lab JSON"]
    C --> D
    D --> E["4. Inspect LCP phases, INP/TBT, CLS, assets"]
```

### Path A: Audit a live URL from the CLI

Query `mobile` and `desktop` results with `curl` and `jq` (set `PAGESPEED_API_KEY` for higher quota, or omit it for unauthenticated calls):

```bash
TARGET_URL="https://example.com/"
for strategy in mobile desktop; do
  curl -fsSL --max-time 90 -G "https://www.googleapis.com/pagespeedonline/v5/runPagespeed" \
    --data-urlencode "url=${TARGET_URL}" \
    -d "strategy=${strategy}" \
    -d "category=performance" -d "category=accessibility" -d "category=best-practices" -d "category=seo" \
    ${PAGESPEED_API_KEY:+-d "key=${PAGESPEED_API_KEY}"} | jq '{
      strategy: "'"$strategy"'",
      crux_overall: .loadingExperience.overall_category,
      crux_p75: {
        LCP_ms: .loadingExperience.metrics.LARGEST_CONTENTFUL_PAINT_MS.percentile,
        INP_ms: .loadingExperience.metrics.INTERACTION_TO_NEXT_PAINT.percentile,
        CLS: .loadingExperience.metrics.CUMULATIVE_LAYOUT_SHIFT_SCORE.percentile
      },
      scores: (.lighthouseResult.categories | with_entries(.value = (if .value.score == null then null else (.value.score * 100 | round) end))),
      lab: {
        FCP: .lighthouseResult.audits["first-contentful-paint"].displayValue,
        LCP: .lighthouseResult.audits["largest-contentful-paint"].displayValue,
        TBT: .lighthouseResult.audits["total-blocking-time"].displayValue,
        CLS: .lighthouseResult.audits["cumulative-layout-shift"].displayValue,
        SI: .lighthouseResult.audits["speed-index"].displayValue
      },
      failing: [.lighthouseResult.audits | to_entries[] | select(.value.score != null and .value.score < 1 and .value.scoreDisplayMode != "informative") | {id: .key, score: .value.score, value: .value.displayValue}]
    }'
done
```

### Path B: Read saved reports from `pagespeed.web.dev`

Use browser tools (`navigate_page`, `evaluate_script`) when inspecting shared `pagespeed.web.dev` report URLs:

1. **Saved report URL** (`https://pagespeed.web.dev/analysis/<domain-slug>/<report-id>`): Open directly and extract data right away.
2. **Start a live browser audit**: Open `https://pagespeed.web.dev/analysis?url=<encoded-url>`, wait (`15 to 30 seconds`, `90 seconds` max) until `window.location.pathname` matches `/^\/analysis\/[^/]+\/[^/]+/` (stopping on error alerts or anti-bot gates), then call `navigate_page` on the exact `window.location.href` permalink so the server injects `window.__LIGHTHOUSE_MOBILE_JSON__` and `window.__LIGHTHOUSE_DESKTOP_JSON__`.
3. **Extract scorecard and failing audits**: Load [`references/browser_extract.js`](references/browser_extract.js) and run `extractScorecard` (for CrUX field metrics, category scores, lab timings, and failing audit IDs) or `inspectFailingAudits` (for LCP breakdown, render-blocking resources, image delivery, long tasks, forced reflow, and CLS culprits) inside `evaluate_script`.

---

## Audit reference table

| Audit ID | Signal | Fix pattern |
| :--- | :--- | :--- |
| `lcp-breakdown-insight` | Splits `LCP` into `timeToFirstByte`, `resourceLoadDelay`, `resourceLoadDuration`, and `elementRenderDelay`, and identifies the `LCP` DOM node. | **High `resourceLoadDelay`**: Fetch the hero asset early via `<link rel="preload" as="image" imagesrcset="..." imagesizes="..." fetchpriority="high">` in `<head>`. **High `elementRenderDelay`**: Inline critical CSS, drop `decoding="async"` on the hero `<img>`, and defer third-party scripts. |
| `image-delivery-insight` | Lists oversized images with `totalBytes`, `wastedBytes`, `boundingRect` vs. natural dimensions, and `subItems`. | Serve `AVIF` or `WebP` candidates, match crop aspect ratio with responsive `srcset` and `sizes`, and pair `object-fit: cover` with sized image variants. |
| `render-blocking-insight` | Lists `<link rel="stylesheet">` or sync `<script>` tags in `<head>` blocking `FCP` and `LCP`. | Inline above-the-fold CSS inside `<style>`, defer secondary stylesheets, and add `defer` or `type="module"` to scripts. |
| `network-dependency-tree-insight` | Shows critical request chains and missing `preconnect` hints triggered before `LCP`. | Move non-essential `fetch` or `XHR` requests after `window.load` and `requestAnimationFrame`. Avoid custom headers that trigger `CORS` preflight `OPTIONS` requests. |
| `long-tasks` | Reports main-thread tasks above `50 ms` driving `TBT` and field `INP` delays. | Yield to the main thread (`scheduler.yield()`), split large event handlers, and strip unused JavaScript bundles (`unused-javascript`). |
| `forced-reflow-insight` | Reports exact JS functions, URLs, and lines reading geometry after DOM mutations. | Batch layout reads before DOM writes inside `requestAnimationFrame`. |
| `inspector-issues` | Lists DevTools issues such as lazy-loaded hero images or missing `<img>` dimensions affecting `CLS`. | Never use `loading="lazy"` on initial-viewport images; set explicit `width` and `height` attributes on every `<img>`. |

---

## Local pre-release checks

Before deploying fixes to test again on PageSpeed Insights, check changes against your local development server (`http://localhost:<port>/`):

1. Run a local `lighthouse_audit` (`mode: "navigation"`, `device: "mobile"` and `"desktop"`) to confirm score gains and catch regressions.
2. Check via `evaluate_script` that visible `<img>` elements have `naturalWidth` close to `clientWidth * window.devicePixelRatio`, the `LCP` node uses `fetchpriority="high"` without `loading="lazy"`, and `<head>` leaves zero blocking scripts.
