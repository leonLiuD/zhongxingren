#!/usr/bin/env node
/**
 * 数据自检：改完 data/*.js 后跑一遍，确认数据没写坏、图片没漏。
 *   node build/check.js
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '..');
const ctx = vm.createContext({});
const files = ['levels', 'neighbors', 'recipes', 'creatures'];
const src = files
  .map((f) => fs.readFileSync(path.join(ROOT, 'data', `${f}.js`), 'utf8'))
  .join('\n');
const { AV, NEIGHBORS, LEVELS, RECIPES, CREATURES, DISH_IMG, CR_IMG } = vm.runInContext(
  src + '\n;({AV, NEIGHBORS, LEVELS, RECIPES, CREATURES, DISH_IMG, CR_IMG});',
  ctx,
  { filename: 'data/*.js' }
);

let bad = 0;
const fail = (msg) => { bad++; console.log('  ✗ ' + msg); };

console.log(`友邻 ${NEIGHBORS.length} · 好感等级 ${LEVELS.length} · 菜谱 ${RECIPES.length} · 生物 ${CREATURES.length}`);

// 友邻
const keys = new Set();
NEIGHBORS.forEach((n) => {
  if (keys.has(n.key)) fail(`友邻 key 重复：${n.key}`);
  keys.add(n.key);
  if (!AV[n.key]) fail(`友邻缺头像映射：${n.n} (${n.key})`);
  else if (!fs.existsSync(path.join(ROOT, 'assets/xbgd', AV[n.key]))) fail(`友邻头像文件不存在：${AV[n.key]}`);
});

// 好感等级
LEVELS.forEach((l, i) => {
  if (l.lv !== i + 1) fail(`好感等级不连续：第 ${i + 1} 项写的是 lv=${l.lv}`);
});

// 菜谱
const seen = new Set();
RECIPES.forEach((r) => {
  const [name, grade, tool, lv, mat, power] = r;
  if (!name) return fail('菜谱缺名称');
  if (seen.has(name)) fail(`菜谱重名：${name}`);
  seen.add(name);
  if (!['简单', '招牌', '宴客', '秘方', '奇迹', '神秘'].includes(grade)) fail(`菜谱品级异常：${name} -> ${grade}`);
  if (!['煮锅', '烤箱', '榨汁机'].includes(tool)) fail(`菜谱厨具异常：${name} -> ${tool}`);
  if (typeof lv !== 'number' && lv !== '—') fail(`菜谱烹饪等级应为数字或 —：${name} -> ${lv}`);
  if (typeof power !== 'number') fail(`菜谱力气不是数字：${name}`);
  if (!mat) fail(`菜谱缺配方：${name}`);
  if (!DISH_IMG[name]) fail(`菜谱缺图片映射：${name}`);
  else if (!fs.existsSync(path.join(ROOT, 'assets/xbgd', DISH_IMG[name]))) fail(`菜谱图片不存在：${name} -> ${DISH_IMG[name]}`);
});

// 生物
const cseen = new Set();
CREATURES.forEach((c) => {
  const [name, kind, quality] = c;
  if (!name) return fail('生物缺名称');
  if (cseen.has(name)) fail(`生物重名：${name}`);
  cseen.add(name);
  if (!['白', '紫', '金'].includes(quality)) fail(`生物品质异常：${name} -> ${quality}`);
  if (!kind) fail(`生物缺类别：${name}`);
  if (c.length < 9) fail(`生物字段不足 9 项：${name}`);
  if (!CR_IMG[name] && !['青鳝', '海神后海螯虾', '海螯虾'].includes(name)) fail(`生物缺图片映射：${name}`);
});

console.log(bad === 0 ? '✓ 全部通过' : `共 ${bad} 处问题`);
process.exit(bad === 0 ? 0 : 1);
