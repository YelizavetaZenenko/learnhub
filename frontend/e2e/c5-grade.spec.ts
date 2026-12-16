import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test("С-5: викладач оцінює роботу, студент отримує сповіщення", async ({ page }) => {
  // студент здає роботу
  await loginAs(page, "student3@test.ua");
  await page.goto("/courses");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.getByRole("tab", { name: "Завдання" }).click();
  await page.getByRole("link", { name: "Лабораторна робота 2" }).click();
  await page.getByLabel("Коментар або текст відповіді").fill("ADR-01: модульний моноліт");
  await page.getByRole("button", { name: "Здати" }).click();
  await expect(page.getByText("Спроба 1")).toBeVisible();
  await page.getByRole("button", { name: "Вийти" }).click();

  // викладач оцінює
  await loginAs(page, "teacher@test.ua");
  await page.getByRole("link", { name: "Архітектура ПЗ" }).click();
  await page.getByRole("tab", { name: "Завдання" }).click();
  await page.getByRole("link", { name: "Лабораторна робота 2" }).click();
  await page.getByRole("row", { name: /Дмитро Савчук/ }).click();
  await page.getByLabel("Бал").fill("8");
  await page.getByPlaceholder("Коментар для студента").fill("Добре обґрунтовано");
  await page.getByRole("button", { name: "Зберегти оцінку" }).click();
  await expect(page.getByRole("row", { name: /Дмитро Савчук/ })).toContainText("Оцінено");
  await page.getByRole("button", { name: "Вийти" }).click();

  // студент бачить сповіщення
  await loginAs(page, "student3@test.ua");
  await page.goto("/notifications");
  await expect(page.getByText("Оцінка за «Лабораторна робота 2»: 8 з 10").first()).toBeVisible();
});
