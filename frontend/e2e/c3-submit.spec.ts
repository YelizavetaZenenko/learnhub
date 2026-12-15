import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("студент здає роботу", async ({ page }) => {
  await loginAs(page, "student@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.getByRole("tab", { name: "Завдання" }).click();
  await page.getByRole("link", { name: "Лабораторна робота 1" }).click();
  await page.setInputFiles("input[type=file]",
                          "e2e/files/report.pdf");
  await page.getByRole("button", { name: "Здати" }).click();
  await expect(page.getByText("Здано", { exact: true }).first()).toBeVisible();
});
