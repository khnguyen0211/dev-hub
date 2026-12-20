// Asks before signing out: one stray click on the account row must not end the session.
import { useNavigate } from "react-router";
import { useLogout } from "../../api/use-session";
import { useT } from "../../lib/i18n";
import { PRODUCT_NAME } from "../../lib/product-name";
import { ConfirmDialog } from "../ui/ConfirmDialog";

export function SignOutDialog({ open, onOpenChange, name }: { open: boolean; onOpenChange: (open: boolean) => void; name?: string }) {
  const t = useT();
  const logout = useLogout();
  const navigate = useNavigate();
  return (
    <ConfirmDialog open={open} onOpenChange={onOpenChange} icon="logout" pending={logout.isPending}
      title={t(`Sign out of ${PRODUCT_NAME}?`, `Đăng xuất khỏi ${PRODUCT_NAME}?`)}
      description={name
        ? t(`You are signed in as ${name}. You will need your password to come back.`, `Bạn đang đăng nhập là ${name}. Cần mật khẩu để vào lại.`)
        : t("You will need your password to come back.", "Cần mật khẩu để vào lại.")}
      cancelLabel={t("Stay signed in", "Ở lại")} confirmLabel={t("Sign out", "Đăng xuất")} pendingLabel={t("Signing out…", "Đang đăng xuất…")}
      onConfirm={() => logout.mutate(undefined, { onSettled: () => { onOpenChange(false); navigate("/login"); } })} />
  );
}
