import { CoursePage } from "./CoursePage";
import { MyCoursesPage } from "./MyCoursesPage";
import type { NavItem, RouteDef } from "../../registry";

export const routes: RouteDef[] = [
  { path: "/courses", element: <MyCoursesPage /> },
  { path: "/courses/:id", element: <CoursePage /> },
];

export const nav: NavItem[] = [{ to: "/courses", label: "Мої курси", roles: ["STUDENT", "TEACHER"], order: 10, icon: "📚" }];
