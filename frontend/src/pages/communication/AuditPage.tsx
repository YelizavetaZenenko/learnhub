import { api } from "../../api/client";
import { Badge, Card, ErrorBox, fmtDate, Loading, PageHeader, useData } from "../../components/ui";

interface Entry { id: number; user_id: number | null; user_name: string | null; action: string; status: number; ip: string | null; created_at: string }

export function AuditPage() {
  const { data, error } = useData(() => api<Entry[]>("/audit?limit=300"));
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      <PageHeader title="Журнал дій" subtitle="Усі зміни в системі: хто, що і коли зробив" />
      <Card>
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Час</th><th>Користувач</th><th>Дія</th><th>Результат</th><th>IP</th></tr></thead>
            <tbody>
              {data.map((e) => (
                <tr key={e.id}>
                  <td>{fmtDate(e.created_at)}</td>
                  <td>{e.user_name || <span className="muted">анонімно</span>}</td>
                  <td><code>{e.action}</code></td>
                  <td><Badge tone={e.status < 300 ? "green" : e.status < 500 ? "amber" : "red"}>{e.status}</Badge></td>
                  <td className="muted">{e.ip}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
