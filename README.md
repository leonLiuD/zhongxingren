# 星布谷地 · 星旅手册

《星布谷地》（Petit Planet）非官方资料站：**友邻图鉴 / 好感等级 / 菜谱配方 / 生物图鉴 / 赛季 / 种植 / 服装 / 购物**。
纯静态站点，无框架、无构建依赖，双击 `index.html` 就能看。

- 线上预览：https://xing.zhongxingren1.bid/（自定义域） / https://leonliud.github.io/zhongxingren/
- 内容规模：12 位友邻 · 8 级亲密度 · 165 道菜谱 · 124 种生物 · 4 条赛季主线 · 17 种作物 · 14 个花系 · 22 种果实 · 688 件服饰 · 43 套套装 · 189 件电视购商品
- 菜谱与生物均带图标；食材名按品质染色并标注「（紫色）特优 / （金色）顶级」，可按白 / 紫 / 金筛选

## 目录结构

```
index.html              页面骨架 + 样式 + 渲染逻辑（唯一需要动的代码文件）
data/
  neighbors.js          友邻：AV（头像映射）+ NEIGHBORS（12 位资料）
  levels.js             好感等级 1–8 级解锁表
  recipes.js            DISH_IMG（菜品图映射）+ RECIPES（165 道）
  creatures.js          CR_IMG（生物图映射）+ CREATURES（124 条）
  season.js             当前赛季、四条主线、时间轴、季卡、星礼节、避坑
  garden.js             17 种作物、地块上限、品质档、布局、肥料、花系、菜市、22 种果实 + 68 个焕彩果王
  outfit.js             688 件服饰（品阶/类别/来源/价格/图片）、43 套套装、获取渠道、染色规则
  shop.js               格连商店五个货架与 40 种种子、络米电视购 189 件商品
assets/favicon.svg / .ico / apple-touch-icon.png   站点图标（换图直接覆盖这三个文件）
assets/xbgd/
  *.webp                12 张友邻头像，文件名 = key
  dishes/*.webp         菜品图标，文件名 = slug
  creatures/*.webp      生物图标，文件名 = slug
  fruits/*.webp         果实图标，文件名 = 物品 slug
build/
  check.js              数据自检（必跑）
  publish.py            打包成自包含单文件 HTML（给豆包/其他托管用）
  cdn-map.json          相对路径 → 外链图片地址（由 publish.py 注入）
tools/split-data.py     当初从单文件版拆出 data/*.js 的脚本，留档
tools/gen-shop-data.py  抓 upstream 数据包重新生成 data/outfit.js 与 data/shop.js
```

## 本地预览

直接双击 `index.html` 即可（图片走相对路径，`file://` 也能显示）。
需要发局域网/热更新时：

```bash
python3 -m http.server 8000   # 然后访问 http://localhost:8000
```

## 改数据

1. 只改 `data/*.js` 里的数组，**不要动 `index.html` 的渲染逻辑**。
2. 改完跑一次自检：

```bash
node build/check.js
```

会检查：友邻 key/头像是否齐全、好感等级是否连续 1–8、菜谱重名与品级/厨具/等级字段、配方是否为空、菜品与生物图片文件是否存在。全绿再提交。

### 字段说明

```js
// NEIGHBORS
{ n:'云果', key:'yunguo', sys:'禾夏', bd:'9 月 19 日', job:'种植家', tag:'初始伙伴',
  bio:'…', best:[…], good:[…], bad:[…], perks:[['5 级','作物浇水']], secret:'竹香苹果冰' }

// LEVELS
{ lv:1, name:'点头之交', items:['…'], who:[['友邻名','该级解锁内容']] }

// RECIPES = [名称, 品级, 厨具, 烹饪等级, 配方, 力气, 增益, 来源]
// 品级：简单 / 招牌 / 宴客 / 秘方 / 奇迹 / 神秘；烹饪等级不是固定配方时写 '—'
// 配方里写「（特优）」「（顶级）」即可自动染紫/染金并加「（紫色）」「（金色）」标注
['竹香苹果冰','秘方','煮锅','—','竹笋 + 水果类（特优）',60,'大力敲伐 一阶','云果']

// CREATURES = [名称, 类别, 品质, 地区, 出没地, 季节, 时间, 天气, 描述]
// 品质：白 / 紫 / 金
['草鱼','水生','白','全地区','河流','全年','全天','任意天气','很常见的食用鱼，缺点是刺太多。']
```

### 换图 / 加图

图片一律放 `assets/xbgd/`，文件名用 slug（小写连字符），然后在 `DISH_IMG` / `CR_IMG` 里加一条
`"中文名": "dishes/xxx.webp"`。缺图会显示 `✦` 占位，不会报错。

## 发布

- **GitHub Pages**：在仓库 Settings → Pages → Source 选 **Deploy from a branch**，分支 `main` / 目录 `/ (root)`，保存后即可访问 `https://leonliud.github.io/zhongxingren/`；之后每次 push 自动重建。仓库带 `.nojekyll`，静态资源不会被 Jekyll 过滤。
- **单文件版**（给豆包/微信等只能传单文件的场景）：

```bash
python3 build/publish.py     # 产出 dist/星布谷地星旅手册.html，图片用 cdn-map.json 里的外链
```

## 服装 / 购物数据怎么更新

`data/outfit.js`、`data/shop.js` 是**生成出来的**，不要手改。上游（种星手帐 loomix.fun）换了版本时：

```bash
python3 tools/gen-shop-data.py   # 改脚本顶部的 RELEASE 常量；下载缓存在 build/.cache/
node build/check.js              # 校验件数、品阶、套装部件、价格
```

脚本会重新抓 `clothing/items.json`、`shops/glenns-goods.json`、`shops/loomix-mart.json`，
核对「服饰 / 套装 / 电视购」的件数后重写两个数据文件，页面与统计自动跟着变。

## 数据自动更新

站点是纯静态的，数据在 `data/*.js` 里，所以「自动更新」= 让某个东西定期改这些文件并 push。三条路：

1. **GitHub Actions 定时爬取（推荐，全自动）**
   在 `.github/workflows/` 加一个 `schedule:` 的 workflow，用 `requests` 抓上游页面（`starnook.ccslemon.com/recipes?lang=cn`、`/creatures?lang=cn` 是服务端渲染的静态 HTML，可直接解析），生成 `data/*.js` 后 `git commit && git push`。新增条目用 diff 落库，人工补文案。
2. **本机脚本 + cron**：同一套抓取脚本放 `tools/`，本地定时跑再 push，适合需要人工过一眼的情况。
3. **手动**：上游更新后跑一次抓取脚本 → `node build/check.js` → commit。

**抓取脚本未内置**：上游字段与中文名会变，解析器需要按实际页面维护，硬塞一个不可靠的爬虫反而会污染数据。建议先手写一次抓取脚本放到 `tools/`，跑通并人工校对后再挂到 Actions 的 `schedule:` 上。

## 免责声明

非官方粉丝整理，数据来自游戏公测与米游社 / BWiki / StarNook / PlanetTender 等社区资料，可能与线上版本存在偏差，一切以游戏内为准。游戏名称、角色与图片版权归原权利方所有，本仓库仅用于学习与资料整理。
