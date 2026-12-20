// The two-column frame of the pages outside the app (sign in, join, connect): a stage on the left, one card on the
// right. Mockups login.html, join.html, connect.html.
import type { ReactNode } from "react";
import { useMeta } from "../../api/use-session";
import { BrandMark } from "../../components/layout/BrandMark";
import { PreferenceControls } from "../../components/layout/PreferenceControls";
import { Wordmark } from "../../components/layout/Wordmark";
import { Icon, type IconName } from "../../components/ui/Icon";
import { PRODUCT_NAME } from "../../lib/product-name";
import { formatServerVersion } from "../../lib/server-version";

export function SignInFrame({ label, stage, stageFoot, note, children }: {
  label: string; stage: ReactNode; stageFoot: string[]; note: string; children: ReactNode;
}) {
  const version = formatServerVersion(useMeta().data);
  return (
    <div className="login-page">
      <section className="login-stage dotgrid" aria-label={label}>
        <div className="login-brand"><BrandMark size={22} /><Wordmark />{version && <span className="ver" title={version.title}>{version.text}</span>}</div>
        {stage}
        <div className="login-stage-foot">
          {stageFoot.map((item, index) => <span key={item}>{index > 0 && "·  "}{item}</span>)}
        </div>
      </section>
      <main className="login-side">
        <div className="login-side-top"><PreferenceControls /></div>
        <div className="login-side-body">{children}</div>
        <div className="login-side-foot"><span title={version?.title}>{PRODUCT_NAME} {version?.text ?? ""}</span><span>{note}</span></div>
      </main>
    </div>
  );
}

/** One card of the frame: a labelled header, a title with a lead line, the body, an optional foot. */
export function SignInCard({ icon, label, aside, title, lead, children, foot }: {
  icon: IconName; label: string; aside?: ReactNode; title: string; lead: ReactNode; children?: ReactNode; foot?: ReactNode;
}) {
  return (
    <section className="panel login-card" aria-label={label}>
      <div className="panel-h"><Icon name={icon} small /><span className="lbl">{label}</span><span className="grow" />{aside}</div>
      <div className="panel-b">
        <div><h1>{title}</h1><p className="lead">{lead}</p></div>
        {children}
      </div>
      {foot && <div className="login-card-foot">{foot}</div>}
    </section>
  );
}
