import { changeKnown } from '../../domain/worry-conversation';
import { closingLines, closingTitle } from '../../domain/worry-lines';
import { Button, Card } from '../../ui';
import type { Worry } from './useWorry';

export function ClosingView({ worry, deleteAll, startOver }: { worry: Worry; deleteAll: () => void; startOver: () => void }) {
  const conversation = worry.conversation;
  const lines = conversation ? closingLines(conversation.context.appointment, changeKnown(conversation, worry.report)) : closingLines('twoWeeks');
  return <section className="check-card worry-view">
    <p className="eyebrow">Done for now</p>
    <h2>{closingTitle}</h2>
    {lines.map(line => <p key={line} data-testid="closing-line">{line}</p>)}
    <Card>
      <h3>Before you close this tab</h3>
      <p>Your plan and your summary are only in this tab. Copy your plan if you want to keep it. Delete everything or Start over deletes them now; closing the tab deletes them too.</p>
    </Card>
    <div className="actions">
      <Button variant="secondary" onClick={worry.backToPlan}>Back to my plan</Button>
      <Button variant="secondary" onClick={deleteAll}>Delete everything</Button>
      <Button onClick={startOver}>Start over</Button>
    </div>
  </section>;
}
