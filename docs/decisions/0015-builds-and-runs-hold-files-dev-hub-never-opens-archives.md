# 0015. Builds and runs hold the files of one call, never folders; dev-hub never opens an archive

- Status: Accepted
- Date: 2026-12-19
- Decided by: owner (2026-12-18, quoted below); the kinds of content and the limits by the agent in plan 005,
  approved with the plan

## Context

- A build is not always one `.msi` or `.exe`; it can come with a zip or a folder of files. The owner: "Builds không
  hẳn chỉ là một file msi, hay mộ file exe, mà nó có thể có cả folder zip trong đó".
- Testers push logs as one zip, several files or a folder, from several computers. The owner settled the rule:
  "với build & runs thì ko chấp nhận folder. cần messages phản hồi rõ ràng … nếu là file zip thì sẽ ko đọc đc, lúc
  này UI cần có UI để show lên cho user biết ko thể đọc zip, hãy download … server ko giải nén"; and to keep
  pushes from many computers apart, "một rule nào để tự sinh ra 1 folder, rồi chứa file zip đó".
- Today the CLI flattens a folder given to `publish-build` or `push-run`; a run takes 20 files and the refusal says
  "zip the rest"; a UTF-16 log counts as binary (`server/app/infra/text_files.py`).
- Opening archives on the server would mean parsing untrusted formats on the VPS (zip bombs, paths that escape a
  folder) for every upload.

## Decision

- **One call, one record.** One `publish-build` makes one build; one `push-run` makes one run. Each is shown as a
  folder of its own, named by the build's version or by the run's number and name (`#12 smoke-ffb`) with its device,
  never by a file name. Builds and runs are immutable: no file is added later.
- **Files only.** A build takes 1 to 20 files, a run 1 to 100, of any type, with plain names (no folder separator).
  A folder is refused before any upload, with the cause and both fixes: pass the files, or zip the folder (the
  command for the user's system).
- **Kinds by content.** Every stored file is `text` (UTF-8, UTF-8 with BOM, UTF-16 with BOM), `archive` (zip, 7z,
  rar, gzip by their first bytes) or `binary`, decided from its first 8 KB in one place of the server.
- **Archives are never opened** on dev-hub: not decompressed, listed or previewed. They are stored as they are and
  downloaded with `devhub pull-build` / `devhub pull-run`, then opened on the user's computer. The web shows an
  archive panel with the download; reading lines of an archive is refused with the pull command as its fix.
- Text files keep their reads, search and error counts; a run with no text file shows its errors as not counted.
- The web groups runs by the build they tested, then runs without a build.

## Consequences

- The server stays simple and safe: no archive parser, no decompression cost.
- Logs inside a zip are not readable or searchable on dev-hub; agents pull and unzip them (the fix says so). Teams
  that want logs readable push the log files themselves (up to 100 per run).
- The CLI does the folder check, so a folder never reaches the server; the server refuses names with separators too.
- Undo: reading inside archives could be added later as an explicit, limited feature with its own ADR.

## Alternatives considered

- Keep a folder tree inside a build (relative paths; mockup round 1): the owner chose files only.
- The CLI unzips before upload: the stored files would differ from what was delivered (SHA-256 of the zip lost),
  and a tester would not find the zip they pushed.
- The server indexes zip entries: an untrusted-archive parser on the VPS; the owner: "server ko giải nén".
