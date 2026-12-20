// What the viewer shows for a file dev-hub does not read (plan 005 FR-12, mockup 005 round 2 `.arch`): an archive is
// kept as pushed and never opened; a binary file is kept and never run. Both offer the download and, for an agent,
// the command that downloads the whole build or run. Used by Files, Builds and Runs.
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";
import { formatSize } from "../../lib/format";
import { CopyField } from "./CopyField";
import { Icon } from "./Icon";

export function FileKindPanel({ name, kind, size, sha256, href, pullCommand }: {
  name: string; kind: "archive" | "binary"; size: number; sha256: string; href: string; pullCommand?: string;
}) {
  const t = useT();
  const archive = kind === "archive";
  return (
    <div className="arch">
      <div className="arch-h">
        <span className="big"><Icon name={archive ? "box" : "file"} /></span>
        <div className="grow">
          <b className="mono">{name}</b>
          <div className="xs muted mono">
            {archive ? t("archive", "file nén") : t("binary", "nhị phân")} · {formatSize(size)} · sha256 {sha256.slice(0, 4)}…{sha256.slice(-4)}
          </div>
        </div>
        <a className="btn sm ink" href={href} download><Icon name="download" small />{t("Download", "Tải về")}</a>
      </div>
      {archive ? (
        <div className="note wait" role="status">
          <Icon name="info" small />
          <div className="grow"><b>{t(`${PRODUCT_NAME} does not open archives`, `${PRODUCT_NAME} không mở file nén`)}</b>
            <div className="small" style={{ marginTop: 4 }}>{t(
              "It is kept exactly as pushed: never unpacked, never read. Download it and unzip it on your machine.",
              "File được lưu đúng như lúc push, không giải nén, không đọc bên trong. Tải về rồi giải nén trên máy của bạn.")}</div>
          </div>
        </div>
      ) : (
        <p className="small muted">{t(
          `A binary file: ${PRODUCT_NAME} keeps it as pushed and never runs it. Download it to use it.`,
          `File nhị phân: ${PRODUCT_NAME} lưu đúng như lúc push và không bao giờ chạy nó. Tải về để dùng.`)}</p>
      )}
      {pullCommand && <>
        <div className="lbl">{t("For an agent", "Cho agent")}</div>
        <CopyField value={pullCommand} label={t("Command for an agent", "Lệnh cho agent")} />
        <p className="xs muted">{t(
          "It downloads every file and checks each SHA-256; unzip an archive after.",
          "Lệnh tải mọi file và kiểm tra từng SHA-256; giải nén file nén sau đó.")}</p>
      </>}
    </div>
  );
}

/** The word for a file's kind (text, archive, binary), shown in Builds and Runs. */
export function kindLabel(kind: string, t: (en: string, vi: string) => string): string {
  return kind === "text" ? t("text", "văn bản") : kind === "archive" ? t("archive", "file nén") : t("binary", "nhị phân");
}
