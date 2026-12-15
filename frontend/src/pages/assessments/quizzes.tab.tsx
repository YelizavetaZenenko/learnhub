import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import type { CourseDetail } from "../../api/types";
import { Badge, Card, Empty, ErrorBox, fmtDate, Loading, useData } from "../../components/ui";
import type { CourseTab } from "../../registry";
import { Quiz } from "./types";

interface Draft { type: "SINGLE" | "MULTIPLE" | "SHORT"; text: string; options: string; correct: string; points: number }
const emptyQ = (): Draft => ({ type: "SINGLE", text: "", options: "", correct: "", points: 1 });

function QuizEditor({ courseId, onDone }: { courseId: number; onDone: () => void }) {
  const [title, setTitle] = useState("");
  const [limit, setLimit] = useState(15);
  const [attempts, setAttempts] = useState(1);
  const [closes, setCloses] = useState("");
  const [questions, setQuestions] = useState<Draft[]>([emptyQ()]);
  const [error, setError] = useState<unknown>(null);

  const update = (i: number, patch: Partial<Draft>) =>
    setQuestions(questions.map((q, j) => (j === i ? { ...q, ...patch } : q)));

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api(`/courses/${courseId}/quizzes`, {
        method: "POST",
        body: {
          title, time_limit_min: limit, max_attempts: attempts,
          closes_at: closes ? new Date(closes).toISOString() : null,
          questions: questions.map((q) => {
            const options = q.type === "SHORT" ? [] : q.options.split("\n").map((s) => s.trim()).filter(Boolean);
            const correct = q.type === "SHORT" ? q.correct.trim()
              : q.correct.split(",").map((s) => Number(s.trim()) - 1).filter((n) => !Number.isNaN(n));
            return { type: q.type, text: q.text, options, correct, points: q.points };
          }),
        },
      });
      setTitle("");
      setQuestions([emptyQ()]);
      onDone();
    } catch (err) {
      setError(err);
    }
  }

  return (
    <Card title="Редактор тесту">
      <form onSubmit={submit}>
        <div className="form-grid">
          <label className="field"><span>Назва тесту</span><input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
          <label className="field"><span>Час, хв</span><input type="number" min={1} value={limit} onChange={(e) => setLimit(Number(e.target.value))} /></label>
          <label className="field"><span>Спроб</span><input type="number" min={1} value={attempts} onChange={(e) => setAttempts(Number(e.target.value))} /></label>
          <label className="field"><span>Закривається</span><input type="datetime-local" value={closes} onChange={(e) => setCloses(e.target.value)} /></label>
        </div>
        {questions.map((q, i) => (
          <div key={i} className="section" style={{ padding: 14 }}>
            <div className="form-grid">
              <label className="field"><span>Питання {i + 1}</span><input value={q.text} onChange={(e) => update(i, { text: e.target.value })} required /></label>
              <label className="field"><span>Тип</span>
                <select value={q.type} onChange={(e) => update(i, { type: e.target.value as Draft["type"] })}>
                  <option value="SINGLE">Одна правильна</option><option value="MULTIPLE">Кілька правильних</option><option value="SHORT">Коротка відповідь</option>
                </select></label>
              <label className="field"><span>Бали</span><input type="number" min={1} value={q.points} onChange={(e) => update(i, { points: Number(e.target.value) })} /></label>
            </div>
            {q.type !== "SHORT" && (
              <label className="field"><span>Варіанти (кожен з нового рядка)</span>
                <textarea value={q.options} onChange={(e) => update(i, { options: e.target.value })} /></label>
            )}
            <label className="field">
              <span>{q.type === "SHORT" ? "Правильна відповідь" : "Номери правильних варіантів через кому (напр. 1,3)"}</span>
              <input value={q.correct} onChange={(e) => update(i, { correct: e.target.value })} required />
            </label>
          </div>
        ))}
        <ErrorBox error={error} />
        <div className="row">
          <button type="button" className="btn" onClick={() => setQuestions([...questions, emptyQ()])}>+ Питання</button>
          <button className="btn btn-primary">Зберегти тест</button>
        </div>
      </form>
    </Card>
  );
}

function QuizzesTab({ course }: { course: CourseDetail }) {
  const { data, error, reload } = useData(() => api<Quiz[]>(`/courses/${course.id}/quizzes`), [course.id]);
  const isTeacher = course.my_role === "TEACHER" || course.my_role === "ADMIN";
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  return (
    <>
      {data.length === 0 ? <Empty>Тестів ще немає</Empty> : (
        <div className="card">
          <table className="table">
            <thead><tr><th>Тест</th><th>Питань</th><th>Час</th><th>Закривається</th><th>{isTeacher ? "Спроб" : "Результат"}</th></tr></thead>
            <tbody>
              {data.map((q) => (
                <tr key={q.id}>
                  <td><Link to={`/quizzes/${q.id}`}><b>{q.title}</b></Link></td>
                  <td>{q.questions_count}</td>
                  <td>{q.time_limit_min} хв</td>
                  <td>{fmtDate(q.closes_at)}</td>
                  <td>
                    {isTeacher ? q.max_attempts : q.best_score !== null
                      ? <Badge tone="green">{q.best_score} з {q.max_points}</Badge>
                      : q.active_attempt_id ? <Badge tone="amber">Розпочато</Badge> : <Badge>Не пройдено</Badge>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {isTeacher && <QuizEditor courseId={course.id} onDone={reload} />}
    </>
  );
}

export const tab: CourseTab = {
  key: "quizzes", label: "Тести", order: 30, roles: ["STUDENT", "TEACHER", "ADMIN"], Component: QuizzesTab,
};
