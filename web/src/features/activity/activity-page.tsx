// Activity (mockup activity.html): every action of a user or their agents and every refusal, filterable.
import { useState } from "react";
import { useParams } from "react-router";
import { useActivity, type ActivityFilters } from "../../api/use-builds-runs";
import { useProjectUsers } from "../../api/use-project-users";
import { TopBar } from "../../components/layout/TopBar";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorState } from "../../components/ui/ErrorState";
import { LoadMore } from "../../components/ui/LoadMore";
import { Panel } from "../../components/ui/Panel";
import { Seg } from "../../components/ui/Seg";
import { Skeleton } from "../../components/ui/Skeleton";
import { useT } from "../../lib/i18n";
import { ActivityTable } from "./activity-table";

const KINDS = ["all", "files", "builds", "runs", "structure", "project", "users", "device", "auth"] as const;

export function ActivityPage() {
  const { project = "" } = useParams();
  const t = useT();
  const [kind, setKind] = useState<(typeof KINDS)[number]>("all");
  const [who, setWho] = useState("");
  const [refused, setRefused] = useState<"all" | "refused">("all");
  const users = useProjectUsers(project).data ?? [];
  const filters: ActivityFilters = {
    kind: kind === "all" ? undefined : kind, who: who || undefined, refused: refused === "refused" || undefined,
  };
  const activity = useActivity(project, filters);
  return (
    <>
      <TopBar crumbs={[project, t("Activity", "Hoạt động")]} />
      <div className="page col" style={{ gap: 14 }}>
        <div className="row wrap" style={{ gap: 10 }}>
          <Seg label={t("Kind", "Loại")} value={kind} onChange={setKind}
            options={KINDS.map((k) => ({ value: k, label: k === "all" ? t("All", "Tất cả") : k }))} />
          <select className="input" style={{ width: 180 }} aria-label={t("Who", "Ai")} value={who}
            onChange={(e) => setWho(e.target.value)}>
            <option value="">{t("Every user", "Mọi người")}</option>
            {users.flatMap((u) => [u.name, ...u.devices.map((d) => `${u.name} @ ${d}`)]).map((label) => <option key={label} value={label}>{label}</option>)}
          </select>
          <Seg label={t("Outcome", "Kết quả")} value={refused} onChange={setRefused} options={[
            { value: "all", label: t("All", "Tất cả") }, { value: "refused", label: t("Refused only", "Chỉ bị từ chối") }]} />
        </div>
        <Panel flush>
          {activity.isPending ? <Skeleton lines={6} />
            : activity.failed ? <ErrorState error={activity.error} onRetry={() => activity.refetch()} />
            : activity.data?.length === 0 ? <EmptyState icon="history" title={t("Nothing matches", "Không có mục nào")} />
            : <ActivityTable entries={activity.data ?? []} />}
        </Panel>
        <LoadMore {...activity.more} label={t("Load older activity", "Tải hoạt động cũ hơn")} />
      </div>
    </>
  );
}
