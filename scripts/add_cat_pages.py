#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wooabike 분류·동네 페이지 추가 (기존 docs에 덧붙임, 재실행해도 같은 결과).

URL: 분류/{무료|공기주입기|유인}.html · 분류/{종류}/{시도}.html · 분류/{종류}/{시도}/{시군구}.html
     분류/동네/{시도}/{시군구}/{동}.html
"""
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_pages as g  # noqa: E402

DOCS = g.DOCS
BASE_URL = "https://wooabike.wooahouse.com"
MIN_ITEMS = 3
MIN_DONG = 2
MAX_STATIC = 12
SHORT = g.REGION_SHORT

KINDS = {
    "무료": ("무료 자전거 대여소", "무료로 이용할 수 있는 공공자전거 대여소",
            lambda r: (not r.get("chrgeSe")) or r.get("chrgeSe") == "무료"),
    "공기주입기": ("공기주입기 있는 자전거 대여소", "공기주입기가 설치된 자전거 대여소",
              lambda r: r.get("airInjectorYn") == "Y"),
    "유인": ("유인 자전거 대여소", "직원이 상주하는 유인 자전거 대여소",
           lambda r: "무인" not in (r.get("bcyclLendSe") or "")),
}

MARK_A = "<!-- cat-links:start -->"
MARK_B = "<!-- cat-links:end -->"
REL_MARK = "<!-- crosslinks-2026-11 -->"


def extract_related():
    p = os.path.join(DOCS, "지역", "서울특별시", "강남구.html")
    if not os.path.exists(p):
        return ""
    s = open(p, encoding="utf-8").read()
    m = re.search(re.escape(REL_MARK) + r".*?</section>", s, re.S)
    return m.group(0) if m else ""


RELATED = extract_related()
esc = g.esc


def dong_of(r):
    a = r.get("lnmadr") or r.get("rdnmadr") or ""
    for x in a.split()[2:]:
        if re.search(r"(동|읍|면|가)$", x) and not re.search(r"(로|길)$", x):
            return x
    return None


def hours_text(r):
    s, e = r.get("operOpenHm"), r.get("operCloseHm")
    if not s and not e:
        return ""
    if s == "00:00" and e in ("23:59", "24:00"):
        return "24시간"
    return f"{s or '?'}~{e or '?'}"


def static_list(recs):
    rows = []
    for r in recs[:MAX_STATIC]:
        bits = []
        fee = "무료" if (not r.get("chrgeSe") or r.get("chrgeSe") == "무료") else "유료"
        bits.append(fee)
        h = hours_text(r)
        if h:
            bits.append(h)
        if r.get("holderCo"):
            bits.append(f"거치대 {r['holderCo']}대")
        if r.get("airInjectorYn") == "Y":
            bits.append("공기주입기")
        addr = r.get("rdnmadr") or r.get("lnmadr") or ""
        rows.append(f"<li><strong>{esc(r.get('bcyclLendNm'))}</strong> {esc(addr)} — {esc(' · '.join(bits))}</li>")
    return "<ul>" + "".join(rows) + "</ul>"


def page_html(depth, rel_path, kw, longphrase, region, city, dong, recs, parent_links, sibling_links):
    up = "../" * depth
    short = SHORT.get(region, region) if region else ""
    place = dong or city or (short if region else "전국")
    if dong:
        place = f"{city} {dong}"
    full_place = " ".join(x for x in (region, city, dong) if x) or "전국"
    count = len(recs)
    n_free = sum(1 for r in recs if (not r.get("chrgeSe")) or r.get("chrgeSe") == "무료")
    n_air = sum(1 for r in recs if r.get("airInjectorYn") == "Y")
    n_staff = sum(1 for r in recs if "무인" not in (r.get("bcyclLendSe") or ""))
    holders = 0
    for r in recs:
        try:
            holders += int(r.get("holderCo") or 0)
        except ValueError:
            pass
    stat = f"무료 {n_free}곳, 공기주입기 {n_air}곳, 유인 {n_staff}곳"
    if holders:
        stat += f", 거치대 합계 {holders}대"
    rec_sorted = sorted(recs, key=lambda r: ((r.get("rdnmadr") or r.get("lnmadr") or ""), r.get("bcyclLendNm") or ""))
    url = f"{BASE_URL}/{rel_path}"
    title_core = f"{place} {kw} {count}곳"
    desc = f"{esc(full_place)} {esc(longphrase)} {count}곳. {stat}. 위치·요금·운영시간을 확인하세요."
    crumbs = " <span>›</span> ".join(parent_links + [f"<span>{esc(place)}</span>"])
    sib = ""
    if sibling_links:
        sib = ('<section class="seo-section"><h2>함께 보면 좋은 목록</h2><p>'
               + " · ".join(sibling_links) + "</p></section>")
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title_core)} | 우아자전거</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{esc(place)} {esc(kw)},{esc(place)} 공공자전거,{esc(place)} 자전거 대여">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title_core)} | 우아자전거">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary">
  {g.HEAD_STYLE}
  <link rel="stylesheet" href="{up}css/style.css">
  <script type="application/ld+json">
  {{"@context":"https://schema.org","@type":"CollectionPage",
   "name":"{esc(title_core)}","url":"{url}",
   "description":"{desc}"}}
  </script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="{up}" class="site-logo"><span class="logo-icon">🚲</span><span class="logo-text">우아자전거</span></a>
    <nav class="header-nav">
      <a href="{up}">대여소 찾기</a>
      <a href="{up}지역/" class="active-nav">지역별</a>
      <a href="https://wooahouse.com" target="_blank" rel="noopener">WooaHouse →</a>
    </nav>
    <button class="mobile-menu-btn" aria-label="메뉴">☰</button>
  </div>
<script src="{up}js/wooa-sites-bar.js"></script>
<script src="{up}js/ad-dev-placeholder.js"></script>
</header>

<section class="region-hero">
  <nav class="breadcrumb-hero">
    <a href="{up}">홈</a> <span>›</span> {crumbs}
  </nav>
  <h1>🚲 {esc(place)} {esc(kw)}</h1>
  <p class="sub">{count}곳 — {esc(stat)}</p>
  <p class="keywords">{esc(place)} {esc(kw)} · {esc(place)} 공공자전거 · {esc(full_place)} 자전거 대여</p>
  <div class="region-search-bar">
    <input type="text" id="regionSearchInput" placeholder="대여소명 또는 주소 검색">
    <button id="regionSearchBtn">검색</button>
  </div>
</section>

<div class="tab-bar">
  <div class="tab-inner">
    <button class="tab-btn active" data-tab="전체">전체 <span class="tab-cnt">{count}</span></button>
    <button class="tab-btn" data-tab="무료">무료</button>
    <button class="tab-btn" data-tab="무인">무인대여소</button>
    <button class="tab-btn" data-tab="유인">유인대여소</button>
  </div>
</div>

<div class="tab-bottom-ad">
  <ins class="adsbygoogle" style="display:inline-block;width:728px;max-width:100%;height:90px"
       data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704"></ins>
</div>

<div class="region-layout">
  <div class="region-list-col">
    <div class="result-header">
      <div class="result-count">총 <strong id="listCount">{count}</strong>개</div>
      <a href="{up}" class="result-back">← 전국 검색</a>
    </div>
    <div id="parkingList"></div>
    <div id="loadMore" style="text-align:center;margin:20px 0;display:none;">
      <button id="loadMoreBtn" style="padding:10px 28px;background:var(--primary);color:#fff;border-radius:8px;font-size:.9rem;font-weight:600;">더 보기</button>
    </div>
  </div>
  <div class="region-aside">
    <div class="mid-ad" style="min-height:600px;">
      <div class="ad-label">📢 광고</div>
      <ins class="adsbygoogle" style="display:inline-block;width:300px;height:600px"
           data-ad-client="ca-pub-6464921081676309" data-ad-slot="6255378195"></ins>
    </div>
  </div>
</div>

<section class="seo-section">
  <h2>{esc(place)} {esc(kw)} 안내</h2>
  <p>{esc(full_place)}의 {esc(longphrase)}는 총 {count}곳입니다. {esc(stat)}입니다.
  대여소마다 운영시간과 이용요금, 반납 가능 여부가 다르니 이용 전에 위치와 운영시간을 확인하세요.</p>
  <h3>대여소 요약</h3>
  {static_list(rec_sorted)}
</section>
{sib}
<div class="crosslink-box">
  <a href="https://wooatown.wooahouse.com/지역/{esc(short or '서울')}.html" target="_blank" rel="noopener" class="crosslink-link">
    🏠 {esc(short or '서울')} 다른 생활정보 보기 (우아동네) →
  </a>
</div>

{g.COUPANG_HTML}
{RELATED}
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-col"><p class="footer-logo">🚲 우아자전거</p><p>전국 공공자전거 대여소 정보<br>설치 불필요 · 로그인 불필요</p><a href="https://wooahouse.com" target="_blank" style="color:#10B981;margin-top:8px;display:inline-block;">wooahouse.com →</a></div>
      <div class="footer-col"><p class="footer-heading">정보</p><a href="{up}privacy.html">개인정보처리방침</a><a href="{up}">메인으로</a></div>
    </div>
    <div class="footer-bottom"><p>&copy; 2026 WooaHouse. All rights reserved.</p><p>데이터 출처: 공공데이터포털 전국자전거대여소표준데이터</p></div>
{g.COUPANG_DISCLOSURE}  </div>
</footer>

<script src="{up}js/config.js"></script>
<script>
  const BIKE_RECORDS = {json.dumps(rec_sorted, ensure_ascii=False)};
  const REGION_NAME = '{esc(place)}';
  const REGION_SHORT = '{esc(place)}';
</script>
<script src="{up}js/region.js"></script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
<script>document.querySelectorAll('ins.adsbygoogle').forEach(function(){{(adsbygoogle=window.adsbygoogle||[]).push({{}});}});</script>
</body>
</html>"""


def write(rel, html):
    p = os.path.join(DOCS, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)


def run():
    allrecs = []  # (region, city, rec)
    for rg, cs in g.by_region.items():
        for ct, rs in cs.items():
            for r in rs:
                allrecs.append((rg, ct, r))

    nat, reg, cty = {}, {}, {}
    for k, (kw, lp, fn) in KINDS.items():
        sel = [(rg, ct, r) for rg, ct, r in allrecs if fn(r)]
        if len(sel) >= MIN_ITEMS:
            nat[k] = [r for _, _, r in sel]
        br, bc = defaultdict(list), defaultdict(list)
        for rg, ct, r in sel:
            br[rg].append(r)
            bc[(rg, ct)].append(r)
        for a, v in br.items():
            if len(v) >= MIN_ITEMS:
                reg[(k, a)] = v
        for a, v in bc.items():
            if len(v) >= MIN_ITEMS:
                cty[(k, a[0], a[1])] = v
    dng = defaultdict(list)
    for rg, ct, r in allrecs:
        d = dong_of(r)
        if d:
            dng[(rg, ct, d)].append(r)
    dng = {k: v for k, v in dng.items() if len(v) >= MIN_DONG}

    urls = []
    for k, rs in nat.items():
        kw, lp, _ = KINDS[k]
        rel = f"분류/{k}.html"
        sib = [f'<a href="{o}.html">{KINDS[o][0]} {len(nat[o])}곳</a>' for o in nat if o != k]
        write(rel, page_html(1, rel, kw, lp, None, None, None, rs, ['<a href="../지역/">지역별</a>'], sib))
        urls.append(rel)
    for (k, rg), rs in reg.items():
        kw, lp, _ = KINDS[k]
        short = SHORT.get(rg, rg)
        rel = f"분류/{k}/{rg}.html"
        sib = [f'<a href="../{o}/{rg}.html">{short} {KINDS[o][0]}</a>' for o in KINDS if o != k and (o, rg) in reg]
        sib += [f'<a href="../../지역/{rg}/{c}.html">{c} 전체</a>' for c in sorted({ct for r_, ct, r in allrecs if r_ == rg})][:12]
        parents = [f'<a href="../../지역/{esc(rg)}.html">{esc(rg)}</a>']
        if k in nat:
            parents.append(f'<a href="../{k}.html">{kw}</a>')
        write(rel, page_html(2, rel, kw, lp, rg, None, None, rs, parents, sib))
        urls.append(rel)
    for (k, rg, ct), rs in cty.items():
        kw, lp, _ = KINDS[k]
        rel = f"분류/{k}/{rg}/{ct}.html"
        sib = [f'<a href="../../{o}/{rg}/{ct}.html">{ct} {KINDS[o][0]}</a>' for o in KINDS if o != k and (o, rg, ct) in cty]
        sib.append(f'<a href="../../../지역/{rg}/{ct}.html">{ct} 자전거 대여소 전체</a>')
        parents = [f'<a href="../../../지역/{esc(rg)}.html">{esc(rg)}</a>']
        if (k, rg) in reg:
            parents.append(f'<a href="../{esc(rg)}.html">{esc(SHORT.get(rg, rg))} {kw}</a>')
        write(rel, page_html(3, rel, kw, lp, rg, ct, None, rs, parents, sib))
        urls.append(rel)
    for (rg, ct, d), rs in dng.items():
        rel = f"분류/동네/{rg}/{ct}/{d}.html"
        others = sorted(x[2] for x in dng if x[0] == rg and x[1] == ct and x[2] != d)
        sib = [f'<a href="{o}.html">{ct} {o} 자전거 대여소</a>' for o in others][:10]
        sib.append(f'<a href="../../../../지역/{rg}/{ct}.html">{ct} 자전거 대여소 전체</a>')
        parents = [f'<a href="../../../../지역/{esc(rg)}.html">{esc(rg)}</a>',
                   f'<a href="../../../../지역/{esc(rg)}/{esc(ct)}.html">{esc(ct)}</a>']
        write(rel, page_html(4, rel, "자전거 대여소", "공공자전거 대여소", rg, ct, d, rs, parents, sib))
        urls.append(rel)

    def chip(href, text):
        return (f'<a href="{href}" style="display:inline-block;padding:6px 12px;margin:3px;border:1px solid rgba(128,128,128,.35);'
                f'border-radius:999px;font-size:.88rem;text-decoration:none;color:inherit">{esc(text)}</a>')

    def block(title, chips):
        if not chips:
            return ""
        return f'{MARK_A}<section class="seo-section"><h2>{esc(title)}</h2><div>{"".join(chips)}</div></section>{MARK_B}\n'

    def patch(path, html_block):
        if not os.path.exists(path):
            return False
        s = open(path, encoding="utf-8").read()
        s = re.sub(re.escape(MARK_A) + r".*?" + re.escape(MARK_B) + r"\n?", "", s, flags=re.S)
        if not html_block:
            open(path, "w", encoding="utf-8").write(s)
            return False
        if REL_MARK in s:
            s = s.replace(REL_MARK, html_block + REL_MARK, 1)
        elif "<footer" in s:
            s = s.replace("<footer", html_block + "<footer", 1)
        else:
            return False
        open(path, "w", encoding="utf-8").write(s)
        return True

    patched = 0
    chips = [chip(f"분류/{k}.html", f"{KINDS[k][0]} {len(rs)}곳") for k, rs in nat.items()]
    if patch(os.path.join(DOCS, "index.html"), block("조건별 자전거 대여소", chips)):
        patched += 1
    for rg in sorted({x[1] for x in reg}):
        chips = [chip(f"../분류/{k}/{rg}.html", f"{SHORT.get(rg, rg)} {KINDS[k][0]} {len(rs)}곳")
                 for (k, r2), rs in reg.items() if r2 == rg]
        if patch(os.path.join(DOCS, "지역", f"{rg}.html"), block(f"{SHORT.get(rg, rg)} 조건별 대여소", chips)):
            patched += 1
    city_pairs = {(x[1], x[2]) for x in cty} | {(x[0], x[1]) for x in dng}
    for rg, ct in sorted(city_pairs):
        chips = [chip(f"../../분류/{k}/{rg}/{ct}.html", f"{ct} {KINDS[k][0]} {len(rs)}곳")
                 for (k, r2, c2), rs in cty.items() if r2 == rg and c2 == ct]
        chips += [chip(f"../../분류/동네/{rg}/{ct}/{d}.html", f"{d} 자전거 대여소 {len(rs)}곳")
                  for (r2, c2, d), rs in sorted(dng.items()) if r2 == rg and c2 == ct]
        if patch(os.path.join(DOCS, "지역", rg, f"{ct}.html"), block(f"{ct} 조건·동네별 대여소", chips)):
            patched += 1

    sp = os.path.join(DOCS, "sitemap.xml")
    s = open(sp, encoding="utf-8").read()
    s = re.sub(r"  <url><loc>[^<]*/분류/[^<]*</loc>.*?</url>\n", "", s)
    add = "".join(
        f"  <url><loc>{BASE_URL}/{u}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>\n" for u in urls
    )
    s = s.replace("</urlset>", add + "</urlset>")
    open(sp, "w", encoding="utf-8").write(s)
    print(f"분류 페이지 {len(urls)}개 (전국 {len(nat)}, 시도 {len(reg)}, 시군구 {len(cty)}, 동네 {len(dng)}), 링크 패치 {patched}개")


if __name__ == "__main__":
    run()
    sys.modules.setdefault("add_cat_pages", sys.modules[__name__])
    import add_detail_pages
    add_detail_pages.run()
