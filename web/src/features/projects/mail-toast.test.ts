// The one sentence the web says about the invitation e-mail, in both languages.
import { describe, expect, it } from "vitest";
import { mailToast } from "./mail-toast";

const en = (en: string) => en;
const vi = (_en: string, vi: string) => vi;

describe("mailToast", () => {
  it("is quiet when this server sends no mail", () => {
    expect(mailToast("off", "chi@example.com", en)).toBeNull();
  });
  it("says the invitation or the new link went", () => {
    expect(mailToast("sent", "chi@example.com", en)).toEqual({ kind: "ok", message: "Invitation e-mailed to chi@example.com." });
    expect(mailToast("sent", "chi@example.com", en, "link")).toEqual({ kind: "ok", message: "New link e-mailed to chi@example.com." });
  });
  it("says what to do when it did not, without a cause", () => {
    expect(mailToast("failed", "chi@example.com", en)).toEqual({ kind: "fail", message: "Could not send the e-mail. Send the link yourself." });
    expect(mailToast("failed", "chi@example.com", vi)?.message).toBe("Không gửi được e-mail. Hãy tự gửi link cho người được mời.");
  });
});
