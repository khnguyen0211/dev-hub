// What the web says about the invitation e-mail (plan 008): one toast, or nothing when this server sends no mail.
// The server answers `mail_status`; the invitation and its link exist whatever it is.
import type { ToastKind } from "../../components/ui/Toast";
import type { InvitationWithLink } from "../../api/types";

export type MailStatus = InvitationWithLink["mail_status"];

/** `what` is the invitation just made, or the new link of a pending one. */
export function mailToast(
  status: MailStatus,
  email: string,
  t: (en: string, vi: string) => string,
  what: "invitation" | "link" = "invitation",
): { kind: ToastKind; message: string } | null {
  if (status === "off") return null;
  if (status === "failed") {
    return { kind: "fail", message: t("Could not send the e-mail. Send the link yourself.", "Không gửi được e-mail. Hãy tự gửi link cho người được mời.") };
  }
  return {
    kind: "ok",
    message: what === "link"
      ? t(`New link e-mailed to ${email}.`, `Đã gửi link mới qua e-mail tới ${email}.`)
      : t(`Invitation e-mailed to ${email}.`, `Đã gửi lời mời qua e-mail tới ${email}.`),
  };
}
