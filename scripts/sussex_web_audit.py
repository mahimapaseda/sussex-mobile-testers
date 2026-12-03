#!/usr/bin/env python3
"""Layout overflow audit for Sussex College (MAT web personas + tablet)."""
from __future__ import annotations

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "runs" / "local-sussex-web"
URLS = [
    ("home", "https://www.sussexcollege.lk/"),
    ("register", "https://www.sussexcollege.lk/register-now/"),
]
VIEWPORTS = [
    ("tom_iPhone_SE", 375, 667, True),
    ("amelie_Pixel_7", 412, 915, True),
    ("lena_iPhone_15_Pro_Max", 430, 932, True),
    ("arjun_Galaxy_S24", 360, 780, True),
    ("tablet_768", 768, 1024, True),
    ("tablet_1024", 1024, 768, False),
]

OVERFLOW_JS = """
() => {
  const doc = document.documentElement;
  const body = document.body;
  const clientW = doc.clientWidth;
  const scrollW = Math.max(doc.scrollWidth, body ? body.scrollWidth : 0);
  const offenders = [];
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) continue;
    if (r.right > clientW + 1 || r.left < -1) {
      const style = getComputedStyle(el);
      if (style.position === 'fixed' || style.position === 'sticky') continue;
      const tag = el.tagName.toLowerCase();
      const cls = (el.className && typeof el.className === 'string') ? el.className.slice(0, 80) : '';
      offenders.push({
        tag,
        class: cls,
        left: Math.round(r.left),
        right: Math.round(r.right),
        width: Math.round(r.width),
        text: (el.innerText || '').trim().slice(0, 60),
      });
      if (offenders.length >= 12) break;
    }
  }
  return {
    clientWidth: clientW,
    scrollWidth: scrollW,
    overflowX: scrollW > clientW + 2,
    delta: scrollW - clientW,
    offenders,
  };
}
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    findings: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for name, width, height, is_mobile in VIEWPORTS:
            for page_id, url in URLS:
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    is_mobile=is_mobile,
                    has_touch=True,
                    device_scale_factor=2 if width < 500 else 1,
                )
                page = context.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(1800)
                metrics = page.evaluate(OVERFLOW_JS)
                shot = OUT / f"{name}__{page_id}.png"
                page.screenshot(path=str(shot), full_page=False)
                item = {
                    "persona": name,
                    "page": page_id,
                    "url": url,
                    "viewport": {"width": width, "height": height},
                    "screenshot": shot.name,
                    **metrics,
                }
                findings.append(item)
                print(json.dumps({k: item[k] for k in ("persona", "page", "overflowX", "delta", "clientWidth", "scrollWidth")}, ensure_ascii=True))
                context.close()
        browser.close()

    (OUT / "findings.json").write_text(json.dumps(findings, indent=2), encoding="utf-8")
    lines = [
        "# Sussex web responsive audit (local MAT-style)",
        "",
        "Viewports: MAT web personas (tom/amelie/lena/arjun) + tablet 768 / 1024.",
        "Pages: home + register-now.",
        "",
        "## Overflow summary",
        "",
    ]
    bad = [f for f in findings if f.get("overflowX")]
    if not bad:
        lines.append("No horizontal overflow detected.")
    else:
        for f in bad:
            lines.append(
                f"- **{f['persona']} / {f['page']}**: scrollWidth {f['scrollWidth']} vs client {f['clientWidth']} (delta {f['delta']})"
            )
            for off in f.get("offenders") or []:
                lines.append(
                    f"  - `{off['tag']}.{off['class']}` right={off['right']} text={off['text']!r}"
                )
    lines.extend(["", "## All captures", ""])
    for f in findings:
        flag = "OVERFLOW" if f.get("overflowX") else "ok"
        lines.append(f"- {f['screenshot']}: {flag}")
    (OUT / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / 'SUMMARY.md'} ({len(bad)} overflow cases)")


if __name__ == "__main__":
    main()
