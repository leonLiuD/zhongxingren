#!/usr/bin/env python3
"""
留档工具：把「单文件自包含版」HTML 拆成仓库结构（data/*.js + assets 相对路径）。

当初站点是先做成一个单文件 HTML（内联全部数据、图片走 CDN 绝对地址），
再用本脚本拆成现在便于维护的多文件结构。以后若又拿到新的单文件版本，
可以再跑一次覆盖 data/*.js：

    python3 tools/split-data.py ../星布谷地星旅手册.html

依赖：assets/xbgd 下已有对应图片；需要联网向 starnook.ccslemon.com 取 中文名→slug 映射。
"""
import json
import os
import re
import shutil
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://starnook.ccslemon.com'


def fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=40).read().decode('utf-8', 'ignore')


def norm(x):
    return x.replace(' · ', '').replace(' ', '').strip()


def slug_maps():
    recipe, creature = {}, {}
    for seg, box in (('recipes', recipe), ('creatures', creature)):
        html = fetch(f'{SITE}/{seg}?lang=cn')
        for slug, cn in re.findall(r'<a href="/%s/([^"?]+)\?lang=cn"[^>]*>([^<]+)</a>' % seg, html):
            box.setdefault(norm(cn), slug)
    return recipe, creature


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src_path = sys.argv[1]
    s = open(src_path, encoding='utf-8').read()

    def block(start, end):
        i = s.index(start)
        return s[i:s.index(end, i) + len(end)]

    AV = block('const AV = {', '\n};')
    NEIGH = block('const NEIGHBORS = [', '\n];')
    LEVELS = block('const LEVELS = [', '\n];')
    RECIPES = block('const RECIPES = [', '\n];')
    CREA = block('const CREATURES = [', '\n];')
    DISH_IMG = block('const DISH_IMG = ', '};')
    CR_IMG = block('const CR_IMG = ', '};')

    recipe_slug, creature_slug = slug_maps()
    alias = {'神秘的茶': '神秘的菜'}
    dish_cdn = json.loads(DISH_IMG[len('const DISH_IMG = '):-1])
    crea_cdn = json.loads(CR_IMG[len('const CR_IMG = '):-1])

    def rel(kind, name, slugmap):
        slug = slugmap.get(norm(alias.get(name, name)))
        if not slug:
            return None
        p = f'{kind}/{slug}.webp'
        return p if os.path.exists(os.path.join(ROOT, 'assets/xbgd', p)) else None

    dish_rel = {n: r for n in dish_cdn if (r := rel('dishes', n, recipe_slug))}
    crea_rel = {n: r for n in crea_cdn if (r := rel('creatures', n, creature_slug))}
    av_ids = dict(re.findall(r"([A-Za-z0-9_]+):'([A-Za-z0-9]+)'", AV))
    av_rel = {k: f'{k}.webp' for k in av_ids
              if os.path.exists(os.path.join(ROOT, 'assets/xbgd', f'{k}.webp'))}

    # 图片 CDN 映射（publish.py 用）
    cdn = {v: dish_cdn[n] for n, v in dish_rel.items()}
    cdn.update({v: crea_cdn[n] for n, v in crea_rel.items()})
    pre = 'https://media.doubao.com/space/api/box/stream/download/all_by_mount_point/'
    cdn.update({v: pre + av_ids[k] for k, v in av_rel.items()})
    json.dump(cdn, open(os.path.join(ROOT, 'build/cdn-map.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    HDR = '/* 由 tools/split-data.py 从单文件版拆分生成；日常维护请直接改本文件。 */\n'
    dump = lambda p, t: open(os.path.join(ROOT, 'data', p), 'w', encoding='utf-8').write(t)
    dump('neighbors.js', HDR + '// 友邻头像：相对 assets/xbgd/ 的路径（文件名即 slug）\nconst AV = '
         + json.dumps(av_rel, ensure_ascii=False, indent=2) + ';\n\n' + NEIGH + '\n')
    dump('levels.js', HDR + '// 亲密度 1–8 级解锁表\n' + LEVELS + '\n')
    dump('recipes.js', HDR + '// 菜品图标：相对 assets/xbgd/ 的路径\nconst DISH_IMG = '
         + json.dumps(dish_rel, ensure_ascii=False, indent=2) + ';\n\n' + RECIPES + '\n')
    dump('creatures.js', HDR + '// 生物图标：相对 assets/xbgd/ 的路径\nconst CR_IMG = '
         + json.dumps(crea_rel, ensure_ascii=False, indent=2) + ';\n\n' + CREA + '\n')

    # 页面：剔除内联数据，改为外链 data/*.js，图片改相对路径
    html = s
    for blk in (AV, NEIGH, LEVELS, RECIPES, CREA, DISH_IMG, CR_IMG):
        html = html.replace(blk + '\n\n', '').replace(blk, '')
    html = html.replace(
        "const IMG = 'https://media.doubao.com/space/api/box/stream/download/all_by_mount_point/';",
        "const CDN_MAP = window.CDN_MAP || {};               // 发布版由 build/publish.py 注入 CDN 图链\n"
        "const ASSET = p => CDN_MAP[p] || ('assets/xbgd/' + p);")
    html = html.replace('<img src="${IMG}${AV[p.key]}"', '<img src="${ASSET(AV[p.key])}"')
    html = html.replace('src="${DISH_IMG[r[0]]}"', 'src="${ASSET(DISH_IMG[r[0]])}"')
    html = html.replace('src="${CR_IMG[c[0]]}"', 'src="${ASSET(CR_IMG[c[0]])}"')
    html = html.replace('<script>', ''.join(
        f'<script src="data/{n}.js"></script>\n' for n in
        ('levels', 'neighbors', 'recipes', 'creatures')) + '<script>', 1)
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(html)

    print(f'友邻 {len(av_rel)} 头像 · 菜品图 {len(dish_rel)} · 生物图 {len(crea_rel)}')


if __name__ == '__main__':
    main()
