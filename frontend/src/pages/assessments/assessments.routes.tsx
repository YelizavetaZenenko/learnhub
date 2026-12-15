import type { NavItem, RouteDef } from "../../registry";
import { AssignmentPage } from "./AssignmentPage";
import { AttemptPage } from "./AttemptPage";
import { MyGradesPage } from "./MyGradesPage";
import { QuizPage } from "./QuizPage";

export const routes: RouteDef[] = [
  { path: "/assignments/:id", element: <AssignmentPage /> },
  { path: "/quizzes/:id", element: <QuizPage /> },
  { path: "/attempts/:id", element: <AttemptPage />, roles: ["STUDENT"] },
  { path: "/grades", element: <MyGradesPage />, roles: ["STUDENT"] },
];

export const nav: NavItem[] = [{ to: "/grades", label: "Мої оцінки", roles: ["STUDENT"], order: 20, icon: "🏅" }];
