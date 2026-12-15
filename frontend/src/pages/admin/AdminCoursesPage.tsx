import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { Course, User } from "../../api/types";
import { Card, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

interface Group { id: number; name: string; students: number }

function EnrollRow({ course, groups, teachers, onDone }: { course: Course; groups: Group[]; teachers: User[]; onDone: () => void }) {
  const [groupId, setGroupId] = useState("");
  const [teacherId, setTeacherId] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState<unknown>(null);

  async function enroll(body: object) {
    setError(null);
    try {
      const r = await api<{ added: number; skipped: number }>(`/courses/${course.id}/enrollments`, { method: "POST", body });
      setMsg(`Зараховано ${r.added}${r.skipped ? `, пропущено ${r.skipped}` : ""}`);
      onDone();
    } catch (e) {
      setError(e);
    }
  }

  return (
    <tr>
      <td><Link to={`/courses/${course.id}`}><b>{course.title}</b></Link><div className="muted small">{course.description}</div></td>
      <td>{course.teachers.join(", ") || "—"}</td>
      <td>{course.students}</td>
      <td>
        <div className="row">
          <select value={groupId} onChange={(e) => setGroupId(e.target.value)} style={{ width: 150 }} aria-label="Група">
            <option value="">Група…</option>
            {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
          </select>
          <button className="btn btn-sm btn-primary" disabled={!groupId}
            onClick={() => enroll({ group_id: Number(groupId), role: "STUDENT" })}>Зарахувати групу</button>
        </div>
        <div className="row" style={{ marginTop: 6 }}>
          <select value={teacherId} onChange={(e) => setTeacherId(e.target.value)} style={{ width: 150 }} aria-label="Викладач">
            <option value="">Викладач…</option>
            {teachers.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}
          </select>
          <button className="btn btn-sm" disabled={!teacherId}
            onClick={() => enroll({ user_id: Number(teacherId), role: "TEACHER" })}>Призначити</button>
        </div>
        {msg && <div className="small" style={{ color: "var(--green-dark)", marginTop: 4 }}>{msg}</div>}
        <ErrorBox error={error} />
      </td>
    </tr>
  );
}

export function AdminCoursesPage() {
  const courses = useData(() => api<Course[]>("/courses"));
  const groups = useData(() => api<Group[]>("/groups"));
  const teachers = useData(() => api<User[]>("/users?role=TEACHER"));
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [teacherId, setTeacherId] = useState("");
  const [error, setError] = useState<unknown>(null);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/courses", { method: "POST", body: { title, description, teacher_id: teacherId ? Number(teacherId) : null } });
      setTitle("");
      setDescription("");
      setTeacherId("");
      courses.reload();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <>
      <PageHeader title="Курси" subtitle="Створення курсів, призначення викладачів і зарахування груп" />
      <Card title="Новий курс">
        <form onSubmit={create}>
          <div className="form-grid">
            <label className="field"><span>Назва курсу</span><input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
            <label className="field"><span>Викладач</span>
              <select value={teacherId} onChange={(e) => setTeacherId(e.target.value)}>
                <option value="">Призначити пізніше</option>
                {teachers.data?.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}
              </select></label>
          </div>
          <label className="field"><span>Опис</span><textarea value={description} onChange={(e) => setDescription(e.target.value)} /></label>
          <ErrorBox error={error} />
          <button className="btn btn-primary">Створити курс</button>
        </form>
      </Card>
      <Card title="Усі курси">
        {!courses.data ? <Loading /> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Курс</th><th>Викладачі</th><th>Студентів</th><th>Зарахування</th></tr></thead>
              <tbody>
                {courses.data.map((c) => (
                  <EnrollRow key={c.id} course={c} groups={groups.data || []} teachers={teachers.data || []} onDone={courses.reload} />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
