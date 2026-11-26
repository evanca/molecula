import type { HTMLAttributes, ReactNode } from 'react';
import ring from '../../../design/icons/marked-ring.svg';
import './components.css';

const join = (...names: (string | false | undefined)[]) => names.filter(Boolean).join(' ');

/** A 30 px pill label. An accent dot marks the AI, an ink dot the person, a hollow dot a sign not noticed. */
export function Chip({ dot = 'accent', onCard = false, className, children, ...props }: HTMLAttributes<HTMLSpanElement> & {
  dot?: 'accent' | 'ink' | 'hollow' | 'none';
  onCard?: boolean;
}) {
  return <span className={join('chip', onCard && 'chip-on-card', className)} {...props}>
    {dot !== 'none' && <span aria-hidden="true" className={join('dot', dot !== 'accent' && 'dot-' + dot)} />}
    {children}
  </span>;
}

/** A #F3F3F4 group with no border or shadow. */
export function Card({ as: Tag = 'div', className, ...props }: HTMLAttributes<HTMLElement> & { as?: 'div' | 'section' | 'article' | 'aside' }) {
  return <Tag className={join('card', className)} {...props} />;
}

/** A photo or illustration on the media surface. */
export function MediaFrame({ src, alt, caption, className }: { src: string; alt: string; caption?: ReactNode; className?: string }) {
  return <figure className={join('media-frame', className)}>
    <img src={src} alt={alt} />
    {caption && <figcaption>{caption}</figcaption>}
  </figure>;
}

/** A short note on the info surface with an accent dot; warnings use the warning colours. */
export function InfoNote({ tone = 'info', className, ...props }: HTMLAttributes<HTMLParagraphElement> & { tone?: 'info' | 'warning' }) {
  return <p className={join('info-note', tone === 'warning' && 'info-note-warning', className)} {...props} />;
}

/**
 * The A–E letter tile that replaces the watercolour sign icons. `marked` circles it with an even red
 * ring, which only ever marks a sign the person noticed and always comes with a Noticed chip.
 */
export function LetterTile({ letter, onPage = false, large = false, small = false, decorative = true, marked = false }: {
  letter: string;
  onPage?: boolean;
  large?: boolean;
  small?: boolean;
  decorative?: boolean;
  marked?: boolean;
}) {
  const tile = <span aria-hidden={decorative || undefined}
    className={join('letter-tile', onPage && 'letter-tile-on-page', large && 'letter-tile-large', small && 'letter-tile-small')}>{letter}</span>;
  if (!marked) return tile;
  return <span className="letter-mark">{tile}<img className="letter-ring" src={ring} alt="" /></span>;
}
