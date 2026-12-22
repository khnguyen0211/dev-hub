// The data of the UI checks (plan 009 D9.3): the same every time, typed by the API types, in the states that real data
// rarely has. "long" holds names without a space, as Windows paths and test names have them; "many" fills a page.
import type {
  Activity, ActivityPage, Build, BuildDetail, ConnectView, Device, FileEntry, FileVersion, Folder, Invitation, JoinPreview,
  Lines, LogSlice, Me, MyInvitation, Overview, Project, ProjectSummary, ProjectUser, Revision, Run, RunPage, Tree,
} from "../../src/api/types";

export type UiState = "normal" | "empty" | "long" | "many" | "error";
type Data = Exclude<UiState, "error">;

export const PROJECT = "sample-project";
const AT = "2026-12-22T09:30:00Z";
const AN = "An Tran @ dev-pc";
const LONG = "MotorCalibrationWithOverTemperatureAndSteeringWheelButtons_".repeat(4).slice(0, 200);
const LONG_PATH = `bench-notes/${"DeeplyNestedMeasurementFolder/".repeat(12)}${LONG}`.slice(0, 390) + ".md";
const VIET = "Nguyễn Thị Ngọc Ánh Đặng Hữu Phước";
const PROSE = "The motor stalls after the second calibration when the wheel is hot. ".repeat(60).slice(0, 4000);
const sha = (n: number) => n.toString(16).padStart(8, "0").repeat(8);
const times = <T>(n: number, make: (i: number) => T): T[] => Array.from({ length: n }, (_, i) => make(i));
const ago = (minutes: number) => new Date(Date.parse(AT) - minutes * 60_000).toISOString();

export const me: Me = { user_id: "u1", name: "An Tran", email: "an@example.com", is_admin: true, device: null };

export function project(s: Data): Project {
  return {
    name: PROJECT, description: s === "long" ? PROSE.slice(0, 400) : "A sample product", role: "owner",
    permissions: ["read", "write_files", "delete_files", "publish_build", "push_run", "delete_records", "manage_structure",
      "manage_users", "delete_project"],
    push_creates_folders: true, created_by: s === "long" ? VIET : "An Tran", created_at: AT,
  };
}

export function projects(s: Data): ProjectSummary[] {
  const one = (name: string, i: number): ProjectSummary => ({
    name, description: s === "long" ? PROSE.slice(0, 400) : "A sample product", role: i % 3 ? "member" : "owner", revision: 12 + i,
    file_count: 48, build_count: 6, run_count: 23, newest_build: s === "long" ? LONG.slice(0, 64) : "1.4.0",
  });
  const names = { normal: ["second-project"], long: ["p".repeat(64)], many: times(40, (i) => `project-${i + 1}`), empty: [] }[s];
  return [one(PROJECT, 0), ...names.map((n, i) => one(n, i + 1))];
}

function file(path: string, i: number, by = AN): FileEntry {
  const kind = path.endsWith(".zip") ? "archive" : path.endsWith(".exe") ? "binary" : "text";
  return { path, version: 1 + (i % 4), revision: 1 + (i % 12), sha256: sha(i), size: 900 + i * 37, kind, is_text: kind === "text",
    content_type: "application/octet-stream", pushed_by: by, pushed_at: ago(i) };
}

export function tree(s: Data): Tree {
  const paths = {
    normal: ["knowledge/protocol.md", "knowledge/motor.md", "bench-notes/bench.txt", "bench-notes/tool.exe", "specs/logs.zip"],
    empty: [],
    long: ["knowledge/protocol.md", LONG_PATH, `bench-notes/${LONG}.txt`],
    many: ["knowledge/protocol.md", ...times(999, (i) => `folder-${String(i % 40).padStart(2, "0")}/note-${i}.md`)],
  }[s];
  return { revision: s === "empty" ? 0 : 12, files: paths.map((p, i) => file(p, i, s === "long" ? `${VIET} @ ${"d".repeat(60)}` : AN)),
    next_cursor: s === "many" ? "next" : null };
}

export function folders(s: Data): Folder[] {
  const paths = [...new Set(tree(s).files.map((f) => f.path.split("/")[0] ?? ""))];
  return ["", ...paths].map((path, i) => ({
    id: `f${i}`, path, description: path === "" ? "Project root" : s === "long" ? PROSE.slice(0, 600) : "What belongs in here",
    allowed_extensions: i % 2 ? [".md", ".txt"] : [], is_open: false, created_revision: null, created_by: "An Tran", created_at: AT,
  }));
}

export function revisions(s: Data): Revision[] {
  return times(s === "empty" ? 0 : s === "many" ? 200 : 12, (i) => ({
    number: (s === "many" ? 200 : 12) - i, author: AN, message: s === "long" ? PROSE.slice(0, 300) : "torque limits", file_count: 3,
    created_at: ago(i * 60),
  }));
}

export function versions(): FileVersion[] {
  return times(3, (i) => ({ version: 3 - i, revision: 12 - i, deleted: false, kind: "text", sha256: sha(i), size: 1200, pushed_by: AN,
    pushed_at: ago(i * 60) }));
}

export function lines(path: string, s: Data): Lines {
  const text = ["# Protocol", "", "The motor starts with a **calibration**.", s === "long" ? LONG : "Then torque follows.", "",
    "| Step | Time |", "|---|---|", "| Warm up | 10 s |"];
  return { path, version: 3, revision: 12, from_line: 1, total_lines: text.length, next_from_line: null, pushed_by: AN, pushed_at: AT,
    lines: text.map((t, i) => ({ n: i + 1, text: t })) };
}

export function build(i: number, s: Data): Build {
  const version = s === "long" ? `${i}.${LONG}`.slice(0, 64) : `1.${i}.0`;
  const names = s === "long" ? [`${LONG.slice(0, 196)}.exe`] : ["Setup.exe", "symbols.zip", "release-notes.md"];
  return {
    version, revision: i + 1, git_commit: s === "long" ? "0123456789abcdef0123456789abcdef01234567" : "9f2c1ab",
    notes: s === "long" ? PROSE : "Torque limits", pinned: i === 1, published_by: s === "long" ? `${VIET} @ ${"d".repeat(60)}` : AN,
    run_count: 2, error_count: 3, failed_runs: 1, created_at: ago(1000 - i),
    files: names.map((name, n) => ({ name, sha256: sha(n), size: 48_000_000,
      kind: name.endsWith(".zip") ? "archive" : name.endsWith(".md") ? "text" : "binary" })),
  };
}

export function builds(s: Data): Build[] {
  const count = { normal: 4, empty: 0, long: 3, many: 100 }[s];
  return times(count, (i) => build(count - i, s));
}

export function run(number: number, s: Data): Run {
  const names = s === "long" ? [`${LONG.slice(0, 196)}.log`, `${LONG.slice(0, 180)}-2.log`] : ["service.log", "screen.png"];
  const of = builds(s)[0];
  return {
    number, name: s === "long" ? LONG : `bench ${number}`, build: of?.version ?? null, build_revision: of?.revision ?? null,
    status: number % 3 === 0 ? "fail" : number % 3 === 1 ? "pass" : "unknown", summary: s === "long" ? PROSE : "Torque reached 21 Nm",
    environment: s === "long" ? { [LONG.slice(0, 80)]: LONG } : { device: "W30", firmware: "1.4.0" },
    error_count: number % 3 === 0 ? 3 : 0, errors_counted: true, pulled_by: s === "long" ? times(6, (i) => `${VIET} @ rig-${i}`) : [AN],
    pushed_by: s === "long" ? `${VIET} @ ${"d".repeat(60)}` : "Binh Le @ test-pc", created_at: ago(1000 - number),
    files: names.map((name, n) => ({ name, size: 120_000, sha256: sha(n), is_text: name.endsWith(".log"),
      kind: name.endsWith(".log") ? "text" : "binary", line_count: name.endsWith(".log") ? 6 : null, error_count: n === 0 ? 3 : 0 })),
  };
}

export function runs(s: Data): RunPage {
  const count = { normal: 7, empty: 0, long: 3, many: 100 }[s];
  const newest = s === "many" ? 130 : count;
  return { runs: times(count, (i) => run(newest - i, s)), next_cursor: s === "many" ? "next" : null };
}

export function log(number: number, name: string, s: Data): LogSlice {
  const text = ["10:00:01 INFO start", "10:00:02 ERROR motor stalled", s === "long" ? `10:00:03 INFO ${LONG}${LONG}` : "10:00:03 INFO retry",
    "10:00:04 ERROR motor stalled", "10:00:05 FATAL stop", "10:00:06 INFO end"];
  return { run: number, file: name, total_lines: text.length, from_line: 1, grep: null, next_from_line: null, pushed_by: AN, pushed_at: AT,
    lines: text.map((t, i) => ({ n: i + 1, text: t })) };
}

export function buildDetail(version: string, s: Data): BuildDetail {
  const found = builds(s).find((b) => b.version === version) ?? build(1, s);
  return { build: found, runs: times(2, (i) => ({ ...run(3 - i, s), build: version })) };
}

export function activity(s: Data): ActivityPage {
  const kinds = [["push_run", "runs", "#7 bench 7 · 1.4.0 · fail · 3 error lines"], ["push_files", "files", "r12 · 2 files"],
    ["publish_build", "builds", "1.4.0 · r5 · 3 files"], ["push_files", "files", "refused: knowledge/tool.exe (type_not_allowed)"]] as const;
  const count = { normal: 12, empty: 0, long: 12, many: 200 }[s];
  const entries = times(count, (i): Activity => {
    const [action, kind, summary] = kinds[i % 4] ?? kinds[0];
    return { id: count - i, action, kind, summary: s === "long" ? `${summary} ${LONG_PATH}` : summary, outcome: i % 4 === 3 ? "refused" : "ok",
      actor: s === "long" ? `${VIET} @ ${"d".repeat(60)}` : AN, via_device: true, created_at: ago(i * 7) };
  });
  return { entries, next_cursor: s === "many" ? "next" : null };
}

export function overview(s: Data): Overview {
  const some = s !== "empty";
  return {
    project: project(s), revision: some ? 12 : 0, file_count: tree(s).files.length, build_count: builds(s).length, run_count: runs(s).runs.length,
    newest_build: builds(s)[0]?.version ?? null,
    lineage: {
      revisions: revisions(s).slice(0, 12).map((r) => ({ number: r.number, author: r.author, file_count: 3, created_at: r.created_at })),
      builds: builds(s).slice(0, 20).map((b) => ({ version: b.version, revision: b.revision, created_at: b.created_at })),
      runs: runs(s).runs.slice(0, 20).map((r) => ({ number: r.number, name: r.name, build: r.build, status: r.status, error_count: r.error_count,
        created_at: r.created_at })),
    },
    readiness: [
      { key: "files", label: "The project has files", detail: some ? "r12" : "Push files from a connected device", state: some ? "ok" : "todo" },
      { key: "member", label: "The project is shared", detail: "Users read, pull and push runs", state: "ok" },
      { key: "build", label: "The newest build names its revision", detail: some ? `${builds(s)[0]?.version} → r5` : "Publish a build", state: some ? "ok" : "todo" },
      { key: "run", label: "The newest build has a run", detail: some ? "2 runs" : "Push a run from the test machine", state: some ? "ok" : "todo" },
    ],
    recent_runs: runs(s).runs.slice(0, 5), recent_activity: activity(s).entries.slice(0, 8),
  };
}

export function users(s: Data): ProjectUser[] {
  const one = (i: number, name: string): ProjectUser => ({ user_id: `u${i}`, name, email: s === "long" ? `${"b".repeat(60)}${i}@example.com` : `user${i}@example.com`,
    role: i === 1 ? "owner" : "member", is_you: i === 1, devices: s === "long" ? times(4, (d) => `${"d".repeat(58)}-${d}`) : ["dev-pc"], last_active_at: AT });
  return [one(1, "An Tran"), one(2, s === "long" ? VIET : "Binh Le"), ...times(s === "many" ? 30 : 0, (i) => one(i + 3, `User ${i + 3}`))];
}

export function invitations(s: Data): Invitation[] {
  return s === "empty" ? [] : [{ id: "i1", email: s === "long" ? `${"c".repeat(64)}@example.com` : "chi@example.com", role: "member", invited_by: "An Tran",
    created_at: AT, expires_at: "2026-12-29T09:30:00Z" }];
}

export function myInvitations(s: Data): MyInvitation[] {
  return s === "empty" ? [] : times(2, (i) => ({ id: `m${i}`, project: s === "long" ? "p".repeat(64) : `project-${i}`, project_users: 3, role: "member",
    invited_by: s === "long" ? VIET : "Binh Le", expires_at: "2026-12-29T09:30:00Z" }));
}

export function devices(s: Data): Device[] {
  return times(s === "empty" ? 0 : 3, (i) => ({ id: `d${i}`, name: s === "long" ? `${"d".repeat(58)}-${i}` : `dev-pc-${i}`, is_current: false,
    clients: ["devhub CLI", "Claude Code"], last_project: s === "long" ? "p".repeat(64) : PROJECT, last_used_at: ago(i * 90), created_at: AT,
    expires_at: i === 2 ? null : "2027-03-22T09:30:00Z" }));
}

export const joinPreview: JoinPreview = { state: "open", email: "chi@example.com", has_user: false, invited_by: "An Tran", project: PROJECT,
  role: "member", expires_at: "2026-12-29T09:30:00Z" };

export const connectView: ConnectView = { client_name: "Claude Code (dev-hub)", redirect_host: "localhost", suggested_device: "dev-pc", devices: ["dev-pc"],
  projects: [{ name: PROJECT, role: "owner" }], expires_at: "2026-12-23T03:10:00Z" };
