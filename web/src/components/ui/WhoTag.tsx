// Who did it, and where: the user in ink, the device after an "@". Mockup `.who`, `.m`. The server sends the label
// ("An Tran @ dev-pc", or "An Tran" from the web); a device name never holds an "@", so the last one splits it.
import { initials } from "../../lib/format";

export type DeviceTone = "dev" | "test";

export function DeviceTag({ name, tone, off }: { name: string; tone?: DeviceTone; off?: boolean }) {
  return <span className={["m", tone, off && "off"].filter(Boolean).join(" ")} title={name}><span className="ellip">{name}</span></span>;
}

export function splitWho(label: string): { user: string; device?: string } {
  const at = label.lastIndexOf(" @ ");
  return at < 0 ? { user: label } : { user: label.slice(0, at), device: label.slice(at + 3) };
}

export function WhoTag({ who, tone }: { who: string; tone?: DeviceTone }) {
  const { user, device } = splitWho(who);
  return (
    <span className="who" title={who}>
      <span className="av" aria-hidden="true">{initials(user)}</span><b>{user}</b>
      {device && <><span className="at">@</span><DeviceTag name={device} tone={tone} /></>}
    </span>
  );
}
