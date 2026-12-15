export type Role = "ADMIN" | "TEACHER" | "STUDENT";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  group_id: number | null;
  group_name: string | null;
  is_active: boolean;
}

export interface Course {
  id: number;
  title: string;
  description: string;
  my_role: Role | null;
  teachers: string[];
  students: number;
}

export interface Material {
  id: number;
  title: string;
  kind: "TEXT" | "LINK" | "FILE";
  body: string | null;
  url: string | null;
  file_name: string | null;
  visible_from: string | null;
  is_visible: boolean;
}

export interface Section {
  id: number;
  title: string;
  position: number;
  materials: Material[];
}

export interface CourseDetail extends Course {
  sections: Section[];
}
