// Machine name with its role square: teal for an owner machine (dev), orange for a member (test). Mockup `.m`.
export function MachineTag({ name, role, off }: { name: string; role?: "owner" | "member" | string; off?: boolean }) {
  const tone = role === "owner" ? "dev" : role === "member" ? "test" : "";
  return <span className={["m", tone, off && "off"].filter(Boolean).join(" ")}>{name}</span>;
}
