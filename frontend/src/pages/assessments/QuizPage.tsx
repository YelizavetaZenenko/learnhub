import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../../api/client";
import { useAuth } from "../../auth/AuthContext";
import { Badge, Card, ErrorBox, fmtDate, Loading, PageHeader, useData } from "../../components/ui";
import { Attempt, Quiz } from "./types";

export function QuizPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data: q, error } = useData(() => api<Quiz>(`/quizzes/${id}`), [id]);
  const [startError, setStartError] = useState<unknown>(null);
  if (error) return <ErrorBox error={error} />;
  if (!q || !user) return <Loading />;

  async function start() {
    try {
      const a = await api<Attempt>(`/quizzes/${id}/attempts`, { method: "POST" });
      navigate(`/attempts/${a.id}`);
    } catch (e) {
      setStartError(e);
    }
  }

  const isStudent = user.role === "STUDENT";
  const left = isStudent ? q.max_attempts - (q.attempts_used || 0) : null;
  return (
    <>
      <PageHeader title={q.title} subtitle={<Link to={`/courses/${q.course_id}?tab=quizzes`}>← До курсу</Link>} />
      <Card>
        <dl className="kv">
          <dt>Питань</dt><dd>{q.questions_count}</dd>
          <dt>Максимальний бал</dt><dd>{q.max_points}</dd>
          <dt>Обмеження часу</dt><dd>{q.time_limit_min} хв</dd>
          <dt>Доступний до</dt><dd>{fmtDate(q.closes_at)}</dd>
          <dt>Спроб</dt><dd>{q.max_attempts}{isStudent && ` (використано ${q.attempts_used})`}</dd>
          {isStudent && q.best_score !== null && <><dt>Найкращий результат</dt><dd><Badge tone="green">{q.best_score} з {q.max_points}</Badge></dd></>}
        </dl>
        {isStudent && (
          <div style={{ marginTop: 20 }}>
            <ErrorBox error={startError} />
            {q.active_attempt_id ? (
              <button className="btn btn-primary" onClick={() => navigate(`/attempts/${q.active_attempt_id}`)}>Продовжити спробу</button>
            ) : (
              <button className="btn btn-primary" onClick={start} disabled={!left}>
                {left ? "Почати тест" : "Спроби вичерпано"}
              </button>
            )}
            <p className="muted small">Час рахується на сервері: перезавантаження сторінки не зупиняє таймер.</p>
          </div>
        )}
      </Card>
    </>
  );
}
