import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import type { User } from "../../api/types";
import { Badge, Card, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

const ROLE = { ADMIN: "Адміністратор", TEACHER: "Викладач", STUDENT: "Студент" };

export function UsersPage() {
  const users = useData(() => api<User[]>("/users"));
  const groups = useData(() => api<{ id: number; name: string }[]>("/groups"));
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role: "STUDENT", group_id: "" });
  const [error, setError] = useState<unknown>(null);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/users", { method: "POST", body: { ...form, group_id: form.group_id ? Number(form.group_id) : null } });
      setForm({ email: "", full_name: "", password: "", role: "STUDENT", group_id: "" });
      users.reload();
    } catch (err) {
      setError(err);
    }
  }

  async function toggle(u: User) {
    await api(`/users/${u.id}`, { method: "PATCH", body: { is_active: !u.is_active } });
    users.reload();
  }

  const set = (k: string) => (e: { target: { value: string } }) => setForm({ ...form, [k]: e.target.value });

  return (
    <>
      <PageHeader title="Користувачі" subtitle="Облікові записи студентів, викладачів і адміністраторів" />
      <Card title="Новий користувач">
        <form onSubmit={create}>
          <div className="form-grid">
            <label className="field"><span>ПІБ</span><input value={form.full_name} onChange={set("full_name")} required /></label>
            <label className="field"><span>Пошта</span><input type="email" value={form.email} onChange={set("email")} required /></label>
            <label className="field"><span>Пароль (від 8 символів)</span><input type="password" value={form.password} onChange={set("password")} required /></label>
            <label className="field"><span>Роль</span>
              <select value={form.role} onChange={set("role")}>
                <option value="STUDENT">Студент</option><option value="TEACHER">Викладач</option><option value="ADMIN">Адміністратор</option>
              </select></label>
            {form.role === "STUDENT" && (
              <label className="field"><span>Група</span>
                <select value={form.group_id} onChange={set("group_id")}>
                  <option value="">—</option>
                  {groups.data?.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
                </select></label>
            )}
          </div>
          <ErrorBox error={error} />
          <button className="btn btn-primary">Створити</button>
        </form>
      </Card>
      <Card title="Усі користувачі">
        {!users.data ? <Loading /> : (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>ПІБ</th><th>Пошта</th><th>Роль</th><th>Група</th><th>Стан</th><th /></tr></thead>
              <tbody>
                {users.data.map((u) => (
                  <tr key={u.id}>
                    <td>{u.full_name}</td><td>{u.email}</td><td>{ROLE[u.role]}</td><td>{u.group_name || "—"}</td>
                    <td>{u.is_active ? <Badge tone="green">Активний</Badge> : <Badge tone="red">Заблоковано</Badge>}</td>
                    <td><button className="btn btn-sm btn-ghost" onClick={() => toggle(u)}>{u.is_active ? "Заблокувати" : "Розблокувати"}</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
