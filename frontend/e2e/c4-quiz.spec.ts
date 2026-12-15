import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("С-4: студент проходить тест з таймером", async ({ page }) => {
  await loginAs(page, "student5@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.getByRole("tab", { name: "Тести" }).click();
  await page.getByRole("link", { name: "Тест: архітектурні стилі" }).click();
  await page.getByRole("button", { name: /Почати тест|Продовжити спробу/ }).click();
  await expect(page.getByLabel("Залишок часу")).toContainText("⏱");

  await page.getByLabel("Модульний моноліт").check();
  for (const o of ["Веб-застосунок", "База даних", "Черга повідомлень"]) await page.getByLabel(o).check();
  await page.getByPlaceholder("Ваша відповідь").fill("ADR");
  await page.waitForTimeout(800); // автозбереження відповіді
  await page.getByRole("button", { name: "Завершити тест" }).click();
  await expect(page.getByText("з 4 балів")).toBeVisible();
  await expect(page.locator(".score-big")).toHaveText("4");
});
