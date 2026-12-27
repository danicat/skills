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

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DEFAULT_ROOT_DIR = path.resolve(__dirname, '..');

export function loadCategoryConfig(rootDir = DEFAULT_ROOT_DIR) {
  const configPath = path.join(rootDir, 'data', 'categories.json');
  if (!fs.existsSync(configPath)) {
    throw new Error(`[Fail-Fast] Missing shared category config: ${configPath}`);
  }

  const parsed = JSON.parse(fs.readFileSync(configPath, 'utf8'));
  if (!Array.isArray(parsed.categories) || parsed.categories.length === 0) {
    throw new Error('[Fail-Fast] data/categories.json must contain a non-empty "categories" array');
  }

  const seenIds = new Set();
  for (const cat of parsed.categories) {
    if (!cat || typeof cat.id !== 'string' || !cat.id.trim()) {
      throw new Error('[Fail-Fast] Each category in data/categories.json requires a non-empty string "id"');
    }
    if (seenIds.has(cat.id)) {
      throw new Error(`[Fail-Fast] Duplicate category id "${cat.id}" in data/categories.json`);
    }
    seenIds.add(cat.id);
    if (typeof cat.emoji !== 'string' || !cat.emoji.trim()) {
      throw new Error(`[Fail-Fast] Category "${cat.id}" in data/categories.json requires a non-empty string "emoji"`);
    }
    if (typeof cat.weight !== 'number' || typeof cat.catalogOrder !== 'number') {
      throw new Error(`[Fail-Fast] Category "${cat.id}" in data/categories.json requires numeric "weight" and "catalogOrder"`);
    }
  }

  const byWeight = [...parsed.categories].sort((a, b) => a.weight - b.weight);
  const byCatalogOrder = [...parsed.categories].sort((a, b) => a.catalogOrder - b.catalogOrder);
  const historicalExtra = Array.isArray(parsed.historicalCategories) ? parsed.historicalCategories : [];
  const categoryIds = byWeight.map((c) => c.id);
  const historicalCategories = [...new Set([...categoryIds, ...historicalExtra])];

  return {
    categories: byWeight,
    categoryIds,
    categorySet: new Set(categoryIds),
    catalogCategories: byCatalogOrder,
    historicalCategories,
  };
}

/**
 * Verifies that config/_default/module.toml mounts every category in data/categories.json
 * to both static/<id> and assets/_skills/<id>, with no stale unknown category mounts.
 */
export function verifyHugoModuleMounts(rootDir = DEFAULT_ROOT_DIR) {
  const { categoryIds, categorySet } = loadCategoryConfig(rootDir);
  const moduleTomlPath = path.join(rootDir, 'config', '_default', 'module.toml');
  if (!fs.existsSync(moduleTomlPath)) {
    throw new Error(`[Fail-Fast] Missing Hugo module config: ${moduleTomlPath}`);
  }

  const rawToml = fs.readFileSync(moduleTomlPath, 'utf8');
  const mountBlocks = rawToml.split(/\[\[mounts\]\]/).slice(1);
  const mounts = [];
  for (const block of mountBlocks) {
    const srcMatch = block.match(/^\s*source\s*=\s*"([^"]+)"/m);
    const tgtMatch = block.match(/^\s*target\s*=\s*"([^"]+)"/m);
    if (srcMatch && tgtMatch) {
      mounts.push({ source: srcMatch[1], target: tgtMatch[1] });
    }
  }

  const staticMounts = new Set();
  const assetSkillMounts = new Set();
  const errors = [];

  for (const { source, target } of mounts) {
    if (target.startsWith('static/') && target === `static/${source}` && !source.includes('/')) {
      staticMounts.add(source);
      if (!categorySet.has(source)) {
        errors.push(`Unknown category static mount in config/_default/module.toml: source="${source}" target="${target}"`);
      }
    }
    if (target.startsWith('assets/_skills/')) {
      const catId = target.slice('assets/_skills/'.length);
      if (catId === source) {
        assetSkillMounts.add(source);
      }
      if (!categorySet.has(catId)) {
        errors.push(`Unknown category assets/_skills mount in config/_default/module.toml: source="${source}" target="${target}"`);
      }
    }
  }

  for (const id of categoryIds) {
    if (!staticMounts.has(id)) {
      errors.push(`Missing static mount in config/_default/module.toml for category "${id}" (expected source="${id}", target="static/${id}")`);
    }
    if (!assetSkillMounts.has(id)) {
      errors.push(`Missing assets/_skills mount in config/_default/module.toml for category "${id}" (expected source="${id}", target="assets/_skills/${id}")`);
    }
  }

  return errors;
}

const defaultConfig = loadCategoryConfig(DEFAULT_ROOT_DIR);

export const CATEGORIES = defaultConfig.categoryIds;
export const CATEGORY_SET = defaultConfig.categorySet;
export const CATALOG_CATEGORIES = defaultConfig.catalogCategories;
export const HISTORICAL_CATEGORIES = defaultConfig.historicalCategories;
