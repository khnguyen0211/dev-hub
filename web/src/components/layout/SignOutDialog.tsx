// Asks before signing out: one stray click on the account row must not end the session.
import { useNavigate } from "react-router";
import { useLogout } from "../../api/use-session";
import { useT } from "../../lib/i18n";
import { Button } from "../ui/Button";
import { Dialog } from "../ui/Dialog";

export function SignOutDialog({ open, onOpenChange, name }: { open: boolean; onOpenChange: (open: boolean) => void; name?: string }) {
  const t = useT();
  const logout = useLogout();
  const navigate = useNavigate();
  return (
    <Dialog open={open} onOpenChange={(next) => { if (!logout.isPending) onOpenChange(next); }}
      title={t("Sign out of dev-hub?", "Đăng xuất khỏi dev-hub?")}
      description={name
        ? t(`You are signed in as ${name}. You will need your password to come back.`, `Bạn đang đăng nhập là ${name}. Cần mật khẩu để vào lại.`)
        : t("You will need your password to come back.", "Cần mật khẩu để vào lại.")}
      footer={<>
        <Button variant="ghost" disabled={logout.isPending} onClick={() => onOpenChange(false)}>{t("Stay signed in", "Ở lại")}</Button>
        <Button variant="ink" icon="logout" disabled={logout.isPending}
          onClick={() => logout.mutate(undefined, { onSettled: () => { onOpenChange(false); navigate("/login"); } })}>
          {logout.isPending ? t("Signing out…", "Đang đăng xuất…") : t("Sign out", "Đăng xuất")}
        </Button>
      </>}>
      {null}
    </Dialog>
  );
}
