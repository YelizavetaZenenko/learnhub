import { FormEvent, useState } from "react";
import { api } from "../../api/client";
import { Card, fmtDate, Loading, useData } from "../../components/ui";
import type { AssignmentBlock } from "../../registry";

interface Comment { id: number; author_name: string; author_role: string; body: string; created_at: string }

function Comments({ assignmentId }: { assignmentId: number }) {
  const { data, reload } = useData(() => api<Comment[]>(`/assignments/${assignmentId}/comments`), [assignmentId]);
  const [body, setBody] = useState("");
  async function send(e: FormEvent) {
    e.preventDefault();
    await api(`/assignments/${assignmentId}/comments`, { method: "POST", body: { body } });
    setBody("");
    reload();
  }
  return (
    <Card title="Обговорення">
      {!data ? <Loading /> : data.length === 0 ? <p className="muted">Питань ще немає</p> : data.map((c) => (
        <div key={c.id} className="comment">
          <b>{c.author_name}</b> {c.author_role === "TEACHER" && <span className="badge badge-blue">викладач</span>}
          <span className="muted small"> · {fmtDate(c.created_at)}</span>
          <div>{c.body}</div>
        </div>
      ))}
      <form onSubmit={send} className="row" style={{ marginTop: 12 }}>
        <input placeholder="Поставити питання щодо завдання…" value={body} onChange={(e) => setBody(e.target.value)} required style={{ flex: 1 }} />
        <button className="btn">Надіслати</button>
      </form>
    </Card>
  );
}

export const block: AssignmentBlock = { order: 10, Component: Comments };
