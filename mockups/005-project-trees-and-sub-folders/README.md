# Mockups — plan 005, project-rooted trees, sub-folders from a push, build and run folders

Status: **Approved** (round 2; owner, 2026-12-19: "OK good, tôi thấy mockup ổn, ready để implement thực sự").
Plan: `plans/005-project-trees-and-sub-folders/`. Round 1: superseded by the owner's discussion (no folders in builds and
runs).

## Round 2 (2026-12-18)

Owner, after round 1: builds and runs take files, never folders ("với build & runs thì ko chấp nhận folder. cần
messages phản hồi rõ ràng"); a zip is stored as is and never opened ("nếu là file zip thì sẽ ko đọc đc, lúc này UI
cần có UI để show lên cho user biết"); a push creates folders at any level below the root, with a project option
("khi tạo project, cũng sẽ có option cho phép hay không"); names that differ only in case are refused everywhere,
the web included ("behavior của web cũng phải giống vậy").

Rule shown: **one publish = one build = one folder; one push-run = one run = one folder**, holding the files of that
call. The folder is named by the build version, or by the run number, name and machine; never by a file name.

| Screen | Shows | States |
|---|---|---|
| `builds.html` | Build `1.4.2-rc4/` with an `.exe` (binary panel), a `.zip` (archive panel: "dev-hub does not open archives", Download, `devhub pull-build`) and a `.md` (rendered); build `1.4.2-rc3/` of one zip only; the build overview lists each file with its kind (binary, archive, text). Click a file to open it (`?file=exe|zip|notes`) | normal; folder refused (CLI answer with the files form and the zip form); no builds |
| `runs.html` | Runs grouped by the build they tested, then `no build`; `#13` three logs (readable, 3 err), `#12` one `abcd.zip` (errors "–", inspector "not counted (archive)", summary agents read), `#11` a log and a zip in one push. Click `abcd.zip` (`?file=zip`) | normal; folder refused; same name (`Service.log` and `service.log`); no runs |
| `files.html` | A push created `Logs/DEMO-142/` and `captures/` ("new · r14"); a refused push lists a case clash (`logs/` exists as `Logs/`), a folder the project option does not allow, a file type a folder refuses; the web Add folder dialog refuses `logs/DEMO-150` the same way | push created folders; push refused; name clash; normal; empty project |
| `projects.html` | Option "Pushes create folders" in the new-project dialog and in Structure; the Structure table shows who created each folder (owner, or a device's push) instead of the old "Open" column | normal; new |

Open for the owner: the "push refused" state lists reasons from two project settings at once (option on and off) to
show every message; a real refusal holds only the reasons that apply. The Projects page body is still the round 4
layout (machines); only the option and the Structure table changed here, the shipped page (plan 003) keeps its own
layout.

Screenshots: `round-2/screenshots/`.

Open over http: `python -m http.server` in `round-1/`, then `builds.html`, `runs.html`, `files.html`. Base: the
approved round 4d of plan 001 (`mockups/001-mvp-context-exchange/round-4/`), same assets, same look; only the
explorers and the states below change. Sample data only.

## Request

Owner, 2026-12-18:

> 1. agent nên có quyền tạo sub folder trong project, tôi đã cân nhắc và quyết định lại
> 2. trong một số trường hợp, Builds không hẳn chỉ là một file msi, hay một file exe, mà nó có thể có cả folder zip
>    trong đó. -> consider lại và update
>
> build và runs (các file logs), cũng sẽ thuộc về project … nên tôi expect cũng có UI tương tự ở đây [the Files
> tree rooted at `FANATEC-CORE/` with the revision picker]. để biết logs, và builds thuộc về project nào

Owner's choices the same day: a push creates missing sub-folders below an existing folder; owners and members alike;
a build keeps its folder tree (relative paths); Builds and Runs keep their own menus with the same tree look as Files.

## Round 1 (2026-12-18)

| Screen | Purpose, scenario | States |
|---|---|---|
| `builds.html` | Explorer rooted at `sample-project/` with "Builds · 4" and the total size; each build is a folder (`1.4.2-rc4/`, revision tag `r9`, error count) holding its files and sub-folders (`data/profiles/default.ini`); a `.zip` is one file, kept as published. The file table shows relative paths, the inspector the CLI call | normal; many files (a folder of 236 files shown collapsed with its count); no builds (`devhub publish-build 1.0.0 out/Release/`) |
| `runs.html` | Explorer rooted at `sample-project/` with "Runs · 12"; runs by day as folders `#12 rc4-bench-run/` (build tag, errors); the open run shows its log tree (`service/service.log`, `ffb/trace.log`); tabs and the viewer path use the relative path | normal |
| `files.html` | A push that created sub-folders: `logs/DEMO-142/` and `logs/DEMO-142/captures/` marked "new · r14", a confirmation listing the created folders; the refused push now names the real rule (a new top-level folder is an owner's step) | push created folders; normal; push refused; empty project |

Decisions this round makes:
- Same tree component and header in the three explorers: project root, a selector (revision for Files, the kind and
  count for Builds and Runs), folders with counts, files with sizes.
- A build or run is a folder in the tree; its files keep their relative paths. Archives are never unpacked by the
  server.
- The "open folder" unlock icon is gone: every user with write rights creates sub-folders below an existing folder.
  The lock stays on top-level folders (an owner's structure).

Open for the owner:
- Folders created by a push are shown "new · rN" until the next revision. Keep that marker, or no marker.
- At 1280 px the build table wraps (three-column layout of round 4); the web app sizes the columns, not changed here.

Screenshots: `round-1/screenshots/` (builds 1440 light, builds many files 1280 dark, runs 1440 light and dark, files
push created folders 1440 light).
