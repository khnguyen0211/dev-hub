// Which code the server runs (plan 005 FR-16): `0.3.0 · c650089`, the version alone from a server that answers no
// commit (0.2.0 or a build without one), nothing while the answer loads. Shown by the rail and the sign-in frame.
export type ServerMeta = { server_version: string; commit?: string | null };

export function formatServerVersion(meta: ServerMeta | undefined): { text: string; title: string } | null {
  if (!meta) return null;
  const { server_version: version, commit } = meta;
  return commit
    ? { text: `${version} · ${commit}`, title: `Server ${version}, commit ${commit}` }
    : { text: version, title: `Server ${version}` };
}
