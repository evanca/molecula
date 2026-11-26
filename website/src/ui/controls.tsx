import { useEffect, useRef, type InputHTMLAttributes, type ReactNode, type Ref } from 'react';
import { UploadIcon } from './icons';
import './components.css';

/** A white answer row: a radio (or checkbox) and its label, 48 px tall. */
export function OptionRow({ children, className, type = 'radio', ...input }: InputHTMLAttributes<HTMLInputElement> & { children: ReactNode }) {
  return <label className={className ? 'option-row ' + className : 'option-row'}>
    <input type={type} {...input} />
    {children}
  </label>;
}

/**
 * A file picker drawn as an outlined pill. The transparent input covers the pill, so the pill is its
 * click and focus target and the label text is its accessible name.
 */
export function FileButton({ children, inputRef, className, ...input }: Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> & {
  children: ReactNode;
  inputRef?: Ref<HTMLInputElement>;
}) {
  return <label className={className ? 'btn btn-secondary file-button ' + className : 'btn btn-secondary file-button'}>
    <UploadIcon size={18} />{children}
    <input ref={inputRef} type="file" {...input} />
  </label>;
}

/** An 8 px ink bar on the media surface. `value` runs from 0 to `max`. */
export function ProgressBar({ value, max = 1, label }: { value: number; max?: number; label: string }) {
  return <progress className="progress-bar" value={value} max={max} aria-label={label} />;
}

/** A modal dialog: 28 px radius, the only surface that casts a shadow. */
export function Dialog({ open, label, onClose, children }: { open: boolean; label: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog?.open) dialog?.showModal();
    else if (!open && dialog?.open) dialog.close();
  }, [open]);
  return <dialog ref={ref} className="dialog" aria-label={label} onCancel={onClose}>{children}</dialog>;
}
