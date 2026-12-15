import { expect, Page } from "@playwright/test";

export async function loginAs(page: Page, email: string, password = "password123") {
  await page.goto("/login");
  await page.getByLabel("Електронна пошта").fill(email);
  await page.getByLabel("Пароль").fill(password);
  await page.getByRole("button", { name: "Увійти" }).click();
  await expect(page.getByRole("button", { name: "Вийти" })).toBeVisible();
}

export const unique = (prefix: string) => `${prefix} ${Date.now().toString().slice(-6)}`;
