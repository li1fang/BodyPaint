import { test, expect } from "@playwright/test";

test("viewer renders a nonblank canvas on desktop and mobile", async ({ page }, testInfo) => {
  await page.goto("/");
  await expect(page.locator("#viewport canvas")).toBeVisible();
  await expect(page.locator("#status")).toContainText("debug body");
  await page.waitForTimeout(500);
  const pixel = await page.locator("#viewport canvas").evaluate((canvas) => {
    const context = canvas.getContext("webgl2") || canvas.getContext("webgl");
    if (!context) return { ok: false };
    const width = canvas.width;
    const height = canvas.height;
    const data = new Uint8Array(4);
    const points = [
      [0.5, 0.5],
      [0.4, 0.5],
      [0.6, 0.5],
      [0.5, 0.4],
      [0.5, 0.6],
    ];
    for (const [px, py] of points) {
      context.readPixels(Math.floor(width * px), Math.floor(height * py), 1, 1, context.RGBA, context.UNSIGNED_BYTE, data);
      if (data[0] + data[1] + data[2] > 0) return { ok: true };
    }
    return { ok: false };
  });
  expect(pixel.ok).toBe(true);
  await page.screenshot({ path: `test-results/bodypaint-viewer-${testInfo.project.name}.png`, fullPage: true });
});
