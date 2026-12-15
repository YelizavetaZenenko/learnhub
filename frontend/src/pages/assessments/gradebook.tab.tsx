import { getTokens } from "../../api/client";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { ErrorBox, Loading, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";
import { Gradebook } from "./types";

async function downloadCsv(courseId: number) {
  const r = await fetch(`/api/v1/courses/${courseId}/gradebook`, {
    headers: { Accept: "text/csv", Authorization: `Bearer ${getTokens()?.access_token}` },
  });
  const blob = await r.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `gradebook-${courseId}.csv`;
  a.click();
}

function GradebookTab({ course }: { course: CourseDetail }) {
  const { data, error } = useData(() => api<Gradebook>(`/courses/${course.id}/gradebook`), [course.id]);
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <div className="card">
      <div className="card-head">
        <h2>Журнал оцінок</h2>
        <button className="btn" onClick={() => downloadCsv(course.id)}>⬇ Експорт CSV</button>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Студент</th>
              {data.columns.map((c) => <th key={c.key}>{c.title}<div className="small">з {c.max}</div></th>)}
              <th>Разом</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <tr key={r.student_id}>
                <td>{r.student_name}</td>
                {data.columns.map((c) => <td key={c.key}>{r.scores[c.key] ?? <span className="muted">—</span>}</td>)}
                <td><b>{r.total}</b></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export const tab: CourseTab = { key: "gradebook", label: "Журнал оцінок", order: 60, roles: ["TEACHER", "ADMIN"], Component: GradebookTab };
