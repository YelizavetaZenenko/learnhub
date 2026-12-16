import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { Badge, Card, Empty, ErrorBox, fmtDate, Loading, PageHeader, relative, useData } from "../../components/ui";

interface Item { kind: string; id: number; course_title: string; title: string; due_at: string; done: boolean; link: string }

export function CalendarPage() {
  const { data, error } = useData(() => api<Item[]>("/calendar"));
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Loading />;
  const now = new Date();
  const upcoming = data.filter((d) => new Date(d.due_at) >= now);
  const past = data.filter((d) => new Date(d.due_at) < now);
  const byDay = upcoming.reduce<Record<string, Item[]>>((acc, d) => {
    const key = fmtDate(d.due_at, false);
    (acc[key] ||= []).push(d);
    return acc;
  }, {});
  return (
    <>
      <PageHeader title="Календар дедлайнів" subtitle="Завдання і тести всіх ваших курсів" />
      {upcoming.length === 0 && <Empty>Найближчих дедлайнів немає</Empty>}
      {Object.entries(byDay).map(([day, items]) => (
        <Card key={day} title={day}>
          {items.map((d) => (
            <div key={`${d.kind}${d.id}`} className="notif">
              <span className="dot" style={{ background: d.kind === "QUIZ" ? "var(--blue)" : "var(--green)" }} />
              <div style={{ flex: 1 }}>
                <Link to={d.link}><b>{d.title}</b></Link>
                <div className="muted small">{d.course_title} · {d.kind === "QUIZ" ? "тест" : "завдання"} · до {new Date(d.due_at).toLocaleTimeString("uk-UA", { hour: "2-digit", minute: "2-digit" })}</div>
              </div>
              <span className="muted small">{relative(d.due_at)}</span>
              {d.kind === "ASSIGNMENT" && (d.done ? <Badge tone="green">Здано</Badge> : <Badge tone="amber">Не здано</Badge>)}
            </div>
          ))}
        </Card>
      ))}
      {past.length > 0 && (
        <Card title="Минулі">
          {past.map((d) => (
            <div key={`${d.kind}${d.id}`} className="notif">
              <span className="dot read" />
              <div style={{ flex: 1 }}><Link to={d.link}>{d.title}</Link><div className="muted small">{d.course_title} · {fmtDate(d.due_at)}</div></div>
              {d.kind === "ASSIGNMENT" && (d.done ? <Badge tone="green">Здано</Badge> : <Badge tone="red">Пропущено</Badge>)}
            </div>
          ))}
        </Card>
      )}
    </>
  );
}
