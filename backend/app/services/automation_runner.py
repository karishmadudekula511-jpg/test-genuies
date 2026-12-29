"""Safe isolated execution of user-approved Playwright automation scripts."""

from __future__ import annotations

import asyncio
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from app.config import SCREENSHOTS_DIR, settings
from app.utils.security import URLSecurityError, validate_public_url


async def _capture_failure_screenshot(target_url: str) -> str | None:
    """Capture an automatic diagnostic screenshot when a Playwright test fails."""
    try:
        from playwright.async_api import async_playwright

        fname = f"fail_exec_{int(time.time() * 1000)}.png"
        out_path = SCREENSHOTS_DIR / fname
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            try:
                page = await browser.new_page(viewport={"width": 1280, "height": 800})
                await page.goto(target_url, wait_until="domcontentloaded", timeout=15000)
                await page.screenshot(path=str(out_path), full_page=False)
                return f"/api/screenshots/{fname}"
            finally:
                await browser.close()
    except Exception:
        return None


async def execute_approved_script(script_content: str, target_url: str) -> dict[str, Any]:
    """
    Execute an explicitly approved Playwright Python script in a temporary isolated file
    with strict timeout and target URL SSRF revalidation.
    """
    if not settings.ALLOW_AUTOMATION_EXECUTION:
        return {
            "status": "Blocked",
            "duration_ms": 0,
            "output": "Automated execution is disabled by server configuration.",
        }

    try:
        validate_public_url(target_url)
    except URLSecurityError as exc:
        return {
            "status": "Blocked",
            "duration_ms": 0,
            "output": f"Execution blocked by SSRF security policy: {exc}",
        }

    # Basic safety check: ensure script does not use dangerous shell/os modules
    lowered = script_content.lower()
    forbidden_tokens = ("subprocess", "os.system", "shutil.rmtree", "eval(", "exec(", "socket.")
    for tok in forbidden_tokens:
        if tok in lowered:
            return {
                "status": "Blocked",
                "duration_ms": 0,
                "output": f"Script rejected by safety policy: disallowed token '{tok}'.",
            }

    t0 = time.perf_counter()
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tmp:
        tmp.write(script_content)
        tmp_path = Path(tmp.name)

    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            str(tmp_path),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=settings.AUTOMATION_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return {
                "status": "Error",
                "duration_ms": int((time.perf_counter() - t0) * 1000),
                "output": f"Execution timed out after {settings.AUTOMATION_TIMEOUT_SECONDS}s.",
            }

        elapsed = int((time.perf_counter() - t0) * 1000)
        out_str = (stdout.decode("utf-8", errors="replace") + "\n" + stderr.decode("utf-8", errors="replace")).strip()
        status = "Pass" if proc.returncode == 0 else "Fail"
        screenshot_path = await _capture_failure_screenshot(target_url) if status != "Pass" else None
        return {
            "status": status,
            "duration_ms": elapsed,
            "output": out_str[:4000] or f"Process exited with code {proc.returncode}.",
            "screenshot_path": screenshot_path,
        }
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
