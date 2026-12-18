// What owner and member may do (the "?" of the Users panel).
import { HelpPopover } from "../../components/ui/HelpPopover";
import { useT } from "../../lib/i18n";

export function RolesHelp() {
  const t = useT();
  const rows: [string, string][] = [
    [t("Read, search, pull", "Đọc, tìm, kéo về"), "✓"],
    [t("Add and update files; builds; runs", "Thêm, cập nhật tệp; build; run"), "✓"],
    [t("Create sub-folders", "Tạo thư mục con"), t("in open folders", "trong thư mục mở")],
    [t("Change structure, delete files", "Sửa cấu trúc, xoá tệp"), "✕"],
    [t("Invite, change roles, remove users", "Mời, đổi vai trò, gỡ người"), "✕"],
    [t("Delete the project", "Xoá project"), "✕"],
  ];
  return (
    <HelpPopover label={t("What owner and member may do", "Owner và member làm được gì")} title={t("Owner and member", "Owner và member")}>
      <table className="tbl mini"><thead><tr><th /><th>Owner</th><th>Member</th></tr></thead>
        <tbody>{rows.map(([what, member]) => <tr key={what}><td className="xs wrap">{what}</td><td>✓</td><td className="xs">{member}</td></tr>)}</tbody></table>
      <p className="xs" style={{ marginTop: 8 }}>{t("A device has no role of its own: an agent works with the rights of the user who connected it.",
        "Thiết bị không có vai trò riêng: agent làm việc với quyền của người đã kết nối nó.")}</p>
    </HelpPopover>
  );
}
