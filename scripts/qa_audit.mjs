/**
 * Copyright 2026 Daniela Petruzalek
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import crypto from 'crypto';
import fs from 'fs';
import path from 'path';
import vm from 'vm';
import { fileURLToPath } from 'url';
import { CATEGORIES, verifyHugoModuleMounts } from './categories.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const SITE_DIR = path.resolve(ROOT_DIR, '_site');

export function runAudit() {
  console.log('\n========================================');
  console.log('=== QA AUDIT & LINK INTEGRITY REPORT ===');
  console.log('========================================\n');

  function getAllFiles(dir, exts = []) {
    let results = [];
    if (!fs.existsSync(dir)) return results;
    const list = fs.readdirSync(dir);
    for (const file of list) {
      const fullPath = path.resolve(dir, file);
      const stat = fs.statSync(fullPath);
      if (stat && stat.isDirectory()) {
        if (file !== 'node_modules' && file !== '.git') {
          results = results.concat(getAllFiles(fullPath, exts));
        }
      } else {
        if (exts.length === 0 || exts.some(ext => file.endsWith(ext))) {
          results.push(fullPath);
        }
      }
    }
    return results;
  }

  const allSiteFiles = getAllFiles(SITE_DIR);
  const exactSiteFiles = new Set(allSiteFiles);
  function existsExactFile(p) {
    return exactSiteFiles.has(path.resolve(p));
  }
  function existsExactTarget(targetPath) {
    const abs = path.resolve(targetPath);
    return (
      exactSiteFiles.has(abs) ||
      exactSiteFiles.has(abs + '.html') ||
      exactSiteFiles.has(path.join(abs, 'index.html'))
    );
  }

  const htmlFiles = allSiteFiles.filter(f => f.endsWith('.html'));
  const mdFiles = getAllFiles(ROOT_DIR, ['.md']).filter(
    f => !f.includes('/_site/') && !f.includes('/public/') && !f.includes('/themes/') && !f.includes('/static/')
  );

  let htmlErrors = [];
  let mdErrors = [];
  let assetErrors = [];
  let warnings = [];
  let uiIssues = [];

  // 1. Root Assets & Agent Discovery Manifests
  const requiredRootAssets = [
    'CNAME',
    'index.html',
    'index.md',
    '404.html',
    'llms.txt',
    'llms-full.txt',
    'sitemap.xml',
    'robots.txt',
    '.well-known/agent-skills/index.json',
    '.well-known/ai-catalog.json',
    '.well-known/api-catalog',
    '.well-known/api-catalog.json',
  ];
  for (const asset of requiredRootAssets) {
    if (!existsExactFile(path.join(SITE_DIR, asset))) {
      assetErrors.push(`[Root Asset Missing] Missing required site asset: _site/${asset}`);
    }
  }
  if (existsExactFile(path.join(SITE_DIR, 'catalog.json'))) {
    assetErrors.push('[Deprecated Asset Present] Deprecated _site/catalog.json must not be emitted');
  }

  // Validate RFC v0.2.0 Discovery Index and Archive/Skill-MD Artifacts
  const discoveryIndexPath = path.join(SITE_DIR, '.well-known/agent-skills/index.json');
  if (existsExactFile(discoveryIndexPath)) {
    try {
      const discoveryIndex = JSON.parse(fs.readFileSync(discoveryIndexPath, 'utf-8'));
      const allowedTop = new Set(['$schema', 'skills']);
      for (const k of Object.keys(discoveryIndex)) {
        if (!allowedTop.has(k)) {
          assetErrors.push(`[Discovery RFC Violation] Unexpected top-level key "${k}" in .well-known/agent-skills/index.json`);
        }
      }
      const allowedSkillKeys = new Set(['name', 'type', 'description', 'url', 'digest']);
      for (const s of discoveryIndex.skills || []) {
        for (const k of Object.keys(s)) {
          if (!allowedSkillKeys.has(k)) {
            assetErrors.push(`[Discovery RFC Violation] Skill "${s.name}" has unexpected property "${k}"`);
          }
        }
        let artifactPath;
        if (s.type === 'archive' || s.type === 'skill-md') {
          const relUrl = s.url.replace('https://skills.danicat.dev/', '');
          artifactPath = path.join(SITE_DIR, relUrl);
        }
        if (!artifactPath || !existsExactFile(artifactPath)) {
          assetErrors.push(`[Discovery Artifact 404] Skill "${s.name}" (${s.type}) artifact missing at ${artifactPath}`);
        } else {
          const actualDigest = 'sha256:' + crypto.createHash('sha256').update(fs.readFileSync(artifactPath)).digest('hex');
          if (actualDigest !== s.digest) {
            assetErrors.push(`[Discovery Digest Mismatch] Skill "${s.name}" expected ${s.digest}, got ${actualDigest}`);
          }
        }
      }
    } catch (err) {
      assetErrors.push(`[Discovery Index Parse Error] ${err.message}`);
    }
  }

  // 1b. Agent Readiness & Manifest Validation
  const robotsTxtPath = path.join(SITE_DIR, 'robots.txt');
  if (existsExactFile(robotsTxtPath)) {
    const robotsTxt = fs.readFileSync(robotsTxtPath, 'utf-8');
    if (robotsTxt.includes('Sitemap: https://skills.danicat.dev/llms.txt')) {
      assetErrors.push('[Agent Readiness] _site/robots.txt must not declare llms.txt as an XML Sitemap');
    }
    if (!robotsTxt.includes('Agentmap: https://skills.danicat.dev/.well-known/ai-catalog.json')) {
      assetErrors.push('[Agent Readiness] _site/robots.txt is missing Agentmap directive pointing to /.well-known/ai-catalog.json');
    }
  }

  const aiCatalogPath = path.join(SITE_DIR, '.well-known/ai-catalog.json');
  if (existsExactFile(aiCatalogPath)) {
    try {
      const aiCatalog = JSON.parse(fs.readFileSync(aiCatalogPath, 'utf-8'));
      if (aiCatalog.specVersion !== '1.0') {
        assetErrors.push('[Agent Readiness] .well-known/ai-catalog.json missing specVersion "1.0"');
      }
      if (aiCatalog.host?.identifier !== 'did:web:skills.danicat.dev') {
        assetErrors.push('[Agent Readiness] .well-known/ai-catalog.json missing valid host.identifier');
      }
      if (!Array.isArray(aiCatalog.entries) || aiCatalog.entries.length === 0) {
        assetErrors.push('[Agent Readiness] .well-known/ai-catalog.json entries array is empty');
      } else {
        for (const entry of aiCatalog.entries) {
          if (!entry.identifier?.startsWith('urn:air:skills.danicat.dev:') || !entry.url || !Array.isArray(entry.representativeQueries)) {
            assetErrors.push(`[Agent Readiness] Invalid ARD entry in .well-known/ai-catalog.json: ${entry.identifier || 'unknown'}`);
          }
        }
      }
    } catch (err) {
      assetErrors.push(`[Agent Readiness] Invalid JSON in .well-known/ai-catalog.json: ${err.message}`);
    }
  }

  const apiCatalogPath = path.join(SITE_DIR, '.well-known/api-catalog');
  if (existsExactFile(apiCatalogPath)) {
    try {
      const apiCatalog = JSON.parse(fs.readFileSync(apiCatalogPath, 'utf-8'));
      if (!Array.isArray(apiCatalog.linkset) || apiCatalog.linkset.length === 0) {
        assetErrors.push('[Agent Readiness] .well-known/api-catalog linkset array is empty');
      }
    } catch (err) {
      assetErrors.push(`[Agent Readiness] Invalid JSON in .well-known/api-catalog: ${err.message}`);
    }
  }

  const mountErrors = verifyHugoModuleMounts(ROOT_DIR);
  for (const err of mountErrors) {
    assetErrors.push(`[Category Mount Parity] ${err}`);
  }

  for (const cat of CATEGORIES) {
    if (!existsExactFile(path.join(SITE_DIR, cat, 'llms.txt'))) {
      assetErrors.push(`[Agent Readiness] Missing per-category llms.txt: _site/${cat}/llms.txt`);
    }
    if (!existsExactFile(path.join(SITE_DIR, cat, 'index.md'))) {
      assetErrors.push(`[Agent Readiness] Missing per-category index.md: _site/${cat}/index.md`);
    }
  }

  const homeHtmlPath = path.join(SITE_DIR, 'index.html');
  if (existsExactFile(homeHtmlPath)) {
    const homeHtml = fs.readFileSync(homeHtmlPath, 'utf-8');
    if (!homeHtml.includes('toolname="search_skills"') && !homeHtml.includes('toolname=search_skills')) {
      uiIssues.push('[WebMCP] _site/index.html is missing declarative toolname="search_skills" form attribute');
    }
    if (!homeHtml.includes('registerTool')) {
      uiIssues.push('[WebMCP] _site/index.html is missing imperative modelContext.registerTool registration');
    }
  }

  // 2. HTML Files
  let totalHtmlLinksChecked = 0;
  let totalHtmlAssetsChecked = 0;

  for (const file of htmlFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    const relFile = path.relative(SITE_DIR, file);

    // Verify Google Analytics G-8RHDQGEGZ2 is present on all non-redirect HTML pages
    if (!content.includes('http-equiv="refresh"') && !content.includes('http-equiv=refresh')) {
      if (!content.includes('googletagmanager.com/gtag/js?id=G-8RHDQGEGZ2')) {
        uiIssues.push(`[Analytics Missing] In ${relFile}: Google Analytics (G-8RHDQGEGZ2) script tag is missing`);
      }
    }

    // Check <a href="...">
    const aHrefRegex = /<a\s+[^>]*?href=["']([^"']+)["'][^>]*?>/gi;
    let match;
    while ((match = aHrefRegex.exec(content)) !== null) {
      totalHtmlLinksChecked++;
      const href = match[1];

      if (href.startsWith('mailto:') || href.startsWith('tel:') || href.startsWith('javascript:') || href.startsWith('sidecar:')) {
        continue;
      }
      if (href.startsWith('http://') || href.startsWith('https://')) {
        if (href.startsWith('https://skills.danicat.dev/')) {
          const urlPath = href.replace('https://skills.danicat.dev/', '').split('#')[0].split('?')[0];
          const targetPath = path.resolve(SITE_DIR, urlPath);
          if (!existsExactTarget(targetPath)) {
            htmlErrors.push(`[HTML Link 404] In ${relFile}: absolute site link "${href}" does not exist on disk`);
          }
        }
        continue;
      }

      if (href.startsWith('#')) {
        const anchorId = href.substring(1);
        if (anchorId) {
          const idRegex = new RegExp(`id=["']${anchorId}["']|name=["']${anchorId}["']`, 'i');
          if (!idRegex.test(content)) {
            warnings.push(`[HTML Anchor Warning] In ${relFile}: anchor #${anchorId} not found in file`);
          }
        }
        continue;
      }

      const [urlPath, anchor] = href.split('#');
      const cleanUrl = urlPath.split('?')[0];

      if (!cleanUrl && anchor) {
        continue;
      }

      let resolvedPath;
      if (cleanUrl.startsWith('/')) {
        resolvedPath = path.resolve(SITE_DIR, '.' + cleanUrl);
      } else {
        resolvedPath = path.resolve(path.dirname(file), cleanUrl);
      }

      const exists = existsExactTarget(resolvedPath);

      if (!exists) {
        htmlErrors.push(`[HTML Link 404] In ${relFile}: link "${href}" -> resolved to non-existent "${path.relative(SITE_DIR, resolvedPath)}"`);
      }
    }

    // Check <link href="...">
    const linkTagRegex = /<link\s+[^>]*?href=["']([^"']+)["'][^>]*?>/gi;
    while ((match = linkTagRegex.exec(content)) !== null) {
      totalHtmlAssetsChecked++;
      const href = match[1];
      if (href.startsWith('http://') || href.startsWith('https://') || href.startsWith('//')) {
        continue;
      }
      const cleanUrl = href.split('?')[0];
      let resolvedPath = cleanUrl.startsWith('/') ? path.resolve(SITE_DIR, '.' + cleanUrl) : path.resolve(path.dirname(file), cleanUrl);
      if (!existsExactFile(resolvedPath)) {
        assetErrors.push(`[HTML Asset 404] In ${relFile}: <link> stylesheet/icon "${href}" does not exist`);
      }
    }

    // Check <script src="...">
    const scriptTagRegex = /<script\s+[^>]*?src=["']([^"']+)["'][^>]*?>/gi;
    while ((match = scriptTagRegex.exec(content)) !== null) {
      totalHtmlAssetsChecked++;
      const src = match[1];
      if (src.startsWith('http://') || src.startsWith('https://') || src.startsWith('//')) {
        continue;
      }
      const cleanUrl = src.split('?')[0];
      let resolvedPath = cleanUrl.startsWith('/') ? path.resolve(SITE_DIR, '.' + cleanUrl) : path.resolve(path.dirname(file), cleanUrl);
      if (!existsExactFile(resolvedPath)) {
        assetErrors.push(`[HTML Asset 404] In ${relFile}: <script> "${src}" does not exist`);
      }
    }

    // Check <img src="...">
    const imgTagRegex = /<img\s+[^>]*?src=["']([^"']+)["'][^>]*?>/gi;
    while ((match = imgTagRegex.exec(content)) !== null) {
      totalHtmlAssetsChecked++;
      const src = match[1];
      if (src.startsWith('data:') || src.startsWith('http://') || src.startsWith('https://')) {
        continue;
      }
      const cleanUrl = src.split('?')[0];
      let resolvedPath = cleanUrl.startsWith('/') ? path.resolve(SITE_DIR, '.' + cleanUrl) : path.resolve(path.dirname(file), cleanUrl);
      if (!existsExactFile(resolvedPath)) {
        assetErrors.push(`[HTML Asset 404] In ${relFile}: <img> "${src}" does not exist`);
      }
    }

    // Check <meta property="og:image" content="...">
    const ogImgRegex = /<meta\s+[^>]*?property=["']og:image["'][^>]*?content=["']([^"']+)["'][^>]*?>/gi;
    while ((match = ogImgRegex.exec(content)) !== null) {
      totalHtmlAssetsChecked++;
      const contentVal = match[1];
      if (contentVal.startsWith('https://skills.danicat.dev/')) {
        const assetPath = contentVal.replace('https://skills.danicat.dev/', '').split('?')[0];
        const resolvedPath = path.resolve(SITE_DIR, assetPath);
        if (!existsExactFile(resolvedPath)) {
          assetErrors.push(`[HTML og:image 404] In ${relFile}: og:image "${contentVal}" does not exist on disk`);
        }
      }
    }

    // UI Interactivity Checks
    if (content.includes('id="themeToggle"')) {
      if (!content.includes('themeToggle') || (!content.includes('localStorage.getItem(\'appearance\')') && !content.includes('localStorage.getItem(\'theme\')'))) {
        uiIssues.push(`[UI Theme Toggle] In ${relFile}: #themeToggle present but script logic incomplete`);
      }
    }

    if (content.includes('class="install-tabs"')) {
      if (!content.includes('function switchInstallTab')) {
        uiIssues.push(`[UI Tab Switching] In ${relFile}: install-tabs present but switchInstallTab() missing`);
      }
    }

    if (content.includes('copy-install-btn') || content.includes('onclick="copyInstall(')) {
      if (!content.includes('function copyInstall') && !content.includes('copyInstall(')) {
        uiIssues.push(`[UI Copy Button] In ${relFile}: copy-install-btn present but copyInstall logic missing`);
      }
    }

    if (content.includes('class="copy-code-btn"')) {
      if (!content.includes('function copySnippet') && !content.includes('navigator.clipboard.writeText')) {
        uiIssues.push(`[UI Copy Snippet] In ${relFile}: copy-code-btn present but copySnippet logic missing`);
      }
    }

    // Inline JavaScript Syntax Validation
    const inlineScriptRegex = /<script(?![^>]*?src=)([^>]*?)>([\s\S]*?)<\/script>/gi;
    let scriptMatch;
    while ((scriptMatch = inlineScriptRegex.exec(content)) !== null) {
      const tagAttrs = scriptMatch[1] || '';
      const scriptCode = scriptMatch[2].trim();
      if (!scriptCode || tagAttrs.includes('application/ld+json') || tagAttrs.includes('application/json') || tagAttrs.includes('speculationrules')) continue;
      try {
        const codeToTest = tagAttrs.includes('module')
          ? scriptCode.replace(/import\s+[\s\S]*?from\s+['"][^'"]+['"];?/g, '// import')
          : scriptCode;
        new vm.Script(codeToTest);
      } catch (err) {
        uiIssues.push(`[JS Syntax Error] In ${relFile}: Inline script syntax error: ${err.message}`);
      }
    }
  }

  // 3. Markdown Files
  let totalMdLinksChecked = 0;

  for (const file of mdFiles) {
    const content = fs.readFileSync(file, 'utf-8');
    const relFile = path.relative(ROOT_DIR, file);
    const proseContent = content.replace(/```[\s\S]*?```/g, '').replace(/`[^`\n]+`/g, '');

    const mdLinkRegex = /\[([^\]]*?)\]\(([^)]+)\)/g;
    let match;
    while ((match = mdLinkRegex.exec(proseContent)) !== null) {
      totalMdLinksChecked++;
      const label = match[1];
      const url = match[2].trim();

      if (url.includes('<em>') || url.includes('</em>') || url.includes('<strong>')) {
        mdErrors.push(`[Markdown Corrupted Link] In ${relFile}: link url "${url}" contains HTML tag (e.g. <em>)`);
      }

      if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('mailto:') || url.startsWith('conversation:') || url.startsWith('file:') || url.startsWith('sidecar:')) {
        continue;
      }

      // Template shortcodes or special doc placeholders
      if (url.includes('{{<') || url.startsWith('...') || url === '#') {
        continue;
      }

      if (url.startsWith('#')) {
        continue;
      }

      const cleanUrl = url.split('#')[0].split('?')[0];
      if (!cleanUrl) continue;

      const resolvedPath = cleanUrl.startsWith('/') ? path.resolve(ROOT_DIR, '.' + cleanUrl) : path.resolve(path.dirname(file), cleanUrl);

      if (!fs.existsSync(resolvedPath)) {
        mdErrors.push(`[Markdown Link 404] In ${relFile}: link [${label}](${url}) -> "${path.relative(ROOT_DIR, resolvedPath)}" does not exist`);
      }
    }

    const rawHtmlTagRegex = /<a\s+[^>]*?href=["']([^"']+)["'][^>]*?>/gi;
    while ((match = rawHtmlTagRegex.exec(content)) !== null) {
      totalMdLinksChecked++;
      const href = match[1];
      if (href.includes('<em>') || href.includes('</em>')) {
        mdErrors.push(`[Markdown Corrupted HTML Tag] In ${relFile}: <a href="${href}"> contains <em> tag`);
      }
    }
  }

  console.log(`Verified ${totalHtmlLinksChecked} HTML links across ${htmlFiles.length} HTML files.`);
  console.log(`Verified ${totalHtmlAssetsChecked} static asset references across ${htmlFiles.length} HTML files.`);
  console.log(`Verified ${totalMdLinksChecked} Markdown links across ${mdFiles.length} source markdown files.`);

  console.log('\n=== SUMMARY BREAKDOWN ===');
  console.log(`HTML Link Errors (404s): ${htmlErrors.length}`);
  console.log(`Asset Errors (404 stylesheets/scripts/images): ${assetErrors.length}`);
  console.log(`Markdown Link Errors (404 / corrupted <em>): ${mdErrors.length}`);
  console.log(`UI Issues: ${uiIssues.length}`);
  console.log(`Anchor Warnings: ${warnings.length}`);

  if (htmlErrors.length > 0) {
    console.log(`\n--- HTML LINK ERRORS (${htmlErrors.length}) ---`);
    htmlErrors.slice(0, 30).forEach((e, i) => console.log(`${i + 1}. ${e}`));
    if (htmlErrors.length > 30) console.log(`... and ${htmlErrors.length - 30} more HTML link errors.`);
  }

  if (assetErrors.length > 0) {
    console.log(`\n--- ASSET ERRORS (${assetErrors.length}) ---`);
    assetErrors.forEach((e, i) => console.log(`${i + 1}. ${e}`));
  }

  if (mdErrors.length > 0) {
    console.log(`\n--- MARKDOWN LINK ERRORS (${mdErrors.length}) ---`);
    mdErrors.slice(0, 30).forEach((e, i) => console.log(`${i + 1}. ${e}`));
    if (mdErrors.length > 30) console.log(`... and ${mdErrors.length - 30} more Markdown link errors.`);
  }

  if (uiIssues.length > 0) {
    console.log(`\n--- UI ISSUES (${uiIssues.length}) ---`);
    uiIssues.slice(0, 30).forEach((e, i) => console.log(`${i + 1}. ${e}`));
    if (uiIssues.length > 30) console.log(`... and ${uiIssues.length - 30} more UI issues.`);
  }

  if (htmlErrors.length === 0 && assetErrors.length === 0 && mdErrors.length === 0 && uiIssues.length === 0) {
    console.log('\n✓ ZERO 404s, ZERO BROKEN ASSETS, ZERO BROKEN LINKS, ALL UI SCRIPTS PASSING!');
  }

  return { htmlErrors, assetErrors, mdErrors, warnings, uiIssues, htmlFilesCount: htmlFiles.length, mdFilesCount: mdFiles.length };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const res = runAudit();
  if (
    res.htmlErrors.length > 0 ||
    res.assetErrors.length > 0 ||
    res.mdErrors.length > 0 ||
    res.uiIssues.length > 0 ||
    res.warnings.length > 0
  ) {
    process.exit(1);
  }
}

