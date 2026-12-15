import { expect, test } from "@playwright/test";
import { loginAs, unique } from "./helpers";

test("С-1: адміністратор створює курс і зараховує групу", async ({ page }) => {
  const title = unique("Курс");
  await loginAs(page, "admin@test.ua");
  await page.goto("/admin/courses");
  await page.getByLabel("Назва курсу").fill(title);
  await page.getByLabel("Викладач").first().selectOption({ label: "Андрій Руденко" });
  await page.getByRole("button", { name: "Створити курс" }).click();

  const row = page.getByRole("row", { name: new RegExp(title) });
  await row.getByLabel("Група").selectOption({ label: "ПЗ-32" });
  await row.getByRole("button", { name: "Зарахувати групу" }).click();
  await expect(row.getByText("Зараховано 3")).toBeVisible();
});
