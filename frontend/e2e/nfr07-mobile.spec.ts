import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test.use({ viewport: { width: 360, height: 780 } });

for (const path of ["/courses", "/calendar", "/grades", "/notifications"]) {
  test(`NFR-07: ${path} без горизонтальної прокрутки на 360 px`, async ({ page }) => {
    await loginAs(page, "student@test.ua");
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const width = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(width).toBeLessThanOrEqual(360);
  });
}
