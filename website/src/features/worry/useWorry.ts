// State for the worry-guided flow (#70): choices, consent, the conversation, the plan and the end.
import { useEffect, useRef, useState } from 'react';
import { askPlan, askWorry, cloudPartStale, planFor, type CloudPlan, type CloudWorry } from '../../application/worry';
import { AppError, type AppErrorCode } from '../../domain/errors';
import { shareableReport, type PersonalPlan } from '../../domain/personal-notes';
import type { CheckReport } from '../../domain/report';
import type { Appointment, Concern, WorryContext, WorryLevel } from '../../domain/worry';
import { addTurn, startConversation, type Conversation, type Step } from '../../domain/worry-conversation';

export type Phase = 'choose' | 'talk' | 'plan' | 'closing';
export interface Draft { concern?: Concern; worry: WorryLevel; appointment?: Appointment }
export type Failure = Extract<AppErrorCode, 'cloud-offline' | 'cloud-timeout' | 'cloud-unavailable' | 'invalid-output'>;

const failureOf = (error: unknown): Failure => {
  const code = error instanceof AppError ? error.code : 'cloud-unavailable';
  return code === 'cloud-offline' || code === 'cloud-timeout' || code === 'invalid-output' ? code : 'cloud-unavailable';
};

/** The person's three choices and their check answers, reduced to what Molecula's fixed sentences need. */
export function contextFrom(draft: Draft, report?: CheckReport | null, sample?: boolean): WorryContext | null {
  if (!draft.concern || !draft.appointment) return null;
  return { concern: draft.concern, worry: draft.worry, appointment: draft.appointment, ...(report ? { report: shareableReport(report) } : {}), ...(sample ? { sample } : {}) };
}

/**
 * Talk it through first clears the photo from the page (clearPhoto). The first request waits until photoCleared is true,
 * so App Check's reCAPTCHA script, loaded with the first cloud request, never shares a page with the photo.
 */
export function useWorry(cloud: CloudWorry, report: CheckReport | null | undefined, options: { sample?: boolean; clearPhoto?: () => void; photoCleared?: boolean } = {}) {
  const [phase, setPhase] = useState<Phase>('choose');
  const [draft, setDraft] = useState<Draft>({ worry: 3 });
  const [conversation, setConversation] = useState<Conversation | null>(null);
  // Talk it through was pressed; the first request goes once the photo is gone.
  const [connecting, setConnecting] = useState(false);
  const [pending, setPending] = useState<Step | null>(null);
  const [sending, setSending] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  // The checked cloud part; the plan around it is rebuilt from the current answers on every render (`planFor`).
  const [cloudPlan, setCloudPlan] = useState<CloudPlan | null>(null);
  const [planFailed, setPlanFailed] = useState(false);
  // Ignores answers that arrive after the person moved on or cleared the check.
  const generation = useRef(0);
  const inFlight = useRef<AbortController | null>(null);
  /** The person moved on: a later answer is ignored, and a request still waiting or retrying stops (#79). */
  function moveOn() {
    generation.current++;
    inFlight.current?.abort();
    inFlight.current = null;
  }
  /** Starts a request that `moveOn` can stop; returns its generation and cancel signal. */
  function start() {
    moveOn();
    inFlight.current = new AbortController();
    return { id: generation.current, cancel: inFlight.current.signal };
  }

  async function ask(current: Conversation, step: Step) {
    const { id, cancel } = start();
    setPending(step); setSending(true); setFailure(null);
    try {
      const turn = await askWorry(cloud, current, step, cancel);
      if (id !== generation.current) return;
      setConversation(addTurn(current, turn)); setPending(null);
    } catch (error) {
      if (id === generation.current) setFailure(failureOf(error));
    } finally {
      if (id === generation.current) setSending(false);
    }
  }

  async function makePlan(current: Conversation) {
    const { id, cancel } = start();
    setPhase('plan'); setCloudPlan(null); setPlanFailed(false); setSending(true); setPending(null); setFailure(null);
    try {
      const result = await askPlan(cloud, current, report, cancel);
      if (id === generation.current) setCloudPlan(result);
    } catch {
      if (id === generation.current) setPlanFailed(true);
    } finally {
      if (id === generation.current) setSending(false);
    }
  }

  const photoCleared = options.clearPhoto ? Boolean(options.photoCleared) : true;
  useEffect(() => {
    if (!connecting || !photoCleared || !conversation) return;
    setConnecting(false); void ask(conversation, 'first');
  }, [connecting, photoCleared]);

  const sample = Boolean(options.sample);
  const context = contextFrom(draft, report, sample);
  // Without a cloud part, a failed plan request still leaves the person's own plan.
  const plan: PersonalPlan | null = conversation && (cloudPlan || planFailed) ? planFor(conversation, report, cloudPlan) : null;
  // Cloud AI's part was written before the person reported a change, so it no longer shows (`cloudPartStale`).
  const planStale = conversation ? cloudPartStale(conversation, report, cloudPlan) : false;
  return {
    sample, phase, draft, context, report, conversation,
    /** The photo is still on the page, so Talk it through will clear it. */
    photoPresent: Boolean(options.clearPhoto) && !options.photoCleared, pending, sending, failure, plan, planFailed, planStale,
    update: (change: Partial<Draft>) => setDraft(value => ({ ...value, ...change })),
    /** The person pressed Talk it through: the photo is cleared, then the first request goes while Talk it through loads. */
    send: () => {
      if (!context) return;
      moveOn();
      setConversation(startConversation(context)); setPhase('talk');
      setPending('first'); setSending(true); setFailure(null);
      options.clearPhoto?.(); setConnecting(true);
    },
    choose: (step: Step) => { if (conversation && !sending) void ask(conversation, step); },
    retry: () => { if (conversation && pending) void ask(conversation, pending); },
    stopWaiting: () => { moveOn(); setConnecting(false); setSending(false); setFailure('cloud-timeout'); },
    makePlan: () => { if (conversation) void makePlan(conversation); },
    retryPlan: () => { if (conversation) void makePlan(conversation); },
    toTalk: () => { moveOn(); setConnecting(false); setSending(false); setPhase('talk'); },
    /** Back to the choices; a new Send starts a new conversation. */
    toChoose: () => { moveOn(); setConnecting(false); setSending(false); setPhase('choose'); },
    finish: () => setPhase('closing'),
    backToPlan: () => setPhase('plan'),
    /** Clear my photo: forgets the choices, the conversation and the plan. */
    reset: () => {
      moveOn();
      setPhase('choose'); setDraft({ worry: 3 }); setConversation(null); setConnecting(false);
      setPending(null); setSending(false); setFailure(null); setCloudPlan(null); setPlanFailed(false);
    },
  };
}
export type Worry = ReturnType<typeof useWorry>;
