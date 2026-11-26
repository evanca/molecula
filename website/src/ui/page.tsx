import type { ReactNode } from 'react';
import './page.css';

/** A page title: the sentence-case eyebrow with an accent dot, an optional chip, the h1, its intro and what follows it. */
export function PageHead({ eyebrow, chip, title, children, below }: {
  eyebrow: string; chip?: ReactNode; title: ReactNode; children?: ReactNode; below?: ReactNode;
}) {
  return <div className="page-head">
    <div className="page-head-eyebrow"><p className="eyebrow">{eyebrow}</p>{chip}</div>
    <h1 className="page-title">{title}</h1>
    {children && <p className="page-intro">{children}</p>}
    {below}
  </div>;
}

/** A 48 px circle holding a decorative stroke icon. */
export function IconCircle({ children, onCard = false }: { children: ReactNode; onCard?: boolean }) {
  return <span aria-hidden="true" className={onCard ? 'icon-circle icon-circle-on-card' : 'icon-circle'}>{children}</span>;
}

/** Splits a message after its first sentence, so the sentence can read as the alert's heading. */
function firstSentence(text: string): [string, string] {
  const end = text.search(/[.!?](\s|$)/);
  return end < 0 ? [text, ''] : [text.slice(0, end + 1), text.slice(end + 1).trim()];
}

/** A problem with a red edge: a bold heading and the fix, announced as an alert. */
export function Alert({ title, children }: { title?: ReactNode; children: ReactNode }) {
  const [head, body] = title === undefined && typeof children === 'string' ? firstSentence(children) : [title, children];
  return <div role="alert" className="alert">
    {head && <strong className="alert-title">{head}</strong>}
    {body && <span>{body}</span>}
  </div>;
}
