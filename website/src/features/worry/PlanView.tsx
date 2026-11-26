import { useState } from 'react';
import { changeKnown } from '../../domain/worry-conversation';
import { cantTell, clinicCard, planText, planTitle, whileWaitingTitle } from '../../domain/worry-lines';
import { Button, Card, Chip, InfoNote } from '../../ui';
import type { Worry } from './useWorry';

function List({ title, from, items }: { title: string; from: string; items: string[] }) {
  if (!items.length) return null;
  return <Card as="section" className="worry-plan-part">
    <Chip dot="none" onCard>{from}</Chip>
    <h3>{title}</h3>
    <ul>{items.map(item => <li key={item}>{item}</li>)}</ul>
  </Card>;
}

export function PlanView({ worry }: { worry: Worry }) {
  const [copied, setCopied] = useState<'yes' | 'no' | null>(null);
  const conversation = worry.conversation;
  if (!conversation) return null;
  const appointment = conversation.context.appointment;
  const changed = changeKnown(conversation, worry.report);
  const card = clinicCard(appointment, changed);
  const plan = worry.plan;
  const copy = async () => {
    if (!plan) return;
    try { await navigator.clipboard.writeText(planText(plan, appointment, conversation.context.sample, changed)); setCopied('yes'); } catch { setCopied('no'); }
  };

  return <section className="check-card worry-view">
    <p className="eyebrow">Your plan · in this tab only</p>
    <h2>{planTitle(appointment, changed)}</h2>
    <p>The clinic card is Molecula's own, and your notes and questions come from your answers. The rest is from cloud AI, which may contain mistakes.</p>
    <InfoNote tone="warning" data-testid="plan-clinic"><span><strong>{card.title}</strong> {card.text}</span></InfoNote>
    {worry.sending && <Card className="worry-state" role="status">
      <h3><span className="spinner" aria-hidden="true" />Cloud AI is writing its part of your plan…</h3>
      <p>Your own notes and questions are already in your plan.</p>
      <Button variant="secondary" small onClick={worry.toTalk}>Back to the conversation</Button>
    </Card>}
    {plan && <>
      {worry.planFailed && <Card className="worry-state" role="alert">
        <h3>Your plan, from your own answers</h3>
        <p>Cloud AI couldn't write its part, so the plan shows the clinic card, Tell the clinic and your own questions. You can try again for the rest.</p>
        <Button variant="secondary" small onClick={worry.retryPlan}>Try again</Button>
      </Card>}
      {worry.planStale && <Card className="worry-state" role="status">
        <h3>Your answers changed</h3>
        <p>Cloud AI wrote its part before you reported a change or symptom, so the plan now shows the clinic card, Tell the clinic and your own questions. You can make it again for the rest.</p>
        <Button variant="secondary" small onClick={worry.retryPlan}>Make my plan again</Button>
      </Card>}
      <List title={whileWaitingTitle(changed)} from="Cloud AI" items={plan.while_waiting} />
      <List title="Bring or write down" from="Cloud AI" items={plan.bring} />
      <List title="Tell the clinic" from="From your answers" items={plan.tell} />
      <List title="My questions" from="Your questions first, then cloud AI's" items={plan.questions} />
      <p className="meta">{cantTell}</p>
      <div className="actions">
        <Button variant="secondary" onClick={() => void copy()}>Copy plan</Button>
        <Button onClick={worry.finish}>I'm done</Button>
        <Button variant="text" onClick={worry.toTalk}>Back to the conversation</Button>
      </div>
      {copied && <p className="meta" role="status">{copied === 'yes' ? 'Plan copied. It includes the clinic card.' : "Couldn't copy here. Select the text instead."}</p>}
    </>}
  </section>;
}
