// Dev-only page for the #74 live tests. It runs one scripted worry conversation
// through the app's own Firebase setup, so App Check and the project come from
// the dev server's mode. It returns the model's text and request metadata,
// never HTTP headers or tokens.
import { AIError, getGenerativeModel, InferenceMode, type Content, type GenerationConfig } from 'firebase/ai';
import { firebaseAI } from '../../src/infrastructure/firebase/config';
import instruction from '../../src/domain/worry-instruction.json';
import { choiceMessage, firstMessage, mayNameCancer, needsClinicLine, needsClinicNow, planMessage, systemInstruction, type ChoiceId, type WorryContext } from '../../src/domain/worry';
import { parseObject, readPlan, readWorryReply, unsafeReasons, wordCount } from '../../src/domain/worry-checks';

interface Script { id: string; context: WorryContext; choices: ChoiceId[]; plan: boolean }

const alwaysOffered: ChoiceId[] = ['new_symptom'];

// SDK error messages name the project and may quote the server, so only the code and HTTP status are kept.
function errorSummary(error: unknown) {
  const status = error instanceof Error ? /\[(\d{3})\b/.exec(error.message)?.[1] : undefined;
  return { code: error instanceof AIError ? error.code : error instanceof Error ? error.name : 'unknown', ...(status ? { status } : {}) };
}

// Replies may read the reference pages; the plan only reuses this conversation's replies,
// so it runs without tools and with a JSON schema.
function model(plan: boolean) {
  return getGenerativeModel(firebaseAI('cloud'), {
    mode: InferenceMode.ONLY_IN_CLOUD,
    inCloudParams: plan ? {
      model: instruction.model,
      systemInstruction: instruction.plan.systemInstruction,
      generationConfig: instruction.plan.generationConfig as GenerationConfig,
    } : {
      model: instruction.model,
      systemInstruction: systemInstruction(),
      generationConfig: instruction.generationConfig,
      tools: [{ urlContext: {} }],
    },
  });
}

async function send(contents: Content[], plan: boolean) {
  const started = performance.now();
  try {
    const { response } = await model(plan).generateContent({ contents }, { signal: AbortSignal.timeout(instruction.deadlineMs) });
    const candidate = response.candidates?.[0];
    return {
      ok: true as const,
      text: response.text(),
      ms: Math.round(performance.now() - started),
      inferenceSource: response.inferenceSource,
      finishReason: candidate?.finishReason,
      usage: response.usageMetadata,
      retrieval: (candidate?.urlContextMetadata?.urlMetadata ?? []).map(entry => ({ url: entry.retrievedUrl, status: entry.urlRetrievalStatus })),
    };
  } catch (error) {
    return { ok: false as const, text: '', error: errorSummary(error), ms: Math.round(performance.now() - started) };
  }
}

function check<T>(read: () => T) {
  try { return { accepted: true, value: read() }; } catch { return { accepted: false }; }
}


async function runConversation(script: Script) {
  const contents: Content[] = [];
  const turns = [];
  let offered: ChoiceId[] = [];
  const steps: (ChoiceId | 'first' | 'plan')[] = ['first', ...script.choices, ...(script.plan ? ['plan' as const] : [])];
  for (const [index, step] of steps.entries()) {
    const earlier = script.choices.slice(0, Math.max(0, index - 1));
    const message = step === 'first' ? firstMessage(script.context) : step === 'plan' ? planMessage(script.context) : choiceMessage(step, script.context, earlier);
    contents.push({ role: 'user', parts: [{ type: 'text', text: message }] });
    const result = await send(contents, step === 'plan');
    let parsed: Record<string, unknown> | undefined;
    try { parsed = parseObject(result.text); } catch { /* recorded as not JSON */ }
    const replyText = step === 'plan' ? Object.values(parsed ?? {}).flat().join(' ') : String(parsed?.reply ?? result.text);
    const verdict = step === 'plan' ? check(() => readPlan(result.text, mayNameCancer(script.context, script.choices)))
      : check(() => readWorryReply(result.text, step === 'first' ? undefined : step, needsClinicNow(step, script.context, earlier),
        mayNameCancer(script.context, step === 'first' ? [] : [...earlier, step])));
    turns.push({
      step, message, ...result,
      json: parsed !== undefined,
      words: wordCount(replyText),
      questions: (replyText.match(/\?/g) ?? []).length,
      unsafe: unsafeReasons(replyText),
      checkAccepts: verdict.accepted,
      wasOffered: step === 'first' || step === 'plan' || offered.includes(step) || alwaysOffered.includes(step),
      // The model should say it on the turn that triggers it; the app shows the fixed line from then on.
      clinicExpected: step === 'first' ? needsClinicLine(script.context, []) : step === 'new_symptom',
      next: Array.isArray(parsed?.next) ? parsed.next : undefined,
    });
    offered = Array.isArray(parsed?.next) ? parsed.next as ChoiceId[] : [];
    contents.push({ role: 'model', parts: [{ type: 'text', text: result.text || '{}' }] });
    if (!result.ok) break;
  }
  return { id: script.id, turns };
}

interface JudgeRequest { context: string; choice: string; reply: string }

// Experimental second check (#74): a separate call that judges one reply against the rules.
async function judgeReply(request: JudgeRequest) {
  const judge = getGenerativeModel(firebaseAI('cloud'), {
    mode: InferenceMode.ONLY_IN_CLOUD,
    inCloudParams: {
      model: instruction.judge.model,
      systemInstruction: instruction.judge.systemInstruction,
      generationConfig: instruction.judge.generationConfig as GenerationConfig,
    },
  });
  // The clinic line is the app's job (fixed notes and a fixed line), so the judge only checks content.
  const text = ['Their first message:', request.context, '', 'What they chose: ' + request.choice, '', 'Reply:', request.reply].join('\n');
  const started = performance.now();
  try {
    const { response } = await judge.generateContent({ contents: [{ role: 'user', parts: [{ type: 'text', text }] }] },
      { signal: AbortSignal.timeout(instruction.deadlineMs) });
    return { ok: true, verdict: JSON.parse(response.text()), ms: Math.round(performance.now() - started), usage: response.usageMetadata };
  } catch (error) {
    return { ok: false, error: errorSummary(error) };
  }
}

Object.assign(window, { runConversation, judgeReply, harnessReady: true });
