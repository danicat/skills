#!/usr/bin/env node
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

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { loadCategoryConfig } from './categories.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');

const SCHEMA_URI = 'https://schemas.agentskills.io/discovery/0.2.0/schema.json';
const BASE_URL = 'https://skills.danicat.dev';

function readRequiredJson(rootDir, relPath) {
  const fullPath = path.join(rootDir, relPath);
  if (!fs.existsSync(fullPath)) {
    throw new Error(`[Fail-Fast] Required data file missing: ${relPath}`);
  }
  return JSON.parse(fs.readFileSync(fullPath, 'utf8'));
}

export function writeFileAtomic(destPath, content) {
  const dir = path.dirname(destPath);
  fs.mkdirSync(dir, { recursive: true });
  const tmpPath = path.join(
    dir,
    `.${path.basename(destPath)}.tmp-${process.pid}-${crypto.randomBytes(6).toString('hex')}`
  );
  try {
    fs.writeFileSync(tmpPath, content);
    fs.renameSync(tmpPath, destPath);
  } catch (err) {
    try {
      fs.unlinkSync(tmpPath);
    } catch {
      // ignore cleanup error
    }
    throw err;
  }
}

function parseFrontmatterStrict(rawContent, relPath) {
  const match = rawContent.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) {
    throw new Error(`[Fail-Fast] Missing YAML frontmatter in ${relPath}`);
  }

  const rawYaml = match[1];
  const data = {};
  const lines = rawYaml.split(/\r?\n/);
  let currentKey = null;
  let inMetadata = false;
  const metadataObj = {};

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;

    if (line.startsWith('metadata:')) {
      inMetadata = true;
      currentKey = null;
      continue;
    }

    if (inMetadata) {
      if (/^\s{2,}[a-zA-Z0-9_-]+:/.test(line)) {
        const colonIdx = line.indexOf(':');
        const mKey = line.slice(0, colonIdx).trim();
        let mVal = line.slice(colonIdx + 1).trim();
        if (
          (mVal.startsWith('"') && mVal.endsWith('"')) ||
          (mVal.startsWith("'") && mVal.endsWith("'"))
        ) {
          mVal = mVal.slice(1, -1);
        }
        metadataObj[mKey] = mVal;
        continue;
      } else if (!line.startsWith(' ') && !line.startsWith('\t')) {
        inMetadata = false;
      }
    }

    if (!inMetadata) {
      const colonIdx = line.indexOf(':');
      if (colonIdx !== -1 && !line.startsWith(' ') && !line.startsWith('\t')) {
        const key = line.slice(0, colonIdx).trim();
        let val = line.slice(colonIdx + 1).trim();
        if (val === '>' || val === '|' || val === '>-' || val === '|-') {
          currentKey = key;
          data[key] = '';
          continue;
        }
        if (
          (val.startsWith('"') && val.endsWith('"')) ||
          (val.startsWith("'") && val.endsWith("'"))
        ) {
          val = val.slice(1, -1);
        }
        data[key] = val;
        currentKey = null;
      } else if (currentKey) {
        data[currentKey] = (data[currentKey] ? `${data[currentKey]} ` : '') + trimmed;
      }
    }
  }

  data.metadata = metadataObj;

  if (!data.name || !data.description || !data.license) {
    throw new Error(`[Fail-Fast] Missing required top-level frontmatter fields in ${relPath}`);
  }
  if (!data.metadata.category || !data.metadata.tags || !data.metadata.author || !data.metadata.version) {
    throw new Error(`[Fail-Fast] Missing required metadata fields in ${relPath}`);
  }

  return data;
}

function extractMarkdownBody(rawContent) {
  const norm = rawContent.replace(/\r\n/g, '\n');
  if (norm.startsWith('---\n')) {
    const trimmed = norm.slice(4);
    const parts = trimmed.split('\n---\n');
    if (parts.length > 1) {
      return parts.slice(1).join('\n---\n').trim();
    }
  }
  return norm.trim();
}

function buildRepresentativeQueries(skill) {
  const queries = [
    `load ${skill.name} skill instructions`,
    skill.description.length > 120 ? `${skill.description.slice(0, 117)}...` : skill.description,
  ];
  if (skill.tags && skill.tags.length > 0) {
    queries.push(`${skill.category} skill for ${skill.tags.slice(0, 3).join(', ')}`);
  }
  return queries;
}

/**
 * Recursively collects all files in a skill directory relative to skillDir,
 * sorted lexicographically for deterministic archive creation.
 */
function collectSkillFiles(skillDir, relPrefix = '') {
  const entries = fs.readdirSync(skillDir, { withFileTypes: true }).sort((a, b) =>
    a.name.localeCompare(b.name)
  );
  const files = [];
  for (const entry of entries) {
    if (entry.name === '.DS_Store' || entry.name.startsWith('.')) continue;
    const relPath = relPrefix ? `${relPrefix}/${entry.name}` : entry.name;
    const fullPath = path.join(skillDir, entry.name);
    if (entry.isDirectory()) {
      files.push(...collectSkillFiles(fullPath, relPath));
    } else if (entry.isFile()) {
      files.push({ relPath, fullPath });
    }
  }
  return files;
}

/**
 * Creates a deterministic POSIX USTAR tar header (512 bytes) with mtime=0, uid=0, gid=0.
 */
function createUstarHeader(relPath, size, mode) {
  const header = Buffer.alloc(512, 0);

  let name = relPath;
  let prefix = '';
  if (Buffer.byteLength(name, 'utf8') > 100) {
    const slashIdx = name.lastIndexOf('/');
    if (slashIdx === -1) {
      throw new Error(`[Fail-Fast] Tar entry filename exceeds 100 bytes: ${relPath}`);
    }
    prefix = name.slice(0, slashIdx);
    name = name.slice(slashIdx + 1);
    if (Buffer.byteLength(name, 'utf8') > 100 || Buffer.byteLength(prefix, 'utf8') > 155) {
      throw new Error(`[Fail-Fast] Tar entry path exceeds USTAR limits: ${relPath}`);
    }
  }

  const writeOctal = (val, offset, length) => {
    const str = val.toString(8).padStart(length - 1, '0') + '\0';
    header.write(str, offset, length, 'ascii');
  };

  header.write(name, 0, 100, 'utf8');
  writeOctal(mode, 100, 8);
  writeOctal(0, 108, 8); // uid = 0
  writeOctal(0, 116, 8); // gid = 0
  writeOctal(size, 124, 12);
  writeOctal(0, 136, 12); // mtime = 0 (1970-01-01T00:00:00Z)
  header.fill(0x20, 148, 156); // checksum placeholder (8 spaces)
  header.write('0', 156, 1, 'ascii'); // typeflag = '0' (regular file)
  header.write('ustar\0', 257, 6, 'ascii');
  header.write('00', 263, 2, 'ascii');
  header.write('root', 265, 32, 'ascii');
  header.write('root', 297, 32, 'ascii');
  if (prefix) {
    header.write(prefix, 345, 155, 'utf8');
  }

  let chksum = 0;
  for (let i = 0; i < 512; i++) {
    chksum += header[i];
  }
  const chkStr = chksum.toString(8).padStart(6, '0') + '\0 ';
  header.write(chkStr, 148, 8, 'ascii');

  return header;
}

/**
 * Builds a deterministic .tar.gz buffer (gzip OS byte = 3 Unix, mtime = 0).
 */
function buildDeterministicTarGz(files) {
  const blocks = [];
  for (const file of files) {
    const content = fs.readFileSync(file.fullPath);
    const isExecutable = file.relPath.startsWith('scripts/') && /\.(sh|py|mjs|js)$/.test(file.relPath);
    const mode = isExecutable ? 0o755 : 0o644;
    const header = createUstarHeader(file.relPath, content.length, mode);
    blocks.push(header);
    blocks.push(content);
    const remainder = content.length % 512;
    if (remainder !== 0) {
      blocks.push(Buffer.alloc(512 - remainder, 0));
    }
  }
  // End-of-archive marker: two 512-byte zero blocks
  blocks.push(Buffer.alloc(1024, 0));

  const tarBuffer = Buffer.concat(blocks);
  const gzBuffer = zlib.gzipSync(tarBuffer, { level: 9 });
  // Zero out gzip header mtime (bytes 4..7) and normalize OS byte (byte 9 = 3 for Unix)
  gzBuffer[4] = 0;
  gzBuffer[5] = 0;
  gzBuffer[6] = 0;
  gzBuffer[7] = 0;
  gzBuffer[9] = 3;
  return gzBuffer;
}

export function generateCatalog(rootDir = ROOT_DIR) {
  const { catalogCategories, categoryIds } = loadCategoryConfig(rootDir);
  const translations = readRequiredJson(rootDir, 'data/translations.json');
  const freshnessMap = readRequiredJson(rootDir, 'data/freshness.json');

  const enCategories = translations?.en?.categories;
  if (!enCategories) {
    throw new Error('[Fail-Fast] Missing en.categories in data/translations.json');
  }

  const categories = [];
  const discoverySkills = [];
  const richSkills = [];
  const skillBodies = new Map();
  const stagedArchives = new Map();
  let archiveCount = 0;
  let skillMdCount = 0;

  // Phase 1: Validate all inputs and build all artifacts in memory before touching disk.
  for (const catDef of catalogCategories) {
    const catTrans = enCategories[catDef.id];
    if (!catTrans || !catTrans.name || !catTrans.description) {
      throw new Error(`[Fail-Fast] Missing category translation metadata for "${catDef.id}"`);
    }

    categories.push({
      id: catDef.id,
      name: catTrans.name,
      emoji: catDef.emoji,
      description: catTrans.description,
    });

    const catDir = path.join(rootDir, catDef.id);
    if (!fs.existsSync(catDir)) {
      throw new Error(`[Fail-Fast] Category directory does not exist: ${catDef.id}`);
    }

    const skillFolders = fs
      .readdirSync(catDir, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name)
      .sort();

    for (const folder of skillFolders) {
      const skillDir = path.join(catDir, folder);
      const relSkillPath = `${catDef.id}/${folder}/SKILL.md`;
      const fullSkillPath = path.join(rootDir, relSkillPath);
      if (!fs.existsSync(fullSkillPath)) {
        continue;
      }

      const rawBytes = fs.readFileSync(fullSkillPath);
      const rawText = rawBytes.toString('utf8');
      const fm = parseFrontmatterStrict(rawText, relSkillPath);

      const tags = fm.metadata.tags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean);

      const skillId = fm.name.toLowerCase();
      if (!freshnessMap[skillId]) {
        throw new Error(
          `[Fail-Fast] Skill "${skillId}" is missing from data/freshness.json. Run: node scripts/update_freshness.mjs`
        );
      }

      const files = collectSkillFiles(skillDir);
      const isMultiFile = files.some((f) => f.relPath !== 'SKILL.md');
      const skillMdUrl = `${BASE_URL}/${catDef.id}/${folder}/SKILL.md`;

      let entryType;
      let entryUrl;
      let digestHex;

      if (isMultiFile) {
        entryType = 'archive';
        const archiveFileName = `${folder}.tar.gz`;
        entryUrl = `${BASE_URL}/.well-known/agent-skills/${archiveFileName}`;
        const archiveBuffer = buildDeterministicTarGz(files);
        digestHex = crypto.createHash('sha256').update(archiveBuffer).digest('hex');
        stagedArchives.set(archiveFileName, archiveBuffer);
        archiveCount++;
      } else {
        entryType = 'skill-md';
        entryUrl = skillMdUrl;
        digestHex = crypto.createHash('sha256').update(rawBytes).digest('hex');
        skillMdCount++;
      }

      // Strict Cloudflare Agent Skills Discovery RFC v0.2.0 entry (5 fields only)
      discoverySkills.push({
        name: fm.name,
        type: entryType,
        description: fm.description.trim(),
        url: entryUrl,
        digest: `sha256:${digestHex}`,
      });

      richSkills.push({
        name: fm.name,
        folder,
        type: entryType,
        description: fm.description.trim(),
        category: fm.metadata.category,
        tags,
        author: fm.metadata.author,
        version: fm.metadata.version,
        license: fm.license,
        url: skillMdUrl,
        discoveryUrl: entryUrl,
        digest: `sha256:${digestHex}`,
      });

      skillBodies.set(`${catDef.id}/${folder}`, {
        folder,
        rawText,
        markdownBody: extractMarkdownBody(rawText),
        detailUrl: `${BASE_URL}/${catDef.id}/${folder}/`,
        installCommand: `npx skills add danicat/skills --skill ${fm.name} -y`,
      });
    }
  }

  // Strict Cloudflare Agent Skills Discovery RFC v0.2.0 top-level object ($schema + skills only)
  const discoveryManifest = {
    $schema: SCHEMA_URI,
    skills: discoverySkills,
  };

  const indexJson = JSON.stringify(discoveryManifest, null, 2) + '\n';

  // Build llms.txt & root /index.md
  let llmsTxt = `# danicat/skills\n\n> A curated collection of specialized Agent Skills for coding, game development, generative media, writing, and standards.\n\n`;
  for (const cat of categories) {
    const catSkills = richSkills.filter((s) => s.category === cat.id);
    if (catSkills.length === 0) continue;
    llmsTxt += `## ${cat.name}\n\n`;
    for (const s of catSkills) {
      llmsTxt += `- [${s.name}](${s.url}): ${s.description}\n`;
    }
    llmsTxt += `\n`;
  }
  llmsTxt += `## Optional\n\n`;
  llmsTxt += `- [Full Instructions Catalog](${BASE_URL}/llms-full.txt): Complete bundle of all ${richSkills.length} skill instructions in a single file for large-context models.\n`;
  llmsTxt += `- [Agent Skills Discovery Index](${BASE_URL}/.well-known/agent-skills/index.json): RFC v0.2.0 well-known discovery index with SHA-256 digests.\n`;
  llmsTxt += `- [ARD Capability Manifest](${BASE_URL}/.well-known/ai-catalog.json): Agentic Resource Discovery (ARD) manifest with semantic representative queries.\n`;
  llmsTxt += `- [API Catalog](${BASE_URL}/.well-known/api-catalog): RFC 9727 linkset catalog of machine-readable endpoints.\n`;
  for (const cat of categories) {
    const catSkills = richSkills.filter((s) => s.category === cat.id);
    if (catSkills.length === 0) continue;
    llmsTxt += `- [${cat.name} Index](${BASE_URL}/${cat.id}/llms.txt): Directory-scoped \`llms.txt\` index for ${cat.name} skills.\n`;
  }

  // Build llms-full.txt
  let llmsFullTxt = `# danicat/skills (Full Instructions Catalog)\n\n> Complete collection of all Agent Skills.\n\n---\n`;
  for (const cat of categories) {
    const catSkills = richSkills
      .filter((s) => s.category === cat.id)
      .slice()
      .sort((a, b) => a.name.localeCompare(b.name));
    for (const s of catSkills) {
      const meta = skillBodies.get(`${cat.id}/${s.folder}`);
      llmsFullTxt += `\n# Skill: ${s.name} (${s.category})\n\n`;
      llmsFullTxt += `> ${s.description}\n\n`;
      llmsFullTxt += `**Web Page**: ${meta.detailUrl}\n`;
      llmsFullTxt += `**Source**: ${s.url}\n`;
      llmsFullTxt += `**Version**: ${s.version}\n`;
      llmsFullTxt += `**Digest**: ${s.digest}\n`;
      llmsFullTxt += `**Install**: \`${meta.installCommand}\`\n\n`;
      llmsFullTxt += `## Instructions\n\n${meta.markdownBody}\n\n---\n`;
    }
  }

  // Build ARD Capability Manifest (/.well-known/ai-catalog.json)
  const ardManifest = {
    specVersion: '1.0',
    host: {
      displayName: 'Danicat Agent Skills Catalog',
      identifier: 'did:web:skills.danicat.dev',
    },
    entries: [
      {
        identifier: 'urn:air:skills.danicat.dev:catalog:agent-skills',
        displayName: 'Danicat Agent Skills Discovery Index',
        type: 'application/json',
        url: `${BASE_URL}/.well-known/agent-skills/index.json`,
        representativeQueries: [
          'discover all available AI agent skills in danicat/skills',
          'list agent skill manifests and sha256 digests',
          `find ${[...categoryIds].sort().join(', ')} skills`,
        ],
      },
      ...richSkills.map((s) => ({
        identifier: `urn:air:skills.danicat.dev:skill:${s.name.toLowerCase()}`,
        displayName: `${s.name} (${s.category})`,
        type: 'text/markdown',
        url: s.url,
        representativeQueries: buildRepresentativeQueries(s),
      })),
    ],
  };
  const ardJson = JSON.stringify(ardManifest, null, 2) + '\n';

  // Build RFC 9727 API Catalog (/.well-known/api-catalog)
  const apiCatalogManifest = {
    linkset: [
      {
        anchor: `${BASE_URL}/.well-known/agent-skills/index.json`,
        'service-desc': [
          {
            href: SCHEMA_URI,
            type: 'application/schema+json',
          },
        ],
        'service-doc': [
          {
            href: `${BASE_URL}/llms.txt`,
            type: 'text/plain',
          },
        ],
      },
      {
        anchor: `${BASE_URL}/.well-known/ai-catalog.json`,
        'service-doc': [
          {
            href: `${BASE_URL}/llms.txt`,
            type: 'text/plain',
          },
        ],
      },
    ],
  };
  const apiCatalogJson = JSON.stringify(apiCatalogManifest, null, 2) + '\n';

  // Build per-category mirror outputs in memory before any disk write
  const mirrorWrites = [];
  for (const cat of categories) {
    const catSkills = richSkills.filter((s) => s.category === cat.id);
    if (catSkills.length === 0) continue;

    let catLlmsTxt = `# ${cat.name} — danicat/skills\n\n> ${cat.description}\n\n## Skills\n\n`;
    for (const s of catSkills) {
      catLlmsTxt += `- [${s.name}](${s.url}): ${s.description}\n`;
    }
    catLlmsTxt += `\n## Optional\n\n`;
    catLlmsTxt += `- [Root Catalog Index](${BASE_URL}/llms.txt): Main \`llms.txt\` directory across all categories.\n`;
    catLlmsTxt += `- [Full Instructions Catalog](${BASE_URL}/llms-full.txt): Complete bundle of all skill instructions.\n`;

    const staticCatDir = path.join(rootDir, 'static', cat.id);
    mirrorWrites.push({ destPath: path.join(staticCatDir, 'llms.txt'), content: catLlmsTxt });
    mirrorWrites.push({ destPath: path.join(staticCatDir, 'index.md'), content: catLlmsTxt });

    for (const s of catSkills) {
      const meta = skillBodies.get(`${cat.id}/${s.folder}`);
      mirrorWrites.push({
        destPath: path.join(staticCatDir, s.folder, 'index.md'),
        content: meta.rawText,
      });
    }
  }

  // Phase 2: Stage archives and discovery index on the same filesystem, then atomically swap into place.
  const wellKnownDir = path.join(rootDir, 'static', '.well-known', 'agent-skills');
  fs.mkdirSync(wellKnownDir, { recursive: true });
  const stagingDir = fs.mkdtempSync(path.join(wellKnownDir, '.staging-'));

  try {
    for (const [archiveFileName, archiveBuffer] of stagedArchives.entries()) {
      fs.writeFileSync(path.join(stagingDir, archiveFileName), archiveBuffer);
    }
    fs.writeFileSync(path.join(stagingDir, 'index.json'), indexJson, 'utf8');

    for (const archiveFileName of stagedArchives.keys()) {
      fs.renameSync(path.join(stagingDir, archiveFileName), path.join(wellKnownDir, archiveFileName));
    }
    fs.renameSync(path.join(stagingDir, 'index.json'), path.join(wellKnownDir, 'index.json'));

    // Prune stale .tar.gz archives only after all new archives and index.json are atomically in place.
    for (const existing of fs.readdirSync(wellKnownDir)) {
      if (existing.endsWith('.tar.gz') && !stagedArchives.has(existing)) {
        fs.unlinkSync(path.join(wellKnownDir, existing));
      }
    }
  } finally {
    fs.rmSync(stagingDir, { recursive: true, force: true });
  }

  // Phase 3: Atomically swap root llms.txt, static discovery files, and per-category mirrors.
  writeFileAtomic(path.join(rootDir, 'llms.txt'), llmsTxt);
  writeFileAtomic(path.join(rootDir, 'static', 'llms.txt'), llmsTxt);
  writeFileAtomic(path.join(rootDir, 'static', 'llms-full.txt'), llmsFullTxt);
  writeFileAtomic(path.join(rootDir, 'static', 'index.md'), llmsTxt);
  writeFileAtomic(path.join(rootDir, 'static', '.well-known', 'ai-catalog.json'), ardJson);
  writeFileAtomic(path.join(rootDir, 'static', '.well-known', 'api-catalog'), apiCatalogJson);
  writeFileAtomic(path.join(rootDir, 'static', '.well-known', 'api-catalog.json'), apiCatalogJson);

  for (const { destPath, content } of mirrorWrites) {
    writeFileAtomic(destPath, content);
  }

  console.log(
    `✅ Generated RFC v0.2.0 discovery index (${discoverySkills.length} skills: ${archiveCount} archives, ${skillMdCount} standalone skill-md) -> static/.well-known/agent-skills/index.json, llms.txt, llms-full.txt, .well-known/{ai-catalog.json,api-catalog}, and /index.md fallbacks`
  );

  return discoveryManifest;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  generateCatalog();
}
