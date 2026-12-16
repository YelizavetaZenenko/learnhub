import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { Card, Empty, ErrorBox, fmtDate, Loading, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";

interface Announcement { id: number; title: string; body: string; author_name: string; created_at: string }

function AnnouncementsTab({ course }: { course: CourseDetail }) {
  const { data, error, reload } = useData(() => api<Announcement[]>(`/courses/${course.id}/announcements`), [course.id]);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [err, setErr] = useState<unknown>(null);
  const isTeacher = course.my_role === "TEACHER";

  async function post(e: FormEvent) {
    e.preventDefault();
    setErr(null);
    try {
      await api(`/courses/${course.id}/announcements`, { method: "POST", body: { title, body } });
      setTitle("");
      setBody("");
      reload();
    } catch (x) {
      setErr(x);
    }
  }

  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      {isTeacher && (
        <Card title="Нове оголошення">
          <form onSubmit={post}>
            <label className="field"><span>Заголовок</span><input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
            <label className="field"><span>Текст</span><textarea value={body} onChange={(e) => setBody(e.target.value)} required /></label>
            <ErrorBox error={err} />
            <button className="btn btn-primary">Опублікувати</button>
          </form>
        </Card>
      )}
      {data.length === 0 ? <Empty>Оголошень немає</Empty> : data.map((a) => (
        <Card key={a.id} title={a.title}>
          <p style={{ marginTop: 0 }}>{a.body}</p>
          <div className="muted small">{a.author_name} · {fmtDate(a.created_at)}</div>
        </Card>
      ))}
    </>
  );
}

export const tab: CourseTab = {
  key: "announcements", label: "Оголошення", order: 40, roles: ["STUDENT", "TEACHER", "ADMIN"], Component: AnnouncementsTab,
};
