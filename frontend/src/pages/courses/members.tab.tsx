import { useState } from "react";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { Badge, ErrorBox, Loading, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";

interface Member { user_id: number; full_name: string; email: string; role: string; group_name: string | null }
interface Group { id: number; name: string; students: number }

function MembersTab({ course, reload }: { course: CourseDetail; reload: () => void }) {
  const members = useData(() => api<Member[]>(`/courses/${course.id}/members`), [course.id]);
  const groups = useData(() => api<Group[]>("/groups"));
  const [groupId, setGroupId] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState<unknown>(null);

  async function enroll() {
    setError(null);
    try {
      const r = await api<{ added: number; skipped: number }>(`/courses/${course.id}/enrollments`, {
        method: "POST", body: { group_id: Number(groupId) },
      });
      setMsg(`Зараховано: ${r.added}, вже були на курсі: ${r.skipped}`);
      members.reload();
      reload();
    } catch (e) {
      setError(e);
    }
  }

  if (!members.data) return <Loading />;
  return (
    <div className="card">
      <div className="row" style={{ marginBottom: 14 }}>
        <select value={groupId} onChange={(e) => setGroupId(e.target.value)} style={{ maxWidth: 260 }}>
          <option value="">Оберіть групу…</option>
          {groups.data?.map((g) => <option key={g.id} value={g.id}>{g.name} ({g.students} студ.)</option>)}
        </select>
        <button className="btn btn-primary" disabled={!groupId} onClick={enroll}>Зарахувати групу</button>
        {msg && <span className="muted">{msg}</span>}
      </div>
      <ErrorBox error={error} />
      <table className="table">
        <thead><tr><th>ПІБ</th><th>Пошта</th><th>Група</th><th>Роль на курсі</th></tr></thead>
        <tbody>
          {members.data.map((m) => (
            <tr key={m.user_id}>
              <td>{m.full_name}</td><td>{m.email}</td><td>{m.group_name || "—"}</td>
              <td>{m.role === "TEACHER" ? <Badge tone="blue">Викладач</Badge> : <Badge>Студент</Badge>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export const tab: CourseTab = { key: "members", label: "Учасники", order: 90, roles: ["TEACHER", "ADMIN"], Component: MembersTab };
