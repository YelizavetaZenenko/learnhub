export interface Assignment {
  id: number;
  course_id: number;
  title: string;
  description: string;
  due_at: string;
  max_score: number;
  my_status: "NOT_SUBMITTED" | "SUBMITTED" | "LATE" | "GRADED" | null;
  my_score: number | null;
  submitted: number | null;
}

export interface Submission {
  id: number;
  assignment_id: number;
  student_id: number;
  student_name: string | null;
  attempt_no: number;
  file_name: string | null;
  text: string | null;
  submitted_at: string;
  is_late: boolean;
  status: "SUBMITTED" | "LATE" | "GRADED";
  grade: { score: number; feedback: string; graded_at: string } | null;
}

export interface Quiz {
  id: number;
  course_id: number;
  title: string;
  time_limit_min: number;
  max_attempts: number;
  opens_at: string | null;
  closes_at: string | null;
  questions_count: number;
  max_points: number;
  attempts_used: number | null;
  best_score: number | null;
  active_attempt_id: number | null;
}

export interface Question {
  id: number;
  type: "SINGLE" | "MULTIPLE" | "SHORT";
  text: string;
  options: string[];
  points: number;
}

export interface Attempt {
  id: number;
  quiz_id: number;
  quiz_title: string;
  started_at: string;
  deadline_at: string;
  finished_at: string | null;
  seconds_left: number;
  score: number | null;
  max_points: number;
  questions: Question[];
  answers: Record<string, unknown>;
}

export interface Gradebook {
  columns: { key: string; title: string; max: number }[];
  rows: { student_id: number; student_name: string; scores: Record<string, number | null>; total: number }[];
}

export const STATUS: Record<string, { label: string; tone: "neutral" | "green" | "amber" | "red" | "blue" }> = {
  NOT_SUBMITTED: { label: "Не здано", tone: "neutral" },
  SUBMITTED: { label: "Здано", tone: "blue" },
  LATE: { label: "Здано із запізненням", tone: "amber" },
  GRADED: { label: "Оцінено", tone: "green" },
};
