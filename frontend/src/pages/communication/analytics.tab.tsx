import { useState } from "react";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { Card, Empty, ErrorBox, fmtDate, Loading, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";

interface Analytics {
  students: number;
  avg_rate: number;
  assignments: { assignment_id: number; title: string; due_at: string; submitted: number; total: number; rate: number; avg_score: number | null; max_score: number }[];
  at_risk: { user_id: number; full_name: string; last_seen_at: string | null; days_inactive: number | null; missing: string[] }[];
}

function AnalyticsTab({ course }: { course: CourseDetail }) {
  const { data, error } = useData(() => api<Analytics>(`/courses/${course.id}/analytics`), [course.id]);
  const [selected, setSelected] = useState<number[]>([]);
  const [message, setMessage] = useState("Нагадую про несдані роботи. Будь ласка, зайдіть на курс і перевірте дедлайни.");
  const [sent, setSent] = useState("");
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;

  async function remind() {
    const r = await api<{ sent: number }>(`/courses/${course.id}/analytics/remind`, { method: "POST", body: { user_ids: selected, message } });
    setSent(`Нагадування надіслано: ${r.sent}`);
    setSelected([]);
  }

  return (
    <>
      <div className="grid" style={{ marginBottom: 18 }}>
        <div className="stat"><span className="muted small">Студентів</span><b>{data.students}</b></div>
        <div className="stat"><span className="muted small">Середня частка здач</span><b>{Math.round(data.avg_rate * 100)}%</b></div>
        <div className="stat"><span className="muted small">Потребують уваги</span><b style={{ color: data.at_risk.length ? "var(--amber)" : undefined }}>{data.at_risk.length}</b></div>
      </div>
      <Card title="Здачі по завданнях">
        {data.assignments.length === 0 ? <Empty>Завдань ще немає</Empty> : (
          <table className="table">
            <thead><tr><th>Завдання</th><th>Дедлайн</th><th>Здали</th><th /><th>Середній бал</th></tr></thead>
            <tbody>
              {data.assignments.map((a) => (
                <tr key={a.assignment_id}>
                  <td>{a.title}</td><td>{fmtDate(a.due_at)}</td><td>{a.submitted} з {a.total}</td>
                  <td><div className="bar"><div style={{ width: `${a.rate * 100}%` }} /></div></td>
                  <td>{a.avg_score !== null ? `${a.avg_score} з ${a.max_score}` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Card title="Студенти, які відстають або давно не заходили">
        {data.at_risk.length === 0 ? <Empty>Усі студенти активні 👍</Empty> : (
          <>
            <table className="table">
              <thead><tr><th /><th>Студент</th><th>Останній вхід</th><th>Не здано</th></tr></thead>
              <tbody>
                {data.at_risk.map((s) => (
                  <tr key={s.user_id}>
                    <td><input type="checkbox" style={{ width: "auto" }} aria-label={`Обрати ${s.full_name}`} checked={selected.includes(s.user_id)}
                      onChange={() => setSelected(selected.includes(s.user_id) ? selected.filter((x) => x !== s.user_id) : [...selected, s.user_id])} /></td>
                    <td>{s.full_name}</td>
                    <td>{s.last_seen_at ? `${s.days_inactive} дн. тому` : "ніколи"}</td>
                    <td>{s.missing.join(", ") || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="stack" style={{ marginTop: 14 }}>
              <textarea value={message} onChange={(e) => setMessage(e.target.value)} />
              <div className="row">
                <button className="btn btn-primary" disabled={!selected.length} onClick={remind}>Надіслати нагадування ({selected.length})</button>
                {sent && <span style={{ color: "var(--green-dark)" }}>{sent}</span>}
              </div>
            </div>
          </>
        )}
      </Card>
    </>
  );
}

export const tab: CourseTab = { key: "analytics", label: "Аналітика", order: 70, roles: ["TEACHER", "ADMIN"], Component: AnalyticsTab };
