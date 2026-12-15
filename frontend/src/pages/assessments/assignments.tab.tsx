import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { Badge, Card, Empty, ErrorBox, fmtDate, Loading, relative, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";
import { Assignment, STATUS } from "./types";

function NewAssignment({ courseId, onDone }: { courseId: number; onDone: () => void }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [due, setDue] = useState("");
  const [maxScore, setMaxScore] = useState(10);
  const [error, setError] = useState<unknown>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api(`/courses/${courseId}/assignments`, {
        method: "POST",
        body: { title, description, due_at: new Date(due).toISOString(), max_score: maxScore },
      });
      setTitle("");
      setDescription("");
      setDue("");
      onDone();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <Card title="Нове завдання">
      <form onSubmit={submit}>
        <div className="form-grid">
          <label className="field"><span>Назва</span><input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
          <label className="field"><span>Дедлайн</span><input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} required /></label>
          <label className="field"><span>Максимальний бал</span>
            <input type="number" min={1} value={maxScore} onChange={(e) => setMaxScore(Number(e.target.value))} /></label>
        </div>
        <label className="field"><span>Опис</span><textarea value={description} onChange={(e) => setDescription(e.target.value)} /></label>
        <ErrorBox error={error} />
        <button className="btn btn-primary">Створити завдання</button>
      </form>
    </Card>
  );
}

function AssignmentsTab({ course }: { course: CourseDetail }) {
  const { data, error, reload } = useData(() => api<Assignment[]>(`/courses/${course.id}/assignments`), [course.id]);
  const isTeacher = course.my_role === "TEACHER" || course.my_role === "ADMIN";
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      {isTeacher && <NewAssignment courseId={course.id} onDone={reload} />}
      {data.length === 0 ? <Empty>Завдань ще немає</Empty> : (
        <div className="card">
          <table className="table">
            <thead>
              <tr><th>Завдання</th><th>Дедлайн</th><th>Макс. бал</th><th>{isTeacher ? "Здали" : "Статус"}</th></tr>
            </thead>
            <tbody>
              {data.map((a) => (
                <tr key={a.id}>
                  <td><Link to={`/assignments/${a.id}`}><b>{a.title}</b></Link></td>
                  <td>{fmtDate(a.due_at)} <span className="muted small">({relative(a.due_at)})</span></td>
                  <td>{a.max_score}</td>
                  <td>
                    {isTeacher ? `${a.submitted} з ${course.students}` : (
                      <>
                        <Badge tone={STATUS[a.my_status || "NOT_SUBMITTED"].tone}>{STATUS[a.my_status || "NOT_SUBMITTED"].label}</Badge>
                        {a.my_score !== null && <b style={{ marginLeft: 8 }}>{a.my_score}/{a.max_score}</b>}
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

export const tab: CourseTab = {
  key: "assignments", label: "Завдання", order: 20, roles: ["STUDENT", "TEACHER", "ADMIN"], Component: AssignmentsTab,
};
