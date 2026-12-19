// The words of a failure (ADR 0014): the server's cause, then "Fix:" and the next step, then each problem with its
// own fix. A network error or a server older than 0.3.0 shows its one message.
import { ApiError } from "../../lib/api";
import { useT } from "../../lib/i18n";

const MAX_PROBLEMS = 20;

export function ErrorText({ error, code = false }: { error: unknown; code?: boolean }) {
  const t = useT();
  if (!(error instanceof Error)) return <>{t("Something went wrong.", "Đã có lỗi.")}</>;
  if (!(error instanceof ApiError)) return <>{error.message}</>;
  // A refusal about one thing carries that one problem, with the same words as the error: listed once.
  const only = error.problems.length === 1 && error.problems[0]!.message === error.cause;
  const problems = only ? [] : error.problems.slice(0, MAX_PROBLEMS);
  return (
    <div className="col" style={{ gap: 4 }}>
      <span>
        {error.cause}
        {code && <span className="faint mono"> · {error.code}</span>}
      </span>
      {error.fix && (
        <span>
          <b>{t("Fix:", "Cách sửa:")}</b> {error.fix}
        </span>
      )}
      {problems.length > 0 && (
        <ul style={{ margin: 0, paddingLeft: 18 }}>
          {problems.map((p, i) => (
            <li key={`${p.path}-${p.code}-${i}`}>
              {p.path && <span className="mono">{p.path} </span>}
              <span className="faint mono">[{p.code}]</span> {p.message}
              {p.fix && <> {t("Fix:", "Cách sửa:")} {p.fix}</>}
            </li>
          ))}
        </ul>
      )}
      {error.problems.length > MAX_PROBLEMS && (
        <span className="faint">{t(`… and ${error.problems.length - MAX_PROBLEMS} more`, `… và ${error.problems.length - MAX_PROBLEMS} lỗi nữa`)}</span>
      )}
    </div>
  );
}
