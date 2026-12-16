#!/usr/bin/env python3
"""
生成「服装攻略」「购物攻略」两页的数据文件：
  data/outfit.js  —— 688 件服饰（含品阶 / 类别 / 获取途径 / 参考价 / 图片）、43 套套装
  data/shop.js    —— 格连商店货架与种子清单、络米电视购全部 189 件商品

数据来源：种星手帐 loomix.fun 的公开数据包（服饰 / 格连商店 / 络米电视购）。
上游换版本时改 RELEASE 即可重新抓一遍：
    python3 tools/gen-shop-data.py
"""
import json
import os
import re
import statistics
import urllib.request
from collections import Counter

RELEASE = '20261214-g1.0.0-f71-r002'
BASE = f'https://assets.loomix.fun/releases/{RELEASE}/zh-CN'
IMG = 'https://assets.loomix.fun/images/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CACHE = os.path.join(ROOT, 'build', '.cache')


def fetch(path):
    os.makedirs(CACHE, exist_ok=True)
    local = os.path.join(CACHE, path.replace('/', '_'))
    if os.path.exists(local) and os.path.getsize(local) > 1000:
        return json.load(open(local, encoding='utf-8'))
    url = f'{BASE}/{path}'
    with urllib.request.urlopen(url, timeout=120) as r:
        raw = r.read()
    open(local, 'wb').write(raw)
    return json.loads(raw.decode('utf-8'))


def shop_rows(payload):
    cs = payload['data']['currentShop']
    rows = cs['rowsByItemId']
    if isinstance(rows, dict) and '$map' in rows:
        return {int(k): v for k, v in rows['$map']}
    return {int(k): v for k, v in rows.items()}


def price(row):
    for p in row.get('purchase') or []:
        return p['price']['amount']
    return 0


def sources(row):
    return [l for p in (row.get('purchase') or []) for l in p.get('sourceLabels', [])]


def img_of(row, images):
    """条目的缩略图：普通物品一张图；发型 / 瞳型是「脸底 + 前景」两层合成。"""
    if row.get('image'):
        return [images[row['image']['$image']]['sha256']]
    card = row.get('card') or {}
    face = card.get('face')
    if face:
        bg = face['background']['file']
        fg = face['foreground']
        return [images[bg['$image']]['sha256'], images[fg['$image']]['sha256']]
    return None


def js(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def main():
    glenn_payload = fetch('shops/glenns-goods.json')
    mart_payload = fetch('shops/loomix-mart.json')
    items_payload = fetch('clothing/items.json')
    images = items_payload['images']
    clothes = items_payload['data']
    glenn = shop_rows(glenn_payload)
    mart = shop_rows(mart_payload)
    g_img = glenn_payload['images']
    m_img = mart_payload['images']

    # ---------- 服饰 ----------
    src_name = ['格连商店', '络米电视购', '星海唤舟', '其他']
    outfit_items = []
    for it in clothes['items']:
        iid = it['id']
        sha = images[it['image']['$image']]['sha256'] if it.get('image') else ''
        if iid in glenn and glenn[iid].get('purchase'):
            src, p = 0, price(glenn[iid])
        elif iid in mart and mart[iid].get('purchase'):
            src, p = 1, price(mart[iid])
        elif it['rarity'] >= 3:
            src, p = 2, 0
        else:
            src, p = 3, 0
        outfit_items.append([
            it['name'],
            it['classificationTags'][0]['label'],
            it['rarity'],
            src,
            p,
            sha,
        ])
    outfit_items.sort(key=lambda x: (x[2], x[1], x[0]))

    by_id = {i['id']: i['name'] for i in clothes['items']}
    sets = []
    for o in clothes['outfits']:
        parts = [by_id[c] for c in o['componentIds'] if c in by_id]
        sets.append([o['name'], o['rarity'], parts])
    sets.sort(key=lambda x: (x[1], x[0]))

    cats = [c for c, _ in Counter(i[1] for i in outfit_items).most_common()]
    tier_count = Counter(i[2] for i in outfit_items)
    src_count = Counter(i[3] for i in outfit_items)

    # ---------- 格连商店 ----------
    glenn_clothes = [(v['name'], price(v)) for v in glenn.values()
                     if v.get('category') == 'clothing' and v.get('purchase')]
    glenn_clothes.sort(key=lambda x: x[1])
    med = int(statistics.median([p for _, p in glenn_clothes]))
    seeds = [v for v in glenn.values() if any('缤纷园艺' in l for l in sources(v))]
    crop_rows = [s for s in seeds if not re.search('花|树|雏菊|月季|百合|向日葵|帝王花|朱顶红|矮牵牛', s['name'])]
    flower_rows = [s for s in seeds if s not in crop_rows]
    crop_seeds = [[r['name'].replace('种子', ''), img_of(r, g_img)] for r in crop_rows]
    flower_seeds = [[r['name'].replace('种子', ''), img_of(r, g_img)] for r in flower_rows]

    def pick(names):
        d = {v['name']: v for v in glenn.values() if v.get('purchase')}
        out = []
        for n in names:
            v = d.get(n)
            if not v:
                continue
            out.append([n, v.get('category'), price(v), img_of(v, g_img)])
        return out

    glenn_picks = pick([
        '黑白条纹短袜', '粉黑菱格短袜', '棕色连裤袜', '黑色马丁靴',
        '菱纹双纽毛衣', '简单牛仔上衣', '经典黑色连衣裙', '简约灰色连衣裙',
        '简单牛仔背带裤', '粉眠恐龙睡衣', '盗火恐龙睡衣',
        '柚木地板', '萤石地板', '红伞之森地板',
    ])
    glenn_build = pick([
        '柚木地板', '复古繁花地板', '朝芒饼干地板', '沐芒瓷砖地板',
        '花叶拼布地板', '毛绒天空地板', '萤石地板', '红伞之森地板',
    ])

    # ---------- 络米电视购 ----------
    groups = {'服饰': [], '发型': [], '瞳型': [], '家具 / 创想卡': [], '道路 / 场景': []}
    for v in mart.values():
        n = v['name']
        p = price(v)
        if n.startswith('发型'):
            groups['发型'].append([n, p, v.get('rarity', 0), img_of(v, m_img)])
        elif n.startswith('瞳型'):
            groups['瞳型'].append([n, p, v.get('rarity', 0), img_of(v, m_img)])
        elif v.get('category') == 'furniture':
            groups['家具 / 创想卡'].append([n, p, v.get('rarity', 0), img_of(v, m_img)])
        elif v.get('category') == 'construction':
            groups['道路 / 场景'].append([n, p, v.get('rarity', 0), img_of(v, m_img)])
        else:
            groups['服饰'].append([n, p, v.get('rarity', 0), img_of(v, m_img)])
    for g in groups.values():
        g.sort(key=lambda x: (x[1], x[0]))
    mart_prices = [g[1] for grp in groups.values() for g in grp]
    starfest = [[x[0], x[1], x[3]] for grp in groups.values() for x in grp if x[0].startswith('星礼')]

    # ---------- 写出 ----------
    out = []
    out.append('/* 服装攻略数据：688 件服饰 + 43 套套装。由 tools/gen-shop-data.py 生成，别手改。')
    out.append(f'   上游版本：{RELEASE}（种星手帐 loomix.fun 公开数据包） */')
    out.append('const OUTFIT_IMG = %s;' % js(IMG))
    out.append('// [品阶编号, 名字, 颜色] —— 对应游戏内白 / 绿 / 蓝 / 紫 / 金')
    out.append('const OUTFIT_TIERS = [\n'
               '  [0, \'普通\', \'#cfd9ea\'], [1, \'优质\', \'#7ee3c1\'], [2, \'珍稀\', \'#8fb8ff\'],\n'
               '  [3, \'特等\', \'#b494ff\'], [4, \'奇迹\', \'#ffd36b\']\n];')
    out.append('const OUTFIT_CATS = %s;' % js(cats))
    out.append('const OUTFIT_SRC = %s;' % js(src_name))
    out.append('// [名称, 类别, 品阶, 获取途径(0 格连 1 络米 2 唤舟 3 其他), 参考价, 图片 sha256]')
    out.append('const OUTFIT_ITEMS = %s;' % js(outfit_items))
    out.append('// [套装名, 品阶, [部件名...]]')
    out.append('const OUTFIT_SETS = %s;' % js(sets))
    out.append('const OUTFIT_TIER_COUNT = %s;' % js([[k, v] for k, v in sorted(tier_count.items())]))
    out.append('const OUTFIT_SRC_COUNT = %s;' % js([[k, v] for k, v in sorted(src_count.items())]))
    out.append('''
// 获取渠道：来源为攻略整理，改动请连同 index.html 里的说明一起改
const OUTFIT_SOURCES = [
  ['格连商店', '碎钱', '自家货架不限购，友人家每天限购 5 件（袜、鞋也算在内）。', '免费'],
  ['络米电视购', '足迹', '每天 06:00 上新一批，看中的先加心愿购，不然会被刷掉。', '免费'],
  ['星空街市 · 兑换站', '街乐果冻', '星空街系列服饰与发型，果冻只在街市小游戏里产出。', '免费'],
  ['友邻好感', '好感等级', '8 级送同款穿搭；部分友邻 2 级起有特殊互动（多杰朗每天 450 碎钱随机一顶帽子）。', '免费'],
  ['星订单', '碎钱', '送订单赚碎钱，再拿去格连商店买，前期最稳的衣服来源。', '免费'],
  ['万象馆', '万象礼券', '收集度换礼券，可换服饰与家居。', '免费'],
  ['季卡', '星果 / 免费档', '两档季卡都带主题服饰，免费档也有基础奖励。', '混合'],
  ['星海唤舟', '奇物海哨', '限定卡池抽套装，10 抽保底出套装部件，重复转奇物星布。', '付费'],
  ['商城直购', '星果', '直接买整套时装，最省事也最贵。', '付费']
];

const OUTFIT_DYE = [
  ['全染', '鲜花 × 30', '颜色由花的品种决定，可染的色系固定 6 种'],
  ['挑染', '魔发泡泡', '和全染同一套色系，做局部挑色'],
  ['重复发色', '—', '全染重复转「魔发思绪花签」，挑染重复转「魔发呓语花签」，花签可指定兑换同档任意发色'],
  ['璀璨发色', '璀璨焕色泡泡', '染发时 0.01% 掉落（含保底综合 1.348%，最多 102 次必得），限时兑换']
];

const OUTFIT_DYE_TIPS = [
  '鲜花按「30 朵一次、同色系」投入，颜色由花种决定；想省花就先用便宜花色垫出重复，攒花签再指定兑换。',
  '挑染用的魔发泡泡与全染共用色系，重复转魔发呓语花签，两种花签可按比例互换。',
  '璀璨焕色泡泡只是额外掉落，不占本次染发结果；掉到就是白赚一个限定发色。'
];

const OUTFIT_TIPS = [
  '零氪先把自家格连货架清空，再去友人家按每天 5 件的额度补，别一上来就抽卡。',
  '同一天在络米电视购看到成套的部件，优先买裙 / 上衣，配件以后还能碰到。',
  '星海唤舟的保底是 10 抽出一件套装部件，凑齐一套才解锁奇巧，别半途改池子。',
  '染发前先决定色系：鲜花一次 30 朵，颜色不对就是白扔，稀有花色留给想要的发型。',
  '给友邻换装要好感 5 级，衣服在格连商店里的绿色一体机（友邻衣橱）用友邻币买。'
];
''')

    out2 = []
    out2.append('/* 购物攻略数据：格连商店 + 络米电视购。由 tools/gen-shop-data.py 生成，别手改。')
    out2.append(f'   上游版本：{RELEASE}（种星手帐 loomix.fun 公开数据包） */')
    out2.append('// [货架, 卖什么, 参考价]')
    out2.append('''const GLENN_TABS = [
  ['缤纷园艺', '作物种子、花卉与树苗种子，共 40 种', '2 碎钱 / 颗'],
  ['杂货小物', '袜子和鞋居多，也卖部分小件', '100–400 碎钱'],
  ['服饰家居', '衣服、家具、墙纸地板，货架最大的一栏', '100–17500 碎钱'],
  ['星球建设', '地板、路面等造景材料', '350–2700 碎钱'],
  ['备忘所需', '剧情与任务要用的指定物品', '按件计价']
];''')
    out2.append(f'const GLENN_SEEDS_CROP = {js(crop_seeds)};')
    out2.append(f'const GLENN_SEEDS_FLOWER = {js(flower_seeds)};')
    out2.append(f'const GLENN_PRICE = {js({"clothes": len(glenn_clothes), "min": glenn_clothes[0][1], "median": med, "max": glenn_clothes[-1][1], "seed": 2, "sell": 0.2})};')
    out2.append('// [名称, 类别, 碎钱]')
    out2.append(f'const GLENN_PICKS = {js(glenn_picks)};')
    out2.append(f'const GLENN_BUILD = {js(glenn_build)};')
    out2.append('''
const GLENN_RULES = [
  ['几点补货', '每天 06:00 全店重置，种子、服饰、家具的限购次数一起回满。'],
  ['种子限购', '作物种和花卉种分开算，每种每天有固定上限；自家买满还能去别的星球买。'],
  ['友人家限购', '在别人家商店每天只能买 5 件，袜子、鞋子也算在这 5 件里。'],
  ['星球特产', '禾夏的格连固定卖水稻种，塔法的固定卖辣椒种，缺什么就去对应星球。'],
  ['高价收购', '店里每天挂一款高价收购家具，做一件交一件，比按回收价卖高一大截。'],
  ['回收价', '卖回店里的价格大约是原价的两成（17500 的衣服回收 3500）。'],
  ['刷货架', '服饰家居每天随机换一批，想要的没出现就等第二天，别急着抽卡。']
];

const GLENN_ORDER = [
  '每天上线先去自家格连，把种子额度买满（40 种全买也就 80 碎钱）。',
  '看今天的高价收购家具是哪款，手工图桌能做的就先做掉，交掉换碎钱。',
  '清空自家服饰货架里 300 碎钱以内的袜子和鞋，凑套装最划算。',
  '再去 1–2 位友人家，用满每天 5 件的额度补缺口。',
  '缺特定种子就开星海旅行去对应星球，找当地格连补货。',
  '碎钱不够就赶海、钓鱼、抓虫，生物可以直接卖给格连换钱。'
];

const GLENN_TIPS = [
  '碎钱别乱花在贵家具上：前期优先买种子、便宜袜子鞋和造景地板。',
  '友人家的 5 件额度很珍贵，先买自家买不到的颜色，不要用来囤便宜袜子。',
  '家具收购只有开业初期那几次机会，看到就交，别想着留着以后卖。',
  '种子买多了会占背包，按当天要种的量买，剩下的额度第二天还在。'
];
''')
    out2.append('// [分组, 名称, 足迹, 品阶]')
    out2.append(f'const LOMART_GROUPS = {js(groups)};')
    out2.append(f'const LOMART_PRICE = {js({"n": len(mart_prices), "min": min(mart_prices), "max": max(mart_prices)})};')
    out2.append(f'const LOMART_STARFEST = {js(starfest)};')
    out2.append('''
const LOMART_RULES = [
  ['在哪', '星球上的络米星联电视机，走过去交互就能打开购物商城。'],
  ['几点刷新', '每天 06:00 换一批货，界面右上角会显示距刷新还剩多久。'],
  ['花什么', '足迹。日常、成就、小栖地布景都会给，不用充钱。'],
  ['心愿购', '看中但足迹不够，点收藏加心愿购，下次刷新不会被刷走。'],
  ['固定价', '发型 2500、瞳型 1500、普通套装 1500–2200、演出级套装 3000–7700 足迹。'],
  ['星锚', '电视购里还能买星锚（星海旅行用），每天限购、最多存 10 个。'],
  ['创想卡', '每天会刷一张创想卡，有概率出「庭院柚木梯」，只要碎木就能造，比别的建筑便宜。']
];

const LOMART_ORDER = [
  '先把心愿购清空：攒够足迹就买，别等刷新。',
  '每天顺手买星锚，存到 10 个上限，跑星海旅行不卡进度。',
  '套装优先买上衣 / 连衣裙，配件可以用格连商店的便宜款替代。',
  '节日套装（如星礼巡乐 6 件）成套买齐才好看，单件容易配不出效果。',
  '创想卡看到「庭院柚木梯」直接买，造桥造梯最省材料。'
];

const LOMART_TIPS = [
  '足迹别拿去换材料，材料和碎钱都能解决，服饰只能靠足迹。',
  '电视购是每天随机上新，不是全部 189 件同时摆出来，看到喜欢的别犹豫。',
  '星礼巡乐整套要 7400 足迹，加星礼之夜墙纸地板共 8600，节日前先攒。',
  '同一件衣服可能格连商店和电视购都卖，先比价：碎钱买的别用足迹买。'
];
''')

    open(os.path.join(ROOT, 'data/outfit.js'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    open(os.path.join(ROOT, 'data/shop.js'), 'w', encoding='utf-8').write('\n'.join(out2) + '\n')

    print('服饰 %d（套装 %d）· 格连服饰 %d · 络米电视购 %d'
          % (len(outfit_items), len(sets), len(glenn_clothes), len(mart_prices)))
    print('品阶分布', dict(tier_count), '来源分布', dict(src_count))


if __name__ == '__main__':
    main()
