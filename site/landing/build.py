"""프로젝트 소개 페이지를 만든다: site/content.*.json 마다 한 장씩, 스타일과 그림을 함께 복사한다.

Usage: python3 site/build.py <output folder>

content.<lang>.json 의 "page" 가 출력 파일 이름이다 (없으면 ko 는 index.html, 그 밖은 <lang>.html).
문구 안의 {a}..{/a} 는 강조색, {m}..{/m} 는 흐린 글씨, {g}..{/g} 는 초록, {r}..{/r} 는 빨강으로 칠한다.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent
TONES = {"a": "ac", "m": "mu", "g": "ok", "r": "bad", "y": "warn"}
TONE = re.compile(r"\{(a|m|g|r|y)\}(.*?)\{/\1\}")
SPARKS = ('<svg class="sparks" aria-hidden="true" viewBox="0 0 88 96"><path fill="#ffca32" stroke="#171722" stroke-width="3" '
          'd="M38 5Q41 39 71 44Q39 49 35 83Q31 49 4 44Q34 39 38 5Z"/><path fill="var(--accent)" d="M71 60Q73 75 88 77Q74 80 71 95Q68 80 54 77Q69 74 71 60Z"/></svg>')
RAYS = ('<svg class="rays" aria-hidden="true" viewBox="0 0 82 68"><path d="m10 38 4-31m12 34L51 9M40 54l35-8" fill="none" '
        'stroke="var(--accent)" stroke-width="7" stroke-linecap="round"/></svg>')
UNDERLINE = ('<svg viewBox="0 0 253 24" preserveAspectRatio="none" aria-hidden="true"><path d="M4 17Q128 -3 248 10Q173 9 123 20" fill="none" '
             'stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="7"/></svg>')


def code_line(text: str) -> str:
    """코드 한 줄: 먼저 이스케이프하고 색 표시만 span 으로 바꾼다"""
    escaped = html.escape(text, quote=False)
    return TONE.sub(lambda m: f'<span class="{TONES[m.group(1)]}">{m.group(2)}</span>', escaped) or " "


def window(box: dict, kind: str) -> str:
    lines = "\n".join(code_line(line) for line in box["lines"])
    title = html.escape(box.get("title", ""))
    return (f'<figure class="win {kind}"><figcaption><i></i><i></i><i></i><span>{title}</span></figcaption>'
            f'<pre><code>{lines}</code></pre></figure>')


def command(step: dict, index: int, c: dict) -> str:
    tabs = step.get("tabs") or []
    if not tabs:
        return ""
    name = f"tab{index}"
    switch = ""
    if len(tabs) > 1:
        radios = "".join(
            f'<label><input type="radio" name="{name}" value="{i}"{" checked" if i == 0 else ""}><span>{html.escape(t["label"])}</span></label>'
            for i, t in enumerate(tabs))
        switch = f'<div class="switch" role="group" aria-label="{html.escape(c["choose"])}">{radios}</div>'
    codes = "".join(f'<code data-tab="{i}">{html.escape(t["code"])}</code>' for i, t in enumerate(tabs))
    return (f'{switch}<div class="command">{codes}'
            f'<button type="button" hidden>{html.escape(c["copy"])}</button></div><small role="status"></small>')


def render(c: dict) -> str:
    h = c["hero"]
    links = c.get("links", [])
    other = c.get("other")
    other_link = (f'<a href="{other["href"]}" hreflang="{other["lang"]}" lang="{other["lang"]}">{other["name"]}</a>'
                  if other else "")
    alternates = "".join(f'<link rel="alternate" hreflang="{a["lang"]}" href="{a["href"]}">' for a in c.get("alternates", []))
    nav = "".join(f'<a href="#{key}">{label}</a>' for key, label in c["nav"].items())
    docs = c.get("docs")  # 문서나 위키: 상단 메뉴 끝과 첫 화면 버튼으로 바로 간다
    if docs:
        nav += f'<a href="{docs["href"]}">{docs["label"]} <span aria-hidden="true">↗</span></a>'
    actions = (f'<a class="pill" href="{h["cta_href"]}">{h["cta"]} <span aria-hidden="true">{"↓" if h["cta_href"].startswith("#") else "↗"}</span></a>'
               + (f'<a href="{h["second_href"]}">{h["second"]} <span aria-hidden="true">{"↓" if h["second_href"].startswith("#") else "↗"}</span></a>' if h.get("second") else ""))
    stage = window(c["card"], "paper")
    if c.get("output"):
        stage += window(c["output"], "ink")
    quote = (f'<section class="say"><div class="wrap quote"><span class="badge" aria-hidden="true">{c["mark"]}</span>'
             f'<blockquote>{c["quote"]}</blockquote></div></section>' if c.get("quote") else "")
    f = c["features"]
    cards = "".join(f'<article class="card"><b aria-hidden="true">{i:02d}</b><h3>{it["h"]}</h3><p>{it["p"]}</p></article>'
                    for i, it in enumerate(f["items"], 1))
    s = c["start"]
    steps = "".join(f'<li><h3>{st["h"]}</h3>{"<p>" + st["p"] + "</p>" if st.get("p") else ""}{command(st, i, c)}</li>'
                    for i, st in enumerate(s["steps"]))
    table = ""
    if c.get("table"):
        t = c["table"]
        head = "".join(f'<th scope="col">{x}</th>' for x in t["head"])
        rows = "".join(f'<tr><th scope="row">{r[0]}</th><td><span class="{r[2] if len(r) > 2 else "ok"}">{r[1]}</span></td></tr>'
                       for r in t["rows"])
        note = f'<p class="reads">{t["note"]}</p>' if t.get("note") else ""
        table = (f'<section id="{t.get("id", "table")}" class="wrap chapter"><div><h2>{t["title"]}</h2><p class="lead">{t["lead"]}</p></div>'
                 f'<div><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>{note}</div></section>')
    q = c["faq"]
    faq = "".join(f'<details><summary>{it["q"]}</summary><p>{it["a"]}</p></details>' for it in q["items"])
    foot = "".join(f'<a href="{l["href"]}">{l["label"]}</a>' for l in links)
    style = (f':root{{--accent:{c["accent"]};--accent-deep:{c["accent_deep"]};--tint:{c["tint"]};--ring:{c["ring"]}}}')
    return f"""<!doctype html>
<html lang="{c['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{c['title']}</title>
<meta name="description" content="{html.escape(c['description'])}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(c['title'])}">
<meta property="og:description" content="{html.escape(c['description'])}">
{alternates}
<link rel="icon" href="img/mark.svg">
<link rel="preload" as="font" type="font/woff2" href="img/manrope-latin.woff2" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="style.css">
<style>{style}</style>
</head>
<body id="top">
<a class="skip" href="#main">{c['skip']}</a>
<header class="wrap">
  <a class="brand" href="#top"><img width="40" height="40" src="img/mark.svg" alt="">{c['brand']}</a>
  <nav aria-label="{c['nav_label']}">{nav}</nav>
  <nav aria-label="{c['links_label']}">{other_link}<a class="pill" href="{c['repo_url']}">GitHub <span aria-hidden="true">↗</span></a></nav>
</header>
<main id="main">
  <section class="hero wrap">
    <div class="pitch">
      <p class="tag">{h['tag']}</p>
      <h1>{h['h1_1']}<br><em>{h['h1_em']}{UNDERLINE}</em> {h.get('h1_3', '')}</h1>
      <p class="lead">{h['lead']}</p>
      <div class="actions">{actions}</div>
    </div>
    <div class="stage"><div class="tape"></div>{stage}{SPARKS}{RAYS}</div>
  </section>
  {quote}
  <section id="features" class="wrap">
    <div class="intro"><h2>{f['title']}</h2><p class="lead">{f['lead']}</p></div>
    <div class="cards">{cards}</div>
  </section>
  <section id="start">
    <div class="wrap chapter">
      <div><h2>{s['title']}</h2><p class="lead">{s['lead']}</p></div>
      <ol>{steps}</ol>
    </div>
  </section>
  {table}
  <section class="wrap chapter" id="faq">
    <h2>{q['title']}</h2>
    <div>{faq}</div>
  </section>
</main>
<footer>
  <div class="wrap">
    <a class="brand" href="#top"><img width="40" height="40" src="img/mark.svg" alt="">{c['brand']}</a>
    {foot}
    <a href="#top">{c['back_top']} ↑</a>
    <small>{c['footnote']}</small>
  </div>
</footer>
<script>
  // 고른 탭의 명령만 보이고, 복사도 보이는 그 명령만 한다.
  for (const step of document.querySelectorAll('#start li')) {{
    const button = step.querySelector('.command button');
    if (!button) continue;
    const status = step.querySelector('[role=status]');
    const visible = () => {{
      const picked = step.querySelector('input:checked');
      return step.querySelector(`code[data-tab="${{picked ? picked.value : 0}}"]`);
    }};
    const show = () => step.querySelectorAll('.command code').forEach(code => code.hidden = code !== visible());
    show();
    step.addEventListener('change', () => {{ show(); status.textContent = ''; }});
    button.hidden = false;
    button.addEventListener('click', async () => {{
      try {{ await navigator.clipboard.writeText(visible().innerText); status.textContent = {json.dumps(c['copied'], ensure_ascii=False)}; }}
      catch {{ status.textContent = {json.dumps(c['copy_failed'], ensure_ascii=False)}; }}
    }});
  }}
  // 글은 숨기지 않고, 카드가 처음 보일 때만 살짝 내려앉는다.
  if ('IntersectionObserver' in window) {{
    const land = new IntersectionObserver(entries => {{
      for (const entry of entries) if (entry.isIntersecting) {{ entry.target.classList.add('land'); land.unobserve(entry.target); }}
    }}, {{threshold: 0.25}});
    document.querySelectorAll('.quote, .card').forEach(item => land.observe(item));
  }}
</script>
</body>
</html>
"""


def build(output: Path) -> None:
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    pages = sorted(SITE.glob("content.*.json"))
    if not pages:
        raise SystemExit("site/content.<lang>.json 이 없습니다")
    for path in pages:
        content = json.loads(path.read_text(encoding="utf-8"))
        lang = content["lang"]
        name = content.get("page") or ("index.html" if lang == "ko" else f"{lang}.html")
        with open(output / name, "w", encoding="utf-8", newline="\n") as f:  # Python 3.9 호환
            f.write(render(content))
    shutil.copy2(SITE / "style.css", output)
    shutil.copytree(SITE / "img", output / "img", dirs_exist_ok=True)
    for extra in SITE.glob("extra/*"):  # 페이지 말고 그대로 올릴 파일 (예: app-ads.txt)
        shutil.copy2(extra, output)
    (output / ".nojekyll").write_text("", encoding="utf-8")


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    build(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
