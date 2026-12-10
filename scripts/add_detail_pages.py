#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""wooabike 대여소별 상세 페이지 — add_cat_pages.py 다음에 실행(재실행해도 같은 결과).

URL: 대여소/{대여소명}-{해시6}.html
시군구 페이지에는 마커 구간으로 상세 링크를 넣고, sitemap에 새 주소를 덧붙인다.
"""
import hashlib
import json
import math
import os
import re
import shutil
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_pages as g  # noqa: E402
import add_cat_pages as ac  # noqa: E402

DOCS = g.DOCS
BASE_URL = ac.BASE_URL
OUT = os.path.join(DOCS, "대여소")
MARK_A = "<!-- station-links:start -->"
MARK_B = "<!-- station-links:end -->"
esc = g.esc


def val(r, k):
    return str(r.get(k) or "").strip()


def name_of(r):
    return val(r, "bcyclLendNm") or "자전거 대여소"


def addr_of(r):
    return val(r, "rdnmadr") or val(r, "lnmadr")


def slug_of(r):
    key = "|".join(val(r, k) for k in ("bcyclLendNm", "rdnmadr", "lnmadr", "latitude", "longitude"))
    base = re.sub(r"[^0-9A-Za-z가-힣]+", "", name_of(r))[:30] or "station"
    return f"{base}-{hashlib.md5(key.encode('utf-8')).hexdigest()[:6]}"


def coords(r):
    try:
        a, b = float(r["latitude"]), float(r["longitude"])
    except (KeyError, TypeError, ValueError):
        return None
    return (a, b) if 33 < a < 39 and 124 < b < 132 else None


def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def dist_text(d):
    return f"{int(round(d * 1000, -1))}m" if d < 1 else f"{d:.1f}km"


def is_free(r):
    return val(r, "chrgeSe") in ("", "무료")


def fee_text(r):
    if is_free(r):
        return "무료"
    return val(r, "bcyclUseCharge") or "유료 (요금은 운영기관에 문의)"


def eun(word):
    for ch in reversed(word):
        if "가" <= ch <= "힣":
            return "은" if (ord(ch) - 0xAC00) % 28 else "는"
    return "은"


def page(r, region, city, nearby, city_total, city_free):
    name, addr = name_of(r), addr_of(r)
    short = g.REGION_SHORT.get(region, region)
    url = f"{BASE_URL}/대여소/{slug_of(r)}.html"
    hours = ac.hours_text(r) or "정보 없음"
    kind = val(r, "bcyclLendSe") or "대여소"
    rest = val(r, "rstde")
    intro = f"{name}{eun(name)} {region} {city}에 있는 {kind}입니다. 이용 요금은 {'무료' if is_free(r) else '유료'}이고 운영시간은 {hours}"
    intro += f", 휴무일은 {rest}입니다." if rest and rest not in ("없음", "연중무휴") else "입니다."
    if val(r, "holderCo") not in ("", "0"):
        intro += f" 거치대는 {val(r, 'holderCo')}대입니다."
    if nearby:
        d, n = nearby[0]
        intro += f" 가장 가까운 다른 대여소는 직선거리 {dist_text(d)}의 {name_of(n)}입니다."
    intro += f" {city}에는 대여소가 {city_total}곳 있고 그중 무료가 {city_free}곳입니다."
    rows = [("대여소 구분", kind), ("도로명 주소", val(r, "rdnmadr")), ("지번 주소", val(r, "lnmadr")),
            ("운영시간", hours), ("휴무일", rest), ("이용 요금", fee_text(r)),
            ("거치대", f"{val(r, 'holderCo')}대" if val(r, "holderCo") not in ("", "0") else ""),
            ("공기주입기", ("있음" + (f" ({val(r, 'airInjectorType')})" if val(r, "airInjectorType") else "")) if val(r, "airInjectorYn") == "Y" else "없음"),
            ("수리대", "있음" if val(r, "repairStandYn") == "Y" else "없음"),
            ("관리기관", val(r, "institutionNm") or val(r, "insttNm")), ("전화번호", val(r, "phoneNumber")),
            ("데이터 기준일", val(r, "referenceDate"))]
    table = "".join(f'<tr><th style="text-align:left;vertical-align:top;padding:7px 14px 7px 0;white-space:nowrap;">{k}</th>'
                    f'<td style="padding:7px 0;line-height:1.7;">{esc(v)}</td></tr>' for k, v in rows if v)
    c = coords(r)
    maps = ""
    if c:
        maps = (f'<p><a href="https://map.kakao.com/link/map/{quote(name)},{c[0]},{c[1]}">카카오맵에서 보기</a> · '
                f'<a href="https://map.kakao.com/link/to/{quote(name)},{c[0]},{c[1]}">길찾기 →</a></p>')
    near = ""
    if nearby:
        trs = "".join(f'<tr><td style="padding:6px 8px 6px 0;"><a href="{slug_of(n)}.html">{esc(name_of(n))}</a></td>'
                      f'<td style="padding:6px 8px;">{dist_text(d)}</td><td style="padding:6px 8px;">{"무료" if is_free(n) else "유료"}</td>'
                      f'<td style="padding:6px 0;">{esc(ac.hours_text(n) or "-")}</td></tr>' for d, n in nearby)
        near = (f'<h2>{esc(name)} 근처 자전거 대여소</h2><div style="overflow-x:auto;"><table style="width:100%;border-collapse:collapse;font-size:.9rem;">'
                f'<thead><tr><th style="text-align:left;">대여소</th><th style="text-align:left;">직선거리</th><th style="text-align:left;">요금</th>'
                f'<th style="text-align:left;">운영시간</th></tr></thead><tbody>{trs}</tbody></table></div>')
    tips = ("무인대여소는 대부분 앱이나 교통카드 인증이 필요합니다. 반납 가능한 대여소가 정해져 있는지, 초과 요금이 붙는 시간을 먼저 확인하세요."
            if "무인" in kind else
            "유인대여소는 신분증이나 연락처 확인 후 대여하는 곳이 많고, 점심시간이나 우천 시에는 대여를 멈출 수 있으니 방문 전에 전화로 확인하세요.")
    links = [f'<a href="../지역/{esc(region)}/{esc(city)}.html">{esc(city)} 대여소 전체</a>',
             f'<a href="../지역/{esc(region)}.html">{esc(short)} 대여소</a>']
    dong = ac.dong_of(r)
    if dong and os.path.exists(os.path.join(DOCS, "분류", "동네", region, city, f"{dong}.html")):
        links.append(f'<a href="../분류/동네/{esc(region)}/{esc(city)}/{esc(dong)}.html">{esc(dong)} 대여소</a>')
    title = f"{name} 자전거 대여소 — {city} 요금·운영시간 | 우아자전거"
    desc = esc(f"{city} {name} 위치·요금·운영시간. {intro}")[:155]
    ld = json.dumps({"@context": "https://schema.org", "@type": "Place", "name": name, "url": url,
                     "address": {"@type": "PostalAddress", "streetAddress": addr, "addressCountry": "KR"},
                     **({"geo": {"@type": "GeoCoordinates", "latitude": c[0], "longitude": c[1]}} if c else {})},
                    ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{desc}">
  <meta name="keywords" content="{esc(name)},{esc(city)} 자전거 대여소,{esc(city)} {esc(name)} 요금">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  {g.HEAD_STYLE}
  <link rel="stylesheet" href="../css/style.css">
  <script type="application/ld+json">{ld}</script>
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <a href="../" class="site-logo"><span class="logo-icon">🚲</span><span class="logo-text">우아자전거</span></a>
    <nav class="header-nav">
      <a href="../">대여소 찾기</a>
      <a href="../지역/" class="active-nav">지역별</a>
      <a href="https://wooahouse.com" target="_blank" rel="noopener">WooaHouse →</a>
    </nav>
  </div>
<script src="../js/wooa-sites-bar.js"></script>
<script src="../js/ad-dev-placeholder.js"></script>
</header>

<section class="region-hero">
  <nav class="breadcrumb-hero">
    <a href="../">홈</a> <span>›</span> <a href="../지역/{esc(region)}.html">{esc(region)}</a> <span>›</span>
    <a href="../지역/{esc(region)}/{esc(city)}.html">{esc(city)}</a> <span>›</span> <span>{esc(name)}</span>
  </nav>
  <h1>🚲 {esc(name)} 자전거 대여소</h1>
  <p class="sub">{esc(addr)}</p>
</section>

<div class="tab-bottom-ad">
  <ins class="adsbygoogle" style="display:inline-block;width:728px;max-width:100%;height:90px"
       data-ad-client="ca-pub-6464921081676309" data-ad-slot="7080296704"></ins>
</div>

<div class="region-layout">
  <div class="region-list-col">
    <section class="seo-section">
      <p>{esc(intro)}</p>
      <h2>이용 정보</h2><table style="width:100%;border-collapse:collapse;font-size:.92rem;">{table}</table>{maps}
      <h2>이용 전 확인할 것</h2><p>{tips} 자전거를 타기 전에는 브레이크와 타이어 공기압을 확인하고 안전모를 착용하세요.</p>
      {near}
      <p>{" · ".join(links)}</p>
      <p><small>출처: 공공데이터포털 전국자전거대여소표준데이터. 운영 상황은 바뀔 수 있습니다.</small></p>
    </section>
  </div>
  <div class="region-aside">
    <div class="mid-ad" style="min-height:600px;">
      <div class="ad-label">📢 광고</div>
      <ins class="adsbygoogle" style="display:inline-block;width:300px;height:600px"
           data-ad-client="ca-pub-6464921081676309" data-ad-slot="6255378195"></ins>
    </div>
  </div>
</div>

{g.COUPANG_HTML}
{ac.RELATED}
<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-grid">
      <div class="footer-col"><p class="footer-logo">🚲 우아자전거</p><p>전국 공공자전거 대여소 정보<br>설치 불필요 · 로그인 불필요</p><a href="https://wooahouse.com" target="_blank" style="color:#10B981;margin-top:8px;display:inline-block;">wooahouse.com →</a></div>
      <div class="footer-col"><p class="footer-heading">정보</p><a href="../privacy.html">개인정보처리방침</a><a href="../">메인으로</a></div>
    </div>
    <div class="footer-bottom"><p>&copy; 2026 WooaHouse. All rights reserved.</p><p>데이터 출처: 공공데이터포털 전국자전거대여소표준데이터</p></div>
{g.COUPANG_DISCLOSURE}  </div>
</footer>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6464921081676309" crossorigin="anonymous"></script>
<script>document.querySelectorAll('ins.adsbygoogle').forEach(function(){{(adsbygoogle=window.adsbygoogle||[]).push({{}});}});</script>
</body>
</html>"""


def run():
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    stations = {}  # slug → (record, region, city) — 완전 중복 행은 하나로
    for region, cities in g.by_region.items():
        for city, recs in cities.items():
            for r in recs:
                stations.setdefault(slug_of(r), (r, region, city))
    pts = [(coords(r), s, r) for s, (r, _, _) in stations.items() if coords(r)]
    city_lists = {}
    for slug, (r, region, city) in stations.items():
        city_lists.setdefault((region, city), []).append((slug, r))
    for slug, (r, region, city) in stations.items():
        c = coords(r)
        nearby = []
        if c:
            nearby = sorted(((km(c, p), s, n) for p, s, n in pts if s != slug and name_of(n) != name_of(r)), key=lambda x: (x[0], x[1]))
            nearby = [(d, n) for d, _, n in nearby[:8] if d <= 15]
        lst = city_lists[(region, city)]
        with open(os.path.join(OUT, f"{slug}.html"), "w", encoding="utf-8") as f:
            f.write(page(r, region, city, nearby, len(lst), sum(1 for _, x in lst if is_free(x))))

    patched = 0
    for (region, city), lst in city_lists.items():
        p = os.path.join(DOCS, "지역", region, f"{city}.html")
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        s = re.sub(re.escape(MARK_A) + r".*?" + re.escape(MARK_B) + r"\n?", "", s, flags=re.S)
        items = "".join(f'<li><a href="../../대여소/{slug}.html">{esc(name_of(r))}</a></li>'
                        for slug, r in sorted(lst, key=lambda x: name_of(x[1])))
        block = f'{MARK_A}<section class="seo-section"><h2>{esc(city)} 대여소별 상세 정보</h2><ul>{items}</ul></section>{MARK_B}\n'
        anchor = '<div class="crosslink-box">'
        s = s.replace(anchor, block + anchor, 1) if anchor in s else s.replace("<footer", block + "<footer", 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
        patched += 1

    sp = os.path.join(DOCS, "sitemap.xml")
    s = open(sp, encoding="utf-8").read()
    s = re.sub(r"  <url><loc>[^<]*/대여소/[^<]*</loc>.*?</url>\n", "", s)
    add = "".join(f"  <url><loc>{BASE_URL}/대여소/{slug}.html</loc><changefreq>monthly</changefreq><priority>0.6</priority></url>\n"
                  for slug in stations)
    with open(sp, "w", encoding="utf-8") as f:
        f.write(s.replace("</urlset>", add + "</urlset>"))
    print(f"대여소 상세 {len(stations)}개, 시군구 페이지 링크 {patched}개")


if __name__ == "__main__":
    run()
