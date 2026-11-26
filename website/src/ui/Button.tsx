import type { ButtonHTMLAttributes } from 'react';
import './components.css';

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'text';
  small?: boolean;
};

/** Ink pill (primary), outlined pill (secondary) or text link button. */
export function Button({ variant = 'primary', small = false, className, type = 'button', ...props }: Props) {
  const classes = ['btn', 'btn-' + variant, small && 'btn-small', className].filter(Boolean).join(' ');
  return <button type={type} className={classes} {...props} />;
}
