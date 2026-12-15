#!/usr/bin/env python3
"""
把仓库版（index.html + data/*.js + assets/）打成一个自包含单文件 HTML：
- 内联 data/*.js
- 注入 CDN_MAP，把本地相对图片路径换成可外链的图片地址（assets 不会被提交到线上托管时需要）

用法： python3 build/publish.py
产出： dist/星布谷地星旅手册.html
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

    # 1) 内联 data/*.js
    def inline(m):
        src = m.group(1)
        code = open(os.path.join(ROOT, src), encoding='utf-8').read()
        return '<script>\n/* inlined: %s */\n%s\n</script>' % (src, code)

    html, n = re.subn(r'<script src="(data/[^"]+\.js)"></script>', inline, html)
    if n == 0:
        sys.exit('未找到 data/*.js 的 <script src> 引用，检查 index.html')

    # 2) 注入 CDN_MAP（相对路径 -> 绝对图片地址）
    cdn_path = os.path.join(ROOT, 'build', 'cdn-map.json')
    if os.path.exists(cdn_path):
        cdn = json.load(open(cdn_path, encoding='utf-8'))
        inject = '<script>window.CDN_MAP = %s;</script>\n' % json.dumps(cdn, ensure_ascii=False)
        html = html.replace('<script>', inject + '<script>', 1)

    # 3) 图标内联成 data URI，单文件版不依赖 assets/
    import base64
    svg = base64.b64encode(open(os.path.join(ROOT, 'assets/favicon.svg'), 'rb').read()).decode()
    ico = base64.b64encode(open(os.path.join(ROOT, 'assets/favicon.ico'), 'rb').read()).decode()
    png = base64.b64encode(open(os.path.join(ROOT, 'assets/apple-touch-icon.png'), 'rb').read()).decode()
    html = html.replace('href="assets/favicon.svg"', 'href="data:image/svg+xml;base64,%s"' % svg)
    html = html.replace('href="assets/favicon.ico"', 'href="data:image/x-icon;base64,%s"' % ico)
    html = html.replace('href="assets/apple-touch-icon.png"', 'href="data:image/png;base64,%s"' % png)

    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    out = os.path.join(ROOT, 'dist', '星布谷地星旅手册.html')
    open(out, 'w', encoding='utf-8').write(html)
    print('inlined %d 个数据文件 -> %s (%.1f KB)' % (n, out, len(html.encode()) / 1024))

if __name__ == '__main__':
    main()
