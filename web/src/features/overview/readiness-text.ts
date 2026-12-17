// Readiness check text in the viewer's language. The server sends English label and detail with a stable
// `key` and `state`; Vietnamese is composed here from the key and the overview's own data, so no contract
// change is needed. Unknown keys keep the server's English text.
import type { Overview, ReadinessCheck } from "../../api/types";
import type { Lang } from "../../lib/i18n";

export type ReadinessText = { label: string; detail: string };

export function readinessText(check: ReadinessCheck, data: Overview, lang: Lang): ReadinessText {
  const english = { label: check.label, detail: check.detail };
  if (lang !== "vi") return english;
  const ok = check.state === "ok";
  const newest = data.newest_build;
  const newestRevision = data.lineage.builds.find((b) => b.version === newest)?.revision;
  switch (check.key) {
    case "files":
      return { label: "Dự án đã có tệp", detail: ok ? `r${data.revision}` : "Đẩy tệp lên từ một thiết bị đã kết nối" };
    case "member":
      return {
        label: "Project đã được chia sẻ",
        detail: ok ? "Người dùng của project đọc, kéo về và đẩy run" : "Mời người sẽ test các build",
      };
    case "build":
      // The detail of a passed check is data only ("1.4.2-rc4 → r2"): kept as sent.
      return { label: "Build mới nhất ghi lại revision", detail: ok ? check.detail : "Publish một build" };
    case "run": {
      // The server writes "<n> run(s)"; the count is the leading number.
      const count = Number.parseInt(check.detail, 10);
      const detail = ok ? `${Number.isNaN(count) ? check.detail : `${count} run`}` : "Đẩy một run từ máy test";
      return { label: "Build mới nhất đã có run", detail };
    }
    case "unbuilt":
      return {
        label: `r${data.revision} chưa nằm trong build nào`,
        detail: newest && newestRevision != null ? `Các run của ${newest} vẫn đọc r${newestRevision}` : check.detail,
      };
    default:
      return english;
  }
}
