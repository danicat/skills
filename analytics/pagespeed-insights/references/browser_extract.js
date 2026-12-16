// Browser extraction helpers for pagespeed.web.dev/analysis/<slug>/<id> SSR permalinks.
// Run inside evaluate_script after a fresh server navigation to the report permalink.

// 1. Extract CrUX field metrics and Lighthouse lab scorecard (Mobile + Desktop)
const extractScorecard = () => {
  const mRaw = window.__LIGHTHOUSE_MOBILE_JSON__;
  const dRaw = window.__LIGHTHOUSE_DESKTOP_JSON__;
  if (!mRaw && !dRaw) {
    throw new Error(
      'Missing window.__LIGHTHOUSE_*_JSON__: reload the /analysis/<slug>/<id> URL from the server first.'
    );
  }

  const pickCrux = (exp) => {
    if (!exp) return null;
    const m = exp.metrics || {};
    return {
      overallCategory: exp.overall_category || null,
      p75: {
        LCP_ms: m.LARGEST_CONTENTFUL_PAINT_MS?.percentile ?? null,
        INP_ms: m.INTERACTION_TO_NEXT_PAINT?.percentile ?? null,
        CLS: m.CUMULATIVE_LAYOUT_SHIFT_SCORE?.percentile ?? null,
        FCP_ms: m.FIRST_CONTENTFUL_PAINT_MS?.percentile ?? null,
        TTFB_ms: m.EXPERIMENTAL_TIME_TO_FIRST_BYTE?.percentile ?? null,
      },
    };
  };

  const extractSummary = (raw) => {
    if (!raw) return null;
    const lhr = raw.lighthouseResult || raw;
    if (!lhr || !lhr.categories) {
      throw new Error('Invalid LHR structure on SSR global: missing categories.');
    }
    const scores = Object.fromEntries(
      Object.entries(lhr.categories).map(([k, v]) => [
        k,
        v.score === null || v.score === undefined ? null : Math.round(v.score * 100),
      ])
    );
    const labMetrics = {
      FCP: lhr.audits['first-contentful-paint']?.displayValue ?? null,
      LCP: lhr.audits['largest-contentful-paint']?.displayValue ?? null,
      TBT: lhr.audits['total-blocking-time']?.displayValue ?? null,
      CLS: lhr.audits['cumulative-layout-shift']?.displayValue ?? null,
      SI: lhr.audits['speed-index']?.displayValue ?? null,
    };
    const failingAudits = Object.entries(lhr.audits)
      .filter(([, a]) => a.score !== null && a.score < 1 && a.scoreDisplayMode !== 'informative')
      .map(([id, a]) => ({
        id,
        title: a.title,
        score: a.score,
        displayValue: a.displayValue,
      }));
    return {
      fetchTime: lhr.fetchTime,
      cruxField: pickCrux(raw.loadingExperience),
      originCruxField: pickCrux(raw.originLoadingExperience),
      scores,
      labMetrics,
      failingAudits,
    };
  };

  return {
    url: window.location.href,
    mobile: extractSummary(mRaw),
    desktop: extractSummary(dRaw),
  };
};

// 2. Inspect failing lab audits in depth (Mobile by default; swap to __LIGHTHOUSE_DESKTOP_JSON__ for Desktop)
const inspectFailingAudits = () => {
  const raw = window.__LIGHTHOUSE_MOBILE_JSON__;
  const lhr = raw?.lighthouseResult || raw;
  if (!lhr || !lhr.audits) {
    throw new Error('Missing window.__LIGHTHOUSE_MOBILE_JSON__: reload the SSR permalink first.');
  }
  const pick = (id) => {
    const a = lhr.audits[id];
    if (!a) return null;
    return {
      score: a.score,
      displayValue: a.displayValue,
      description: a.description,
      details: a.details,
    };
  };

  return {
    lcpBreakdown: pick('lcp-breakdown-insight'),
    lcpDiscovery: pick('lcp-discovery-insight'),
    rawTimings: lhr.audits['metrics']?.details?.items?.[0] ?? null,
    renderBlocking: pick('render-blocking-insight'),
    networkTree: pick('network-dependency-tree-insight'),
    imageDelivery: pick('image-delivery-insight'),
    unusedJs: pick('unused-javascript'),
    longTasks: pick('long-tasks'),
    forcedReflow: pick('forced-reflow-insight'),
    clsCulprits: pick('cls-culprits-insight'),
    colorContrast: pick('color-contrast'),
    inspectorIssues: pick('inspector-issues'),
  };
};
