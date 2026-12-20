// Roadmap (mockup roadmap.html): the phases after the MVP, with what the MVP already lays down for each.
import { useEffect } from "react";
import { useLocation } from "react-router";
import { TopBar } from "../../components/layout/TopBar";
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";

const PHASES = [
  { n: 1, en: "MVP: project files, builds, runs", vi: "MVP: tệp dự án, build, run", now: true,
    has: ["Projects as folders", "Revisions", "Builds linked to revisions", "Runs with logs", "MCP tools", "CLI", "Users, roles and invitations", "Devices that sign in through the browser"] },
  { n: 2, en: "Team: teams of users, e-mail, password reset", vi: "Nhóm: nhóm người dùng, email, đặt lại mật khẩu",
    has: ["One policy for roles", "Workspace scope on every query", "Activity log"] },
  { n: 3, en: `Apps & API: other apps read ${PRODUCT_NAME}`, vi: `Ứng dụng & API: ứng dụng khác đọc ${PRODUCT_NAME}`,
    has: ["REST /api/v1 with OpenAPI snapshot", "OAuth 2.1 sign-in of clients"] },
  { n: 4, en: "Knowledge search across projects", vi: "Tìm tri thức xuyên dự án",
    has: ["Full-text search per revision", "Origin-wrapped answers"] },
  { n: 5, en: "Harness registry: share agent harnesses", vi: "Kho harness: chia sẻ harness của agent",
    has: ["Files as versioned project content", "Plugin marketplace"] },
];

export function RoadmapPage() {
  const t = useT();
  const { hash } = useLocation();
  useEffect(() => { if (hash) document.getElementById(hash.slice(1))?.scrollIntoView(); }, [hash]);
  return (
    <>
      <TopBar crumbs={[t("Roadmap", "Lộ trình")]} />
      <div className="page col" style={{ gap: 12, maxWidth: 900 }}>
        {PHASES.map((p) => (
          <section key={p.n} id={`phase-${p.n}`} className={p.now ? "panel" : "road-card"}>
            <div className={p.now ? "panel-h" : "row"} style={p.now ? undefined : { marginBottom: 8 }}>
              <span className="stamp" style={p.now ? { color: "var(--pass)" } : undefined}>{t("Phase", "Giai đoạn")} {p.n}</span>
              <h2>{t(p.en, p.vi)}</h2>
              {p.now && <span className="chip pass sq">{t("now", "hiện tại")}</span>}
            </div>
            <div className={p.now ? "panel-b" : undefined}>
              <span className="lbl">{p.now ? t("Delivers", "Bàn giao") : t("Already laid by the MVP", "MVP đã đặt nền")}</span>
              <div className="row wrap" style={{ marginTop: 6 }}>{p.has.map((h) => <span key={h} className="chip plain">{h}</span>)}</div>
            </div>
          </section>
        ))}
      </div>
    </>
  );
}
