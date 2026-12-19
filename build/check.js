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
const files = ['levels', 'neighbors', 'recipes', 'creatures', 'season', 'garden', 'outfit', 'shop'];
const src = files
  .map((f) => fs.readFileSync(path.join(ROOT, 'data', `${f}.js`), 'utf8'))
  .join('\n');
const { AV, NEIGHBORS, LEVELS, RECIPES, CREATURES, DISH_IMG, CR_IMG,
        SEASON_NOW, SEASON_LINES, SEASON_TIMELINE, SEASON_PASS, STARFEST, SEASON_TIPS, SEASON_LOOP,
        CROPS, PLOTS, CROP_QUALITY, LAYOUTS, FERTS, CARE, FARM_SKILL, FLOWERS, CROSS_RULES,
        MARKET, MARKET_RULES, FRUIT_TREES, FRUITS, FRUIT_IMG, FRUIT_TIPS,
        OUTFIT_TIERS, OUTFIT_CATS, OUTFIT_SRC, OUTFIT_ITEMS, OUTFIT_SETS, OUTFIT_TIER_COUNT,
        GLENN_TABS, GLENN_SEEDS_CROP, GLENN_SEEDS_FLOWER, GLENN_PICKS, GLENN_RULES,
        LOMART_GROUPS, LOMART_PRICE, LOMART_STARFEST } = vm.runInContext(
  src + '\n;({AV, NEIGHBORS, LEVELS, RECIPES, CREATURES, DISH_IMG, CR_IMG,'
      + 'SEASON_NOW, SEASON_LINES, SEASON_TIMELINE, SEASON_PASS, STARFEST, SEASON_TIPS, SEASON_LOOP,'
      + 'CROPS, PLOTS, CROP_QUALITY, LAYOUTS, FERTS, CARE, FARM_SKILL, FLOWERS, CROSS_RULES,'
      + 'MARKET, MARKET_RULES, FRUIT_TREES, FRUITS, FRUIT_IMG, FRUIT_TIPS,'
      + 'OUTFIT_TIERS, OUTFIT_CATS, OUTFIT_SRC, OUTFIT_ITEMS, OUTFIT_SETS, OUTFIT_TIER_COUNT,'
      + 'GLENN_TABS, GLENN_SEEDS_CROP, GLENN_SEEDS_FLOWER, GLENN_PICKS, GLENN_RULES,'
      + 'LOMART_GROUPS, LOMART_PRICE, LOMART_STARFEST});',
  ctx,
  { filename: 'data/*.js' }
);

let bad = 0;
const fail = (msg) => { bad++; console.log('  ✗ ' + msg); };

console.log(`友邻 ${NEIGHBORS.length} · 好感等级 ${LEVELS.length} · 菜谱 ${RECIPES.length} · 生物 ${CREATURES.length}`
  + ` · 赛季主线 ${SEASON_LINES.length} · 作物 ${CROPS.length} · 花系 ${FLOWERS.length}`
  + ` · 服饰 ${OUTFIT_ITEMS.length} · 套装 ${OUTFIT_SETS.length} · 电视购 ${Object.values(LOMART_GROUPS).reduce((a, b) => a + b.length, 0)}`);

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

// 赛季
['name', 'start', 'end', 'zone', 'coin'].forEach((k) => {
  if (!SEASON_NOW[k]) fail(`赛季缺字段：${k}`);
});
if (!SEASON_LINES.length) fail('赛季主线为空');
if (!SEASON_TIMELINE.length) fail('赛季时间轴为空');
if (!STARFEST.acts.length) fail('星礼节玩法为空');
if (!SEASON_TIPS.order.length || !SEASON_TIPS.traps.length) fail('赛季顺序 / 避坑为空');

// 种植
if (CROPS.length !== 17) fail(`作物应为 17 种，当前 ${CROPS.length}`);
CROPS.forEach((c) => {
  if (c.length !== 6) fail(`作物字段应为 6 项：${c[0]}`);
  if (![1, 2].includes(c[2])) fail(`成熟天数只应写 1 或 2：${c[0]}`);
  if (![1, 3].includes(c[3])) fail(`收获次数只应写 1 或 3：${c[0]}`);
});
PLOTS.forEach((p, i) => {
  if (i && PLOTS[i - 1][1] >= p[1]) fail(`地块数量没有递增：${p[0]}`);
});
if (PLOTS[0][1] !== 35 || PLOTS[PLOTS.length - 1][1] !== 90) fail('地块应为 35 起步、90 封顶');
if (CROP_QUALITY.length !== 6) fail('品质档应为 6 档（含焕彩果王）');
LAYOUTS.forEach((l) => { if (l.rows.join('').length !== 9) fail(`布局示意应为 3×3：${l.name}`); });
if (FLOWERS.length !== 14) fail(`花系应为 14 个，当前 ${FLOWERS.length}`);
if (FERTS.length !== 3) fail('肥料应为 3 种');

// 果实
if (FRUITS.length !== 22) fail(`果实应为 22 种（17 作物 + 5 树果），当前 ${FRUITS.length}`);
const fseen = new Set();
let vTotal = 0;
FRUITS.forEach((f) => {
  const [name, kind, meta, quality, use, vars] = f;
  if (fseen.has(name)) fail(`果实重名：${name}`);
  fseen.add(name);
  if (!FRUIT_IMG[name]) fail(`果实缺图片映射：${name}`);
  if (!use) fail(`果实缺用途说明：${name}`);
  if (!['果树', '作物'].includes(kind)) fail(`果实来源异常：${name} -> ${kind}`);
  if (!Array.isArray(vars)) fail(`果实变异字段异常：${name}`);
  if (kind === '作物' && vars.length !== 4) fail(`作物应有 4 个焕彩变异：${name} -> ${vars.length}`);
  if (kind === '果树' && vars.length) fail(`树果不应有焕彩变异：${name}`);
  vars.forEach((v) => {
    vTotal += 1;
    const rel = `fruits/${v[1]}.webp`;
    if (!fs.existsSync(path.join(ROOT, 'assets/xbgd', rel))) fail(`焕彩果实图片不存在：${v[0]} -> ${rel}`);
  });
});
Object.entries(FRUIT_IMG).forEach(([name, rel]) => {
  if (!fs.existsSync(path.join(ROOT, 'assets/xbgd', rel))) fail(`果实图片不存在：${name} -> ${rel}`);
});
if (Object.keys(FRUIT_IMG).length !== 22) fail(`果实基础图应为 22 张：${Object.keys(FRUIT_IMG).length}`);
if (vTotal !== 68) fail(`焕彩变异应为 68 个，当前 ${vTotal}`);
if (!FRUIT_TIPS.length) fail('果实小贴士为空');

// 服装
if (OUTFIT_TIERS.map((t) => t[1]).join('') !== '普通优质珍稀特等奇迹') fail('服饰品阶应为 普通/优质/珍稀/特等/奇迹');
const oNames = new Set();
OUTFIT_ITEMS.forEach((it) => {
  const [name, cat, rarity, src, price, sha] = it;
  if (!name) return fail('服饰缺名称');
  if (oNames.has(name)) fail(`服饰重名：${name}`);
  oNames.add(name);
  if (!OUTFIT_CATS.includes(cat)) fail(`服饰类别异常：${name} -> ${cat}`);
  if (!(rarity >= 0 && rarity <= 4)) fail(`服饰品阶异常：${name} -> ${rarity}`);
  if (!(src >= 0 && src <= 3)) fail(`服饰来源异常：${name} -> ${src}`);
  if (typeof price !== 'number') fail(`服饰价格应为数字：${name}`);
  if (!/^[0-9a-f]{64}$/.test(sha)) fail(`服饰图片 sha 异常：${name}`);
});
OUTFIT_SETS.forEach((s) => {
  if (!s[2].length) fail(`套装没有部件：${s[0]}`);
  s[2].forEach((p) => { if (!oNames.has(p)) fail(`套装部件查不到：${s[0]} -> ${p}`); });
});

// 购物
if (GLENN_SEEDS_CROP.length + GLENN_SEEDS_FLOWER.length !== 40) fail('格连种子应为 40 种');
if (!GLENN_TABS.length || !GLENN_RULES.length || !GLENN_PICKS.length) fail('格连商店数据不完整');
const lTotal = Object.values(LOMART_GROUPS).reduce((a, b) => a + b.length, 0);
if (lTotal !== 189) fail(`电视购商品应为 189 件，当前 ${lTotal}`);
Object.entries(LOMART_GROUPS).forEach(([g, list]) => {
  list.forEach((it) => { if (!it[0] || !(it[1] > 0)) fail(`电视购商品异常：${g} / ${it[0]}`); });
});
if (!LOMART_STARFEST.length) fail('电视购缺星礼巡乐套装');

console.log(bad === 0 ? '✓ 全部通过' : `共 ${bad} 处问题`);
process.exit(bad === 0 ? 0 : 1);
