import type { NavItem, RouteDef } from "../../registry";
import { AdminCoursesPage } from "./AdminCoursesPage";
import { GroupsPage } from "./GroupsPage";
import { UsersPage } from "./UsersPage";

export const routes: RouteDef[] = [
  { path: "/admin/courses", element: <AdminCoursesPage />, roles: ["ADMIN"] },
  { path: "/admin/users", element: <UsersPage />, roles: ["ADMIN"] },
  { path: "/admin/groups", element: <GroupsPage />, roles: ["ADMIN"] },
];

export const nav: NavItem[] = [
  { to: "/admin/courses", label: "Курси", roles: ["ADMIN"], order: 10, icon: "📚" },
  { to: "/admin/users", label: "Користувачі", roles: ["ADMIN"], order: 20, icon: "👤" },
  { to: "/admin/groups", label: "Групи", roles: ["ADMIN"], order: 30, icon: "👥" },
];
