import { Button, Dialog } from '../../ui';
import { AboutText } from './AboutText';

export type Modal = 'reset' | 'clear-photo' | 'clear-at-close' | 'privacy' | 'about';
const labels: Record<Modal, string> = {
  reset: 'Clear this check', 'clear-photo': 'Clear this check', 'clear-at-close': 'Clear this check', privacy: 'Privacy and limitations', about: 'About Molecula',
};

export function CheckDialogs({ dialog, close, reset, clearPhoto, clearAtClose }: {
  dialog: Modal | null;
  close: () => void;
  reset: () => void;
  clearPhoto: () => void;
  clearAtClose: () => void;
}) {
  const clearing = dialog === 'reset' || dialog === 'clear-photo' || dialog === 'clear-at-close';
  const confirm = dialog === 'reset' ? reset : dialog === 'clear-at-close' ? clearAtClose : clearPhoto;
  return <Dialog open={dialog !== null} label={dialog ? labels[dialog] : ''} onClose={close}>
    {dialog === 'privacy' && <><h2>Privacy and limitations</h2>
      <p>For adults 18 and over.</p>
      <p>Your photo, AI suggestions, corrections, size answer and history stay on this computer, in this tab. Talk it through clears your photo from the page before anything goes to cloud AI. Your worry choices, conversation and plan stay in this tab. Start over or reload to clear them.</p>
      <p>Chrome may download a model. The optional worry conversation sends nothing until you press Talk it through. It then sends your worry choices and your A to E answers, as Molecula's fixed sentences, and each choice you send after that, to Google's Gemini through Firebase AI Logic, with technical service information. Make my plan sends the conversation so far with a fixed plan instruction. Your photo, its details and anything you typed are never sent.</p>
      <p>AI observations, cloud AI replies and your answers can be wrong. Molecula's wording hasn't been through legal or clinical review.</p></>}
    {dialog === 'about' && <AboutText />}
    {clearing && <><h2>Clear this check?</h2><p>This clears the photo, suggestions, corrections, answers, worry choices, conversation and plan.</p></>}
    <div className="dialog-actions">
      {clearing && <Button onClick={confirm}>{dialog === 'clear-at-close' ? 'Delete now' : 'Clear and start over'}</Button>}
      <Button variant="secondary" onClick={close}>{clearing ? 'Keep this check' : 'Close'}</Button>
    </div>
  </Dialog>;
}
