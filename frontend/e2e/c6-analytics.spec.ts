import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("С-6: викладач бачить неактивних студентів і надсилає нагадування", async ({ page }) => {
  await loginAs(page, "teacher@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.getByRole("tab", { name: "Аналітика" }).click();
  await expect(page.getByText("Студенти, які відстають або давно не заходили")).toBeVisible();
  await page.getByLabel("Обрати Юлія Марченко").check();
  await page.getByRole("button", { name: /Надіслати нагадування/ }).click();
  await expect(page.getByText("Нагадування надіслано: 1")).toBeVisible();
});
