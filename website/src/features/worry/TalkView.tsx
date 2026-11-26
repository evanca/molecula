import { useEffect, useRef, useState, type Ref } from 'react';
import { ownQuestionsFor } from '../../application/worry';
import instruction from '../../domain/worry-instruction.json';
import { clinicLine, photoCleared, photoName, reportedClinicLine } from '../../domain/worry-lines';
import {
  changeKnown, choiceLabel, limitReached, offeredChoices, replyLimit, showsClinicLine, sourcePublisher, sourceTitle, sourceUrl,
  type Turn,
} from '../../domain/worry-conversation';
import type { ChoiceId } from '../../domain/worry';
import { Button, Card, Chip, InfoNote, OptionRow } from '../../ui';
import type { Failure, Worry } from './useWorry';

const failureText: Record<Failure, { title: string; text: string }> = {
  'cloud-offline': { title: "You're offline. Nothing was sent.", text: 'Connect to the internet and press Try again, or make your plan from what you have.' },
  'cloud-timeout': { title: "Cloud AI didn't respond.", text: 'Your choices may have reached it, but no reply came back in time. You can try again or make your plan.' },
  'cloud-unavailable': { title: "Cloud AI isn't available right now.", text: "Your choices may have reached it, but it didn't answer. You can try again or make your plan." },
  'invalid-output': { title: "Molecula couldn't use this reply, so it isn't shown.", text: "It didn't follow Molecula's rules, for example by guessing what the spot is. Try again for a new reply." },
};

function Sources({ turn }: { turn: Turn }) {
  if (!turn.sources.length) return null;
  return <p className="meta worry-sources">Cloud AI read: {turn.sources.map((id, index) => <span key={id}>
    {index > 0 && ' · '}<a href={sourceUrl(id)} target="_blank" rel="noreferrer">{sourceTitle(id)}</a>, {sourcePublisher(id)}
  </span>)}</p>;
}

/** Molecula's own questions under the reply to "What should I ask the dermatologist?" (#77), so that reply always has some. */
function OwnQuestions({ questions }: { questions: string[] }) {
  if (!questions.length) return null;
  return <Card as="section" className="worry-plan-part" data-testid="own-questions">
    <Chip dot="none" onCard>From your answers</Chip>
    <h3>Questions you could ask</h3>
    <ul>{questions.map(question => <li key={question}>{question}</li>)}</ul>
    <p className="meta">Molecula adds these to your plan too.</p>
  </Card>;
}

function Exchange({ turn, concern, questions, ref }: { turn: Turn; concern: string; questions?: string[]; ref?: Ref<HTMLLIElement> }) {
  return <li className="worry-turn" ref={ref} tabIndex={-1}>
    <p className="worry-chose"><span className="meta">You chose</span> {turn.step === 'first' ? concern : choiceLabel(turn.step)}</p>
    <Card className="worry-reply">
      <p className="meta">Cloud AI · may contain mistakes</p>
      <p>{turn.reply.reply}</p>
      <Sources turn={turn} />
    </Card>
    {questions && <OwnQuestions questions={questions} />}
  </li>;
}

export function TalkView({ worry }: { worry: Worry }) {
  const conversation = worry.conversation;
  const [picked, setPicked] = useState<ChoiceId | null>(null);
  // Send unmounts while cloud AI works, so focus moves to the loading state, then to the new reply.
  const loading = useRef<HTMLDivElement>(null);
  const latest = useRef<HTMLLIElement>(null);
  const turns = conversation?.turns.length ?? 0;
  const shown = useRef(turns);
  useEffect(() => {
    if (worry.sending) loading.current?.focus();
    else if (turns !== shown.current) latest.current?.focus();
    shown.current = turns;
  }, [worry.sending, turns]);
  if (!conversation) return null;
  const concern = instruction.concerns[conversation.context.concern].label;
  const offered = offeredChoices(conversation);
  const atLimit = limitReached(conversation);
  const choice = picked && offered.includes(picked) ? picked : null;
  const send = () => { if (choice) { worry.choose(choice); setPicked(null); } };
  // Only under the first such reply, rebuilt from the current answers like the plan, so a later change updates them.
  const askedAt = conversation.turns.findIndex(turn => turn.step === 'what_to_ask');
  const ownQuestions = askedAt >= 0 ? ownQuestionsFor(conversation, worry.report) : undefined;

  return <section className="check-card worry-view">
    <p className="eyebrow">Talk it through · {conversation.turns.length} of {replyLimit} replies</p>
    <h2>{concern}</h2>
    <p>Cloud AI answers the choice you send. It can't see {photoName(worry.sample).toLowerCase()} and can't tell you what the spot is.</p>
    <ol className="worry-thread" aria-live="polite">
      {conversation.turns.map((turn, index) => <Exchange key={index} turn={turn} concern={concern}
        questions={index === askedAt ? ownQuestions : undefined} ref={index === turns - 1 ? latest : undefined} />)}
    </ol>
    {showsClinicLine(conversation, worry.report) && <InfoNote tone="warning" data-testid="clinic-line">
      {changeKnown(conversation, worry.report) ? reportedClinicLine(conversation.context.appointment) : clinicLine}
    </InfoNote>}

    {worry.sending && <div ref={loading} tabIndex={-1}><Card className="worry-state" role="status">
      <h3><span className="spinner" aria-hidden="true" />{worry.pending === 'first' ? 'Cloud AI is reading about your worry…' : 'Cloud AI is answering your choice…'}</h3>
      <p>{worry.pending === 'first' && photoCleared(worry.sample) + ' '}Only your choices and answers go, as short fixed sentences. This usually takes a few seconds.</p>
      <Button variant="secondary" small onClick={worry.stopWaiting}>Stop waiting</Button>
    </Card></div>}

    {!worry.sending && worry.failure && <Card className="worry-state" role="alert">
      <h3>{failureText[worry.failure].title}</h3>
      <p>{failureText[worry.failure].text}</p>
      <div className="actions">
        <Button variant="secondary" small onClick={worry.retry}>Try again</Button>
        <Button small onClick={worry.makePlan}>Make my plan</Button>
      </div>
    </Card>}

    {!worry.sending && !worry.failure && atLimit && <Card className="worry-state" role="status">
      <h3>That was the fourth reply. Time to make your plan.</h3>
      <p>Your plan uses what you talked about.</p>
    </Card>}

    {!worry.sending && !worry.failure && offered.length > 0 && <fieldset className="question worry-next">
      <legend>What would help next?</legend>
      <div className="option-group option-stack">
        {offered.map(id => <OptionRow key={id} name="worry-next" checked={choice === id} onChange={() => setPicked(id)}>{choiceLabel(id)}</OptionRow>)}
      </div>
      <p className="meta">Cloud AI suggests the first choices, and Molecula adds the rest.</p>
      <div className="actions"><Button disabled={!choice} onClick={send}>Send</Button></div>
    </fieldset>}

    <div className="worry-plan-bar">
      <p>You can make your plan at any point.</p>
      <Button onClick={worry.makePlan}>Make my plan</Button>
    </div>
  </section>;
}
