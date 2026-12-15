/**
 * Реєстр розширень інтерфейсу. Кожен модуль додає свої сторінки, пункти меню і вкладки
 * окремими файлами — без змін у спільному коді:
 *   *.routes.tsx  — export const routes, nav
 *   *.tab.tsx     — export const tab (вкладка на сторінці курсу)
 *   *.block.tsx   — export const block (блок на сторінці завдання)
 *   *.header.tsx  — export const widget (елемент у верхній панелі)
 */
import type { ComponentType, ReactElement } from "react";
import type { CourseDetail, Role } from "./api/types";

export interface RouteDef {
  path: string;
  element: ReactElement;
  roles?: Role[];
}
export interface NavItem {
  to: string;
  label: string;
  roles: Role[];
  order: number;
  icon: string;
}
export interface CourseTab {
  key: string;
  label: string;
  order: number;
  roles: Role[];
  Component: ComponentType<{ course: CourseDetail; reload: () => void }>;
}
export interface AssignmentBlock {
  order: number;
  Component: ComponentType<{ assignmentId: number }>;
}

type RouteModule = { routes?: RouteDef[]; nav?: NavItem[] };
const routeModules = import.meta.glob<RouteModule>("./pages/**/*.routes.tsx", { eager: true });
const tabModules = import.meta.glob<{ tab: CourseTab }>("./pages/**/*.tab.tsx", { eager: true });
const blockModules = import.meta.glob<{ block: AssignmentBlock }>("./pages/**/*.block.tsx", { eager: true });
const headerModules = import.meta.glob<{ widget: ComponentType }>("./components/**/*.header.tsx", { eager: true });

export const routes: RouteDef[] = Object.values(routeModules).flatMap((m) => m.routes || []);
export const nav: NavItem[] = Object.values(routeModules)
  .flatMap((m) => m.nav || [])
  .sort((a, b) => a.order - b.order);
export const courseTabs: CourseTab[] = Object.values(tabModules)
  .map((m) => m.tab)
  .sort((a, b) => a.order - b.order);
export const assignmentBlocks: AssignmentBlock[] = Object.values(blockModules)
  .map((m) => m.block)
  .sort((a, b) => a.order - b.order);
export const headerWidgets: ComponentType[] = Object.values(headerModules).map((m) => m.widget);
