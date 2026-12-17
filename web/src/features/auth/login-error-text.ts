// Sign-in errors in the viewer's language: the server's message stays the source (and the English text); the
// two codes a sign-in can answer get a Vietnamese line. Unknown codes show the server's message as it is.
import { ApiError } from "../../lib/api";
import type { Lang } from "../../lib/i18n";

const VI: Record<string, string> = {
  unauthenticated: "Email hoặc mật khẩu không đúng.",
  rate_limited: "Đăng nhập sai quá nhiều lần; chờ năm phút rồi thử lại.",
};

export function loginErrorText(error: Error, lang: Lang): string {
  if (lang === "vi" && error instanceof ApiError && VI[error.code]) return VI[error.code]!;
  return error.message;
}
