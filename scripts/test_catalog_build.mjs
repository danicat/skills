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

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

import { loadCategoryConfig, verifyHugoModuleMounts } from './categories.mjs';
import { generateCatalog } from './generate_catalog.mjs';
import { prepareHugoStatic } from './prepare_hugo_static.mjs';

function makeTempRepo() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'skills-catalog-test-'));
  fs.mkdirSync(path.join(dir, 'data'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'config', '_default'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'coding', 'sample-skill', 'references'), { recursive: true });
  fs.mkdirSync(path.join(dir, 'static', '.well-known', 'agent-skills'), { recursive: true });

  fs.writeFileSync(
    path.join(dir, 'data', 'categories.json'),
    JSON.stringify(
      {
        categories: [{ id: 'coding', emoji: '💻', weight: 10, catalogOrder: 1 }],
        historicalCategories: ['traits'],
      },
      null,
      2
    )
  );

  fs.writeFileSync(
    path.join(dir, 'data', 'translations.json'),
    JSON.stringify({
      en: {
        categories: {
          coding: { name: 'Engineering', description: 'Coding skills.' },
        },
      },
    })
  );

  fs.writeFileSync(
    path.join(dir, 'config', '_default', 'module.toml'),
    [
      '[[mounts]]',
      '  source = "coding"',
      '  target = "static/coding"',
      '[[mounts]]',
      '  source = "coding"',
      '  target = "assets/_skills/coding"',
      '',
    ].join('\n')
  );

  fs.writeFileSync(
    path.join(dir, 'coding', 'sample-skill', 'SKILL.md'),
    [
      '---',
      'name: sample-skill',
      'description: Sample multi-file skill for atomic build verification.',
      'license: Apache-2.0',
      'metadata:',
      '  category: coding',
      '  tags: "coding, test"',
      '  author: Test Author',
      '  version: "0.1.0"',
      '  catalog: https://skills.danicat.dev',
      '---',
      '',
      '# Sample Skill',
      '',
      'Body text.',
      '',
    ].join('\n')
  );

  fs.writeFileSync(
    path.join(dir, 'coding', 'sample-skill', 'references', 'guide.md'),
    '# Reference guide\n'
  );

  return dir;
}

test('verifyHugoModuleMounts validates real repository config/_default/module.toml parity', () => {
  const cfg = loadCategoryConfig();
  assert.equal(cfg.categoryIds.length, 8);
  assert.deepEqual(verifyHugoModuleMounts(), []);
});

test('verifyHugoModuleMounts detects missing and unknown category mounts', () => {
  const tmpDir = makeTempRepo();
  try {
    assert.deepEqual(verifyHugoModuleMounts(tmpDir), []);

    fs.writeFileSync(
      path.join(tmpDir, 'config', '_default', 'module.toml'),
      [
        '[[mounts]]',
        '  source = "stale-cat"',
        '  target = "static/stale-cat"',
        '',
      ].join('\n')
    );

    const errs = verifyHugoModuleMounts(tmpDir);
    assert.equal(errs.length, 3);
    assert.ok(errs.some((e) => e.includes('Unknown category static mount')));
    assert.ok(errs.some((e) => e.includes('Missing static mount')));
    assert.ok(errs.some((e) => e.includes('Missing assets/_skills mount')));
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('generateCatalog preserves prior .tar.gz archives and index.json on mid-build failure', () => {
  const tmpDir = makeTempRepo();
  try {
    const wellKnownDir = path.join(tmpDir, 'static', '.well-known', 'agent-skills');
    const priorArchive = Buffer.from('prior-valid-archive-bytes');
    const priorIndex = '{"$schema":"prior","skills":[]}\n';

    fs.writeFileSync(path.join(wellKnownDir, 'sample-skill.tar.gz'), priorArchive);
    fs.writeFileSync(path.join(wellKnownDir, 'index.json'), priorIndex);
    // Missing "sample-skill" in data/freshness.json triggers [Fail-Fast] during Phase 1
    fs.writeFileSync(path.join(tmpDir, 'data', 'freshness.json'), JSON.stringify({}));

    assert.throws(
      () => generateCatalog(tmpDir),
      /\[Fail-Fast\] Skill "sample-skill" is missing from data\/freshness\.json/
    );

    assert.deepEqual(fs.readFileSync(path.join(wellKnownDir, 'sample-skill.tar.gz')), priorArchive);
    assert.equal(fs.readFileSync(path.join(wellKnownDir, 'index.json'), 'utf8'), priorIndex);
    const leftoverStaging = fs.readdirSync(wellKnownDir).filter((n) => n.startsWith('.staging-'));
    assert.deepEqual(leftoverStaging, []);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test('generateCatalog atomically replaces archives and prunes obsolete .tar.gz files on success', () => {
  const tmpDir = makeTempRepo();
  try {
    const wellKnownDir = path.join(tmpDir, 'static', '.well-known', 'agent-skills');
    fs.writeFileSync(path.join(wellKnownDir, 'obsolete.tar.gz'), Buffer.from('stale'));
    fs.writeFileSync(
      path.join(tmpDir, 'data', 'freshness.json'),
      JSON.stringify({ 'sample-skill': { score: 100, tier: 'current' } })
    );

    const manifest = generateCatalog(tmpDir);
    assert.equal(manifest.skills.length, 1);
    assert.equal(manifest.skills[0].type, 'archive');
    assert.ok(fs.existsSync(path.join(wellKnownDir, 'sample-skill.tar.gz')));
    assert.ok(!fs.existsSync(path.join(wellKnownDir, 'obsolete.tar.gz')));
    const leftovers = fs.readdirSync(wellKnownDir).filter((n) => n.startsWith('.staging-') || n.includes('.tmp-'));
    assert.deepEqual(leftovers, []);

    // prepareHugoStatic validates and atomically swaps static/llms.txt and static/index.md
    prepareHugoStatic(tmpDir);
    assert.equal(
      fs.readFileSync(path.join(tmpDir, 'static', 'llms.txt'), 'utf8'),
      fs.readFileSync(path.join(tmpDir, 'llms.txt'), 'utf8')
    );

    // prepareHugoStatic fails fast BEFORE overwriting static/llms.txt when a required static file is missing
    const sentinel = 'sentinel-llms-content\n';
    fs.writeFileSync(path.join(tmpDir, 'static', 'llms.txt'), sentinel);
    fs.unlinkSync(path.join(tmpDir, 'static', 'llms-full.txt'));
    assert.throws(
      () => prepareHugoStatic(tmpDir),
      /\[Fail-Fast\] Missing generated static discovery file: static\/llms-full\.txt/
    );
    assert.equal(fs.readFileSync(path.join(tmpDir, 'static', 'llms.txt'), 'utf8'), sentinel);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
