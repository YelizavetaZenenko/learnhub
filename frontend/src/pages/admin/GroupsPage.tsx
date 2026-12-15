import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import { Card, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";

export function GroupsPage() {
  const groups = useData(() => api<{ id: number; name: string; students: number }[]>("/groups"));
  const [name, setName] = useState("");
  const [error, setError] = useState<unknown>(null);

  async function create(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api("/groups", { method: "POST", body: { name } });
      setName("");
      groups.reload();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <>
      <PageHeader title="Академічні групи" subtitle="Групу можна зарахувати на курс одним кліком" />
      <Card>
        <form className="row" onSubmit={create}>
          <input placeholder="Назва групи, напр. ПЗ-33" value={name} onChange={(e) => setName(e.target.value)} required style={{ maxWidth: 300 }} />
          <button className="btn btn-primary">Додати групу</button>
        </form>
        <div style={{ marginTop: 10 }}><ErrorBox error={error} /></div>
      </Card>
      <Card>
        {!groups.data ? <Loading /> : (
          <table className="table">
            <thead><tr><th>Група</th><th>Студентів</th></tr></thead>
            <tbody>{groups.data.map((g) => <tr key={g.id}><td>{g.name}</td><td>{g.students}</td></tr>)}</tbody>
          </table>
        )}
      </Card>
    </>
  );
}
