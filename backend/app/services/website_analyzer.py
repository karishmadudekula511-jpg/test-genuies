"""Safe Playwright-based website analyzer with SSRF protection and responsive captures."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from app.config import SCREENSHOTS_DIR, settings
from app.services.element_detector import compute_dom_fingerprint, extract_elements_from_html
from app.utils.security import URLSecurityError, validate_navigation_target, validate_public_url

logger = logging.getLogger(__name__)


DOM_INSPECTION_JS = r"""
() => {
  const interactiveSelector = 'form, input, button, select, textarea, a, img, h1, h2, h3, h4, h5, h6, label';
  const nodes = Array.from(document.querySelectorAll(interactiveSelector)).slice(0, 260);
  const liveElements = nodes.map((el) => {
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);
    const isVisible = style.display !== 'none' && style.visibility !== 'hidden' && parseFloat(style.opacity || '1') > 0 && (rect.width > 0 || rect.height > 0);
    let selector = el.tagName.toLowerCase();
    if (el.id) selector = '#' + CSS.escape(el.id);
    else if (el.getAttribute('name')) selector = `${el.tagName.toLowerCase()}[name="${el.getAttribute('name')}"]`;
    return {
      tag: el.tagName.toLowerCase(),
      id: el.id || '',
      name: el.getAttribute('name') || '',
      text: (el.innerText || el.textContent || '').trim().slice(0, 60),
      selector,
      is_visible: isVisible,
      bounding_box: {
        x: Math.round(rect.x),
        y: Math.round(rect.y),
        width: Math.round(rect.width),
        height: Math.round(rect.height),
      },
      color: style.color,
      backgroundColor: style.backgroundColor,
      fontSize: style.fontSize,
    };
  });

  // Detect visual layout heuristics
  const visualHeuristics = [];
  const docWidth = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > docWidth + 4) {
    visualHeuristics.push({
      type: 'horizontal_overflow',
      description: `Page content overflows horizontal viewport by ${document.documentElement.scrollWidth - docWidth}px.`,
      location: 'document.documentElement',
      severity: 'Medium',
      suggestion: 'Review wide containers, fixed-width elements, or missing responsive CSS rules.'
    });
  }

  // Broken images
  const brokenImages = Array.from(document.querySelectorAll('img')).filter(
    img => img.complete && img.naturalWidth === 0
  );
  brokenImages.slice(0, 10).forEach((img, idx) => {
    visualHeuristics.push({
      type: 'broken_image',
      description: `Image failed to load or has zero natural width (${img.getAttribute('src') || 'no src'}).`,
      location: img.id ? `#${img.id}` : `img[${idx + 1}]`,
      severity: 'High',
      suggestion: 'Verify the image URL, asset deployment, or fallback handling.'
    });
  });

  // Clipped text or elements outside viewport
  const allVisible = liveElements.filter(e => e.is_visible);
  const clipped = allVisible.filter(e => e.bounding_box.x + e.bounding_box.width > docWidth + 15);
  clipped.slice(0, 8).forEach(el => {
    visualHeuristics.push({
      type: 'clipped_content',
      description: `Element <${el.tag}> (${el.text || el.id || el.selector}) extends past right viewport boundary.`,
      location: el.selector,
      severity: 'Medium',
      suggestion: 'Add responsive wrapping or max-width: 100% to prevent horizontal clipping.'
    });
  });

  // Overlap check among visible buttons/inputs
  const controls = allVisible.filter(e => ['button', 'input', 'select', 'a'].includes(e.tag) && e.bounding_box.width > 8 && e.bounding_box.height > 8).slice(0, 80);
  let overlapCount = 0;
  for (let i = 0; i < controls.length; i++) {
    for (let j = i + 1; j < controls.length; j++) {
      const a = controls[i].bounding_box;
      const b = controls[j].bounding_box;
      const overlapX = Math.max(0, Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x));
      const overlapY = Math.max(0, Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y));
      if (overlapX > 6 && overlapY > 6) {
        overlapCount++;
        if (overlapCount <= 5) {
          visualHeuristics.push({
            type: 'overlapping_elements',
            description: `Interactive controls ${controls[i].selector} and ${controls[j].selector} appear to overlap.`,
            location: `${controls[i].selector} / ${controls[j].selector}`,
            severity: 'High',
            suggestion: 'Inspect CSS positioning, z-index, and flex/grid spacing between adjacent controls.'
          });
        }
      }
    }
  }

  // Color contrast sampling (simple relative luminance check for visible text controls)
  function parseRgb(str) {
    const m = (str || '').match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    return m ? [parseInt(m[1]), parseInt(m[2]), parseInt(m[3])] : null;
  }
  function lum(rgb) {
    const [r, g, b] = rgb.map(v => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  const lowContrastSamples = [];
  for (const el of nodes.slice(0, 60)) {
    const st = window.getComputedStyle(el);
    if (st.display === 'none' || !el.innerText || !el.innerText.trim()) continue;
    const fg = parseRgb(st.color);
    const bg = parseRgb(st.backgroundColor);
    if (fg && bg && !(bg[0] === 0 && bg[1] === 0 && bg[2] === 0 && st.backgroundColor.includes('0)'))) {
      const l1 = lum(fg);
      const l2 = lum(bg);
      const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      if (ratio < 4.5) {
        lowContrastSamples.push({
          selector: el.id ? '#' + el.id : el.tagName.toLowerCase(),
          text: el.innerText.trim().slice(0, 40),
          ratio: Math.round(ratio * 100) / 100,
          color: st.color,
          background: st.backgroundColor,
        });
      }
    }
  }

  // API / OpenAPI / docs link discovery
  const apiLinks = [];
  document.querySelectorAll('a[href]').forEach(a => {
    const href = a.getAttribute('href') || '';
    const txt = (a.innerText || '').toLowerCase();
    if (/swagger|openapi|api-docs|graphql|redoc|\/api\b|developer/i.test(href + ' ' + txt)) {
      apiLinks.push({ href: a.href, text: (a.innerText || '').trim().slice(0, 80) });
    }
  });

  return {
    domNodesCount: document.querySelectorAll('*').length,
    liveElements,
    visualHeuristics,
    lowContrastSamples: lowContrastSamples.slice(0, 10),
    apiLinks: apiLinks.slice(0, 15),
    viewportMetrics: {
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
      overflowPx: Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth),
      hiddenNavItems: Array.from(document.querySelectorAll('nav a')).filter(a => window.getComputedStyle(a).display === 'none').length,
      visibleElementsCount: allVisible.length,
      clippedElementsCount: clipped.length,
    }
  };
}
"""


async def analyze_website_url(
    url: str,
    analysis_id: int,
    capture_responsive: bool = True,
) -> dict[str, Any]:
    """
    Safely load a public URL using Playwright (with SSRF route guards) or fallback HTTP+BS4,
    extract DOM, detect elements, capture screenshots, and measure responsive viewports.
    """
    normalized_url, resolved_ips = validate_public_url(url)
    start_ts = time.perf_counter()

    html_content = ""
    final_url = normalized_url
    page_title = ""
    meta_description = ""
    http_status = None
    security_headers: dict[str, str] = {}
    screenshot_rel_path: str | None = None
    responsive_results: list[dict[str, Any]] = []
    live_data: dict[str, Any] = {}
    playwright_used = False
    warnings: list[str] = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )
            context = await browser.new_context(
                viewport={"width": 1440, "height": 900},
                ignore_https_errors=False,
                java_script_enabled=True,
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
            )

            # Enforce SSRF validation on every request and redirect (with per-scan host cache for speed)
            host_cache: dict[str, bool] = {}

            async def handle_route(route):
                req_url = route.request.url
                parsed_req = urlparse(req_url)
                host_key = f"{parsed_req.scheme}://{parsed_req.netloc}"
                if parsed_req.scheme in ("http", "https") and host_key in host_cache:
                    allowed = host_cache[host_key]
                else:
                    allowed = validate_navigation_target(req_url)
                    if parsed_req.scheme in ("http", "https"):
                        host_cache[host_key] = allowed
                if not allowed:
                    logger.warning("Blocked restricted navigation target: %s", req_url)
                    await route.abort()
                    return
                await route.continue_()

            await context.route("**/*", handle_route)
            page = await context.new_page()
            page.set_default_timeout(settings.ANALYSIS_TIMEOUT_SECONDS * 1000)

            response = await page.goto(
                normalized_url,
                wait_until="domcontentloaded",
                timeout=settings.ANALYSIS_TIMEOUT_SECONDS * 1000,
            )
            try:
                await page.wait_for_load_state("networkidle", timeout=1500)
            except Exception:
                pass

            final_url = page.url
            # Revalidate final URL after any redirects
            validate_public_url(final_url)

            if response:
                http_status = response.status
                raw_headers = await response.all_headers()
                for h_name in (
                    "content-security-policy",
                    "strict-transport-security",
                    "x-frame-options",
                    "x-content-type-options",
                    "referrer-policy",
                    "permissions-policy",
                    "access-control-allow-origin",
                ):
                    if h_name in raw_headers:
                        security_headers[h_name] = raw_headers[h_name][:300]

            raw_html = await page.content()
            if len(raw_html.encode("utf-8", errors="ignore")) > settings.MAX_PAGE_SIZE_BYTES:
                html_content = raw_html[: settings.MAX_PAGE_SIZE_BYTES // 2]
                warnings.append("Page HTML exceeded size limit and was truncated safely.")
            else:
                html_content = raw_html

            page_title = (await page.title()) or ""
            lower_html = html_content.lower()
            if (
                http_status in (403, 429)
                and any(
                    marker in lower_html or marker in page_title.lower()
                    for marker in ("cf-turnstile", "just a moment", "verify you are human", "attention required", "captcha")
                )
            ):
                warnings.append(
                    "Target website is gated by an anti-bot/CAPTCHA challenge (e.g. Cloudflare). "
                    "TestGenius AI does not bypass CAPTCHAs or anti-bot protections."
                )
            live_data = await page.evaluate(DOM_INSPECTION_JS)

            desktop_shot_name = f"analysis_{analysis_id}_desktop.png"
            desktop_shot_path = SCREENSHOTS_DIR / desktop_shot_name
            await page.screenshot(path=str(desktop_shot_path), full_page=False)
            screenshot_rel_path = f"/api/screenshots/{desktop_shot_name}"

            vm = live_data.get("viewportMetrics", {})
            responsive_results.append(
                {
                    "viewport_name": "Desktop",
                    "width": 1440,
                    "height": 900,
                    "has_horizontal_overflow": vm.get("overflowPx", 0) > 4,
                    "overflow_px": vm.get("overflowPx", 0),
                    "visible_elements_count": vm.get("visibleElementsCount", 0),
                    "hidden_nav_items": vm.get("hiddenNavItems", 0),
                    "clipped_elements_count": vm.get("clippedElementsCount", 0),
                    "layout_notes": "Desktop 1440x900 baseline viewport inspection.",
                    "screenshot_path": screenshot_rel_path,
                }
            )

            if capture_responsive:
                for vp_name, w, h in (("Tablet", 768, 1024), ("Mobile", 390, 844)):
                    await page.set_viewport_size({"width": w, "height": h})
                    await page.wait_for_timeout(150)
                    vp_data = await page.evaluate(DOM_INSPECTION_JS)
                    vp_vm = vp_data.get("viewportMetrics", {})
                    shot_name = f"analysis_{analysis_id}_{vp_name.lower()}.png"
                    shot_path = SCREENSHOTS_DIR / shot_name
                    await page.screenshot(path=str(shot_path), full_page=False)
                    overflow_px = vp_vm.get("overflowPx", 0)
                    note = (
                        f"Horizontal overflow of {overflow_px}px detected at {w}x{h}."
                        if overflow_px > 4
                        else f"Layout fits cleanly within {w}x{h} viewport."
                    )
                    responsive_results.append(
                        {
                            "viewport_name": vp_name,
                            "width": w,
                            "height": h,
                            "has_horizontal_overflow": overflow_px > 4,
                            "overflow_px": overflow_px,
                            "visible_elements_count": vp_vm.get("visibleElementsCount", 0),
                            "hidden_nav_items": vp_vm.get("hiddenNavItems", 0),
                            "clipped_elements_count": vp_vm.get("clippedElementsCount", 0),
                            "layout_notes": note,
                            "screenshot_path": f"/api/screenshots/{shot_name}",
                        }
                    )

            await context.close()
            await browser.close()
            playwright_used = True
    except URLSecurityError:
        raise
    except Exception as pw_exc:
        logger.warning("Playwright execution fell back to HTTP+BS4 for %s: %s", normalized_url, pw_exc)
        warnings.append(f"Headless browser fallback used: {str(pw_exc)[:180]}")
        async with httpx.AsyncClient(
            timeout=settings.ANALYSIS_TIMEOUT_SECONDS,
            follow_redirects=False,
            headers={"User-Agent": "TestGeniusAI-Analyzer/1.0"},
        ) as client:
            current_url = normalized_url
            resp = None
            for _ in range(settings.MAX_REDIRECTS + 1):
                validate_public_url(current_url)
                resp = await client.get(current_url)
                if resp.is_redirect and resp.headers.get("location"):
                    current_url = urljoin(current_url, resp.headers["location"])
                    continue
                break
            if resp is None:
                raise RuntimeError("No HTTP response received.")
            final_url = str(resp.url)
            http_status = resp.status_code
            for h_name in (
                "content-security-policy",
                "strict-transport-security",
                "x-frame-options",
                "x-content-type-options",
                "referrer-policy",
                "permissions-policy",
            ):
                if h_name in resp.headers:
                    security_headers[h_name] = resp.headers[h_name][:300]
            html_content = resp.text[: settings.MAX_PAGE_SIZE_BYTES]

    load_time_ms = int((time.perf_counter() - start_ts) * 1000)

    soup = BeautifulSoup(html_content or "", "lxml")
    if not page_title and soup.title:
        page_title = soup.title.get_text(" ", strip=True)[:400]
    meta_tag = soup.find("meta", attrs={"name": "description"})
    if meta_tag and meta_tag.get("content"):
        meta_description = str(meta_tag.get("content"))[:800]

    elements = extract_elements_from_html(html_content, live_data.get("liveElements"))
    dom_hash, elements_fingerprint = compute_dom_fingerprint(elements)
    links_fingerprint = [
        {
            "text": el.get("accessible_name") or el.get("element_name"),
            "href": (el.get("attributes") or {}).get("href"),
        }
        for el in elements
        if el.get("element_type") == "nav_link"
    ]

    parsed_final = urlparse(final_url)

    return {
        "normalized_url": normalized_url,
        "final_url": final_url,
        "domain": parsed_final.hostname or "",
        "resolved_ips": resolved_ips,
        "page_title": page_title or parsed_final.hostname or "Untitled Page",
        "meta_description": meta_description,
        "http_status": http_status,
        "load_time_ms": load_time_ms,
        "dom_nodes_count": live_data.get("domNodesCount") or len(soup.find_all(True)),
        "playwright_used": playwright_used,
        "warnings": warnings,
        "security_headers": security_headers,
        "screenshot_path": screenshot_rel_path,
        "elements": elements,
        "dom_hash": dom_hash,
        "elements_fingerprint": elements_fingerprint,
        "links_fingerprint": links_fingerprint,
        "visual_heuristics": live_data.get("visualHeuristics", []),
        "low_contrast_samples": live_data.get("lowContrastSamples", []),
        "api_links": live_data.get("apiLinks", []),
        "responsive_results": responsive_results,
        "html_excerpt": BeautifulSoup(html_content or "", "lxml").get_text(" ", strip=True)[:3500],
    }
