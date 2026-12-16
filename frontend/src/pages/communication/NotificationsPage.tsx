import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import { Card, Empty, ErrorBox, Loading, PageHeader, relative, useData } from "../../components/ui";
import { NotificationList } from "./types";

interface Prefs { email_types: string[]; available: Record<string, string> }

function Settings() {
  const { data, setData } = useData(() => api<Prefs>("/notifications/settings"));
  const [saved, setSaved] = useState(false);
  if (!data) return <Loading />;
  async function toggle(t: string) {
    const types = data!.email_types.includes(t) ? data!.email_types.filter((x) => x !== t) : [...data!.email_types, t];
    setData(await api<Prefs>("/notifications/settings", { method: "PUT", body: { email_types: types } }));
    setSaved(true);
  }
  return (
    <Card title="Дублювати на пошту">
      {Object.entries(data.available).map(([k, label]) => (
        <label key={k} className={data.email_types.includes(k) ? "option checked" : "option"}>
          <input type="checkbox" checked={data.email_types.includes(k)} onChange={() => toggle(k)} />
          {label}
        </label>
      ))}
      {saved && <p className="muted small">Збережено</p>}
    </Card>
  );
}

export function NotificationsPage() {
  const navigate = useNavigate();
  const { data, error, reload } = useData(() => api<NotificationList>("/notifications"));
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  async function open(id: number, link: string | null) {
    await api(`/notifications/${id}/read`, { method: "POST" });
    if (link) navigate(link);
    else reload();
  }
  return (
    <>
      <PageHeader
        title="Сповіщення"
        subtitle={data.unread ? `Непрочитаних: ${data.unread}` : "Усе прочитано"}
        actions={data.unread > 0 && (
          <button className="btn" onClick={async () => { await api("/notifications/read-all", { method: "POST" }); reload(); }}>
            Позначити все прочитаним
          </button>
        )}
      />
      <div className="split">
        <Card>
          {data.items.length === 0 ? <Empty>Сповіщень немає</Empty> : data.items.map((n) => (
            <div key={n.id} className={n.is_read ? "notif" : "notif unread"} style={{ cursor: "pointer" }} onClick={() => open(n.id, n.link)}>
              <span className={n.is_read ? "dot read" : "dot"} />
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: n.is_read ? 500 : 700 }}>{n.title}</div>
                {n.body && <div className="muted small">{n.body}</div>}
              </div>
              <span className="muted small">{relative(n.created_at)}</span>
            </div>
          ))}
        </Card>
        <Settings />
      </div>
    </>
  );
}
