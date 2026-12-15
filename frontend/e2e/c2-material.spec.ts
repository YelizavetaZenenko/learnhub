import { expect, test } from "@playwright/test";
import { loginAs, unique } from "./helpers";

test("С-2: викладач публікує матеріал, студент його бачить", async ({ page }) => {
  const title = unique("Лекція");
  await loginAs(page, "teacher@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.locator(".section", { hasText: "Тиждень 3" }).getByRole("button", { name: "+ Матеріал" }).click();
  await page.getByLabel("Назва матеріалу").fill(title);
  await page.getByLabel("Тип").selectOption("TEXT");
  await page.getByLabel("Текст", { exact: true }).fill("Конспект лекції про ADR");
  await page.getByRole("button", { name: "Додати матеріал" }).click();
  await expect(page.getByText(title)).toBeVisible();

  await page.getByRole("button", { name: "Вийти" }).click();
  await loginAs(page, "student2@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await expect(page.getByText(title)).toBeVisible();
});
