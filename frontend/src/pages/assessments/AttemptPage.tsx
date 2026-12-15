import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../../api/client";
import { Card, ErrorBox, Loading, PageHeader, useData } from "../../components/ui";
import { Attempt, Question } from "./types";

function fmt(sec: number) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function QuestionView({ q, n, value, onChange, disabled }: {
  q: Question; n: number; value: unknown; onChange: (v: unknown) => void; disabled: boolean;
}) {
  const multi = (Array.isArray(value) ? value : []) as number[];
  return (
    <div className="question">
      <div className="row"><h3>{n}. {q.text}</h3><span className="spacer" /><span className="muted small">{q.points} б.</span></div>
      {q.type === "SHORT" ? (
        <input style={{ marginTop: 10, maxWidth: 360 }} value={(value as string) || ""} disabled={disabled}
          onChange={(e) => onChange(e.target.value)} placeholder="Ваша відповідь" />
      ) : q.options.map((opt, i) => {
        const checked = q.type === "SINGLE" ? value === i : multi.includes(i);
        return (
          <label key={i} className={checked ? "option checked" : "option"}>
            <input type={q.type === "SINGLE" ? "radio" : "checkbox"} name={`q${q.id}`} checked={checked} disabled={disabled}
              onChange={() => onChange(q.type === "SINGLE" ? i : checked ? multi.filter((x) => x !== i) : [...multi, i])} />
            {opt}
          </label>
        );
      })}
    </div>
  );
}

export function AttemptPage() {
  const { id } = useParams();
  const { data: a, error, setData, reload } = useData(() => api<Attempt>(`/attempts/${id}`), [id]);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [left, setLeft] = useState(0);
  const [saveError, setSaveError] = useState<unknown>(null);
  const timers = useRef<Record<number, number>>({});

  useEffect(() => {
    if (!a) return;
    setAnswers(a.answers);
    setLeft(a.seconds_left);
  }, [a]);

  useEffect(() => {
    if (!a || a.finished_at) return;
    const t = window.setInterval(() => {
      setLeft((s) => {
        if (s <= 1) {
          window.clearInterval(t);
          window.setTimeout(reload, 1200); // сервер сам завершить спробу
          return 0;
        }
        return s - 1;
      });
    }, 1000);
    return () => window.clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [a?.id, a?.finished_at]);

  if (error) return <ErrorBox error={error} />;
  if (!a) return <Loading />;

  function change(q: Question, v: unknown) {
    setAnswers((prev) => ({ ...prev, [q.id]: v }));
    window.clearTimeout(timers.current[q.id]);
    timers.current[q.id] = window.setTimeout(() => {
      api(`/attempts/${a!.id}/answers/${q.id}`, { method: "PUT", body: { value: v } })
        .then(() => setSaveError(null))
        .catch((e) => { setSaveError(e); reload(); });
    }, q.type === "SHORT" ? 500 : 0);
  }

  async function finish() {
    await Promise.all(Object.values(timers.current).map((t) => window.clearTimeout(t)));
    await Promise.all(a!.questions.map((q) => answers[q.id] !== undefined
      ? api(`/attempts/${a!.id}/answers/${q.id}`, { method: "PUT", body: { value: answers[q.id] } }).catch(() => null)
      : null));
    setData(await api<Attempt>(`/attempts/${a!.id}/finish`, { method: "POST" }));
  }

  if (a.finished_at) {
    return (
      <>
        <PageHeader title={`Результат: ${a.quiz_title}`} subtitle={<Link to={`/quizzes/${a.quiz_id}`}>← До тесту</Link>} />
        <Card>
          <div className="row"><span className="score-big">{a.score}</span><span className="muted" style={{ fontSize: 20 }}>з {a.max_points} балів</span></div>
          <div className="bar" style={{ margin: "14px 0", maxWidth: 420 }}><div style={{ width: `${(100 * (a.score || 0)) / a.max_points}%` }} /></div>
          <p className="muted">Спробу завершено. Бал записано в журнал оцінок.</p>
        </Card>
      </>
    );
  }

  return (
    <>
      <PageHeader
        title={a.quiz_title}
        subtitle="Відповіді зберігаються автоматично після кожного питання"
        actions={<div className={left < 60 ? "timer low" : "timer"} aria-label="Залишок часу">⏱ {fmt(left)}</div>}
      />
      <Card>
        <ErrorBox error={saveError} />
        {a.questions.map((q, i) => (
          <QuestionView key={q.id} q={q} n={i + 1} value={answers[q.id]} onChange={(v) => change(q, v)} disabled={left <= 0} />
        ))}
        <div className="row" style={{ marginTop: 18 }}>
          <button className="btn btn-primary" onClick={finish}>Завершити тест</button>
          <span className="muted small">Відповідей: {Object.keys(answers).length} з {a.questions.length}</span>
        </div>
      </Card>
    </>
  );
}
