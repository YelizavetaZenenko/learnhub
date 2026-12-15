import { FormEvent, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, newIdempotencyKey, uploadFile } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Card, Empty, ErrorBox, fmtDate, Loading, PageHeader, relative, useData } from "../../components/ui";
import { assignmentBlocks } from "../../registry";
import { Assignment, STATUS, Submission } from "./types";

async function openFile(submissionId: number) {
  const { url } = await api<{ url: string }>(`/submissions/${submissionId}/download`);
  window.open(url, "_blank");
}

function SubmitForm({ a, onDone }: { a: Assignment; onDone: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [text, setText] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  // один ключ на одну спробу здачі: повтор запиту після обриву мережі не створить дубліката
  const [idemKey, setIdemKey] = useState(newIdempotencyKey);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      let file_key: string | undefined;
      if (file) {
        const up = await api<{ url: string; file_key: string }>(`/assignments/${a.id}/upload-url`, {
          method: "POST", body: { file_name: file.name, size: file.size, content_type: file.type },
        });
        await uploadFile(up.url, file);
        file_key = up.file_key;
      }
      await api(`/assignments/${a.id}/submissions`, {
        method: "POST", body: { file_key, file_name: file?.name, text: text || null },
        headers: { "Idempotency-Key": idemKey },
      });
      setFile(null);
      setText("");
      setIdemKey(newIdempotencyKey());
      onDone();
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  const late = new Date(a.due_at) < new Date();
  return (
    <Card title={a.my_status === "NOT_SUBMITTED" ? "Здати роботу" : "Здати ще раз"}>
      {late && <div className="error-box">Дедлайн минув — робота буде позначена як здана із запізненням.</div>}
      <form onSubmit={submit}>
        <label className="field"><span>Файл (до 50 МБ)</span>
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} /></label>
        <label className="field"><span>Коментар або текст відповіді</span>
          <textarea value={text} onChange={(e) => setText(e.target.value)} /></label>
        <ErrorBox error={error} />
        <button className="btn btn-primary" disabled={busy || (!file && !text.trim())}>{busy ? "Надсилання…" : "Здати"}</button>
      </form>
    </Card>
  );
}

function StudentView({ a, reload }: { a: Assignment; reload: () => void }) {
  const history = useData(() => api<Submission[]>(`/assignments/${a.id}/submissions`), [a.id, a.my_status]);
  const last = history.data?.[0];
  return (
    <div className="split">
      <div>
        {last?.grade && (
          <Card title="Оцінка">
            <div className="row"><span className="score-big">{last.grade.score}</span><span className="muted">з {a.max_score}</span></div>
            {last.grade.feedback && <p>{last.grade.feedback}</p>}
          </Card>
        )}
        <SubmitForm a={a} onDone={() => { reload(); history.reload(); }} />
        {assignmentBlocks.map((b, i) => <b.Component key={i} assignmentId={a.id} />)}
      </div>
      <Card title="Мої спроби">
        {!history.data ? <Loading /> : history.data.length === 0 ? <Empty>Ще не здано</Empty> : history.data.map((s) => (
          <div key={s.id} className="comment">
            <div className="row">
              <b>Спроба {s.attempt_no}</b>
              <Badge tone={STATUS[s.status].tone}>{STATUS[s.status].label}</Badge>
            </div>
            <div className="muted small">{fmtDate(s.submitted_at)}</div>
            {s.file_name && <button className="btn btn-sm btn-ghost" style={{ marginTop: 6 }} onClick={() => openFile(s.id)}>📎 {s.file_name}</button>}
            {s.text && <p style={{ margin: "6px 0 0" }}>{s.text}</p>}
          </div>
        ))}
      </Card>
    </div>
  );
}

function GradeForm({ s, max, onDone }: { s: Submission; max: number; onDone: () => void }) {
  const [score, setScore] = useState(s.grade?.score ?? max);
  const [feedback, setFeedback] = useState(s.grade?.feedback ?? "");
  const [error, setError] = useState<unknown>(null);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api(`/submissions/${s.id}/grade`, { method: "PUT", body: { score, feedback } });
      onDone();
    } catch (err) {
      setError(err);
    }
  }
  return (
    <form onSubmit={submit} className="stack">
      <div className="row">
        <input type="number" min={0} max={max} value={score} onChange={(e) => setScore(Number(e.target.value))} style={{ width: 90 }} aria-label="Бал" />
        <span className="muted">з {max}</span>
      </div>
      <textarea placeholder="Коментар для студента" value={feedback} onChange={(e) => setFeedback(e.target.value)} />
      <ErrorBox error={error} />
      <button className="btn btn-primary">Зберегти оцінку</button>
    </form>
  );
}

function TeacherView({ a, reload }: { a: Assignment; reload: () => void }) {
  const subs = useData(() => api<Submission[]>(`/assignments/${a.id}/submissions`), [a.id]);
  const [selected, setSelected] = useState<number | null>(null);
  const current = subs.data?.find((s) => s.id === selected);
  return (
    <div className="split">
      <Card title={`Здачі (${subs.data?.length ?? 0})`}>
        {!subs.data ? <Loading /> : subs.data.length === 0 ? <Empty>Ще ніхто не здав</Empty> : (
          <table className="table">
            <thead><tr><th>Студент</th><th>Здано</th><th>Статус</th><th>Бал</th></tr></thead>
            <tbody>
              {subs.data.map((s) => (
                <tr key={s.id} className="clickable" onClick={() => setSelected(s.id)} style={s.id === selected ? { background: "#eef7f1" } : undefined}>
                  <td>{s.student_name}{s.attempt_no > 1 && <span className="muted small"> (спроба {s.attempt_no})</span>}</td>
                  <td>{fmtDate(s.submitted_at)}</td>
                  <td><Badge tone={STATUS[s.status].tone}>{STATUS[s.status].label}</Badge></td>
                  <td>{s.grade ? <b>{s.grade.score}</b> : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <div>
        {current ? (
          <Card title={`Оцінювання: ${current.student_name}`}>
            <dl className="kv">
              <dt>Здано</dt><dd>{fmtDate(current.submitted_at)} {current.is_late && <Badge tone="amber">із запізненням</Badge>}</dd>
              <dt>Файл</dt><dd>{current.file_name ? <button className="btn btn-sm btn-ghost" onClick={() => openFile(current.id)}>📎 {current.file_name}</button> : "—"}</dd>
            </dl>
            {current.text && <p>{current.text}</p>}
            <GradeForm key={current.id} s={current} max={a.max_score} onDone={() => { subs.reload(); reload(); }} />
          </Card>
        ) : <Empty>Оберіть здачу зі списку, щоб оцінити</Empty>}
        {assignmentBlocks.map((b, i) => <b.Component key={i} assignmentId={a.id} />)}
      </div>
    </div>
  );
}

export function AssignmentPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { data: a, error, reload } = useData(() => api<Assignment>(`/assignments/${id}`), [id]);
  if (error) return <ErrorBox error={error} />;
  if (!a || !user) return <Loading />;
  const isStudent = a.my_status !== null;
  return (
    <>
      <PageHeader
        title={a.title}
        subtitle={<><Link to={`/courses/${a.course_id}?tab=assignments`}>← До курсу</Link> · Дедлайн: {fmtDate(a.due_at)} ({relative(a.due_at)}) · Макс. бал: {a.max_score}</>}
        actions={isStudent && <Badge tone={STATUS[a.my_status!].tone}>{STATUS[a.my_status!].label}</Badge>}
      />
      {a.description && <Card><p style={{ margin: 0 }}>{a.description}</p></Card>}
      {isStudent ? <StudentView a={a} reload={reload} /> : <TeacherView a={a} reload={reload} />}
    </>
  );
}
