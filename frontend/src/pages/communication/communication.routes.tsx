import type { NavItem, RouteDef } from "../../registry";
import { AuditPage } from "./AuditPage";
import { CalendarPage } from "./CalendarPage";
import { NotificationsPage } from "./NotificationsPage";

export const routes: RouteDef[] = [
  { path: "/notifications", element: <NotificationsPage /> },
  { path: "/calendar", element: <CalendarPage />, roles: ["STUDENT", "TEACHER"] },
  { path: "/admin/audit", element: <AuditPage />, roles: ["ADMIN"] },
];

export const nav: NavItem[] = [
  { to: "/calendar", label: "Календар", roles: ["STUDENT", "TEACHER"], order: 30, icon: "🗓" },
  { to: "/notifications", label: "Сповіщення", roles: ["STUDENT", "TEACHER"], order: 40, icon: "🔔" },
  { to: "/admin/audit", label: "Журнал дій", roles: ["ADMIN"], order: 40, icon: "🧾" },
];
