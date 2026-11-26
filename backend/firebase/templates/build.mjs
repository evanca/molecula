// Builds the worry conversation's Firebase AI Logic server prompt templates (#36) from
// website/src/domain/worry-instruction.json, so the server, not the browser, holds the
// instruction, model, output limit, URL tool and the reference pages a message may name.
// Run `node backend/firebase/templates/build.mjs` after changing the instruction, then deploy.mjs.
import { readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const instruction = JSON.parse(readFileSync(new URL('../../../website/src/domain/worry-instruction.json', import.meta.url), 'utf8'));

/** A changed instruction needs a new version number, so a deployed build keeps the template it was tested with. */
export const templateId = kind => `molecula-worry-${kind}-v${Number.parseInt(instruction.version, 10)}`;

// Matches worry.ts: the menu of choices the model may suggest.
const replyInstruction = () => instruction.systemInstruction.replace('{{CHOICES}}',
  Object.entries(instruction.choices).map(([id, choice]) => id + ': ' + choice.label).join('\n'));

const escapeRegExp = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// The groups repeat once per URL or punctuation mark, never once per character: the server
// answered a per-character pattern on a 3,000-character message with a 500. No text may hold "<",
// so none can carry a Dotprompt role or media marker.
/**
 * The person's side is built from fixed sentences, so it may name only the reference pages: a slash,
 * or a colon or full stop that isn't followed by a space, quote or the end, would start another address.
 */
export const askedPattern = '^[^/<:.]*(?:(?:[:.][ \\n"\')]|'
  + Object.values(instruction.sources).map(source => escapeRegExp(source.url)).join('|') + ')[^/<:.]*)*[:.]?$';
/** The model's earlier replies, as JSON: a colon may start no scheme. The app escapes replies to fit (cloud-worry.ts). */
export const repliedPattern = '^[^:<]*(?::[ "\\[{0-9\\n][^:<]*)*:?$';
/** Above the longest message (about 1,150 characters) and checked reply (160 words) the app sends; see worry-templates.test.ts. */
export const maxLength = 2000;

const text = pattern => ({ type: 'string', maxLength, pattern });
function inputSchema(maxTurns) {
  return {
    type: 'object',
    additionalProperties: false,
    required: ['message'],
    properties: {
      message: text(askedPattern),
      turns: {
        type: 'array',
        maxItems: maxTurns,
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['asked', 'replied'],
          properties: { asked: text(askedPattern), replied: text(repliedPattern) },
        },
      },
    },
  };
}

function prompt(frontmatter, system) {
  if (/{{|}}/.test(system)) throw new Error('The instruction may not contain Handlebars braces.');
  const yaml = Object.entries(frontmatter).map(([key, value]) => key + ': ' + JSON.stringify(value)).join('\n');
  // Triple braces: messages and replies are JSON and plain text, never HTML to escape.
  return `---\n${yaml}\n---\n{{role "system"}}\n${system}\n{{#each turns}}\n{{role "user"}}\n{{{asked}}}\n{{role "model"}}\n{{{replied}}}\n{{/each}}\n{{role "user"}}\n{{{message}}}\n`;
}

/** Each reply request carries the earlier turns; the 4-reply limit allows 3 of them, and the plan 4. */
export function templates() {
  const { responseMimeType: _reply, ...replyConfig } = instruction.generationConfig;
  const { responseMimeType: _plan, responseSchema, ...planConfig } = instruction.plan.generationConfig;
  return {
    reply: {
      id: templateId('reply'),
      source: prompt({
        model: instruction.model, config: replyConfig, output: { format: 'json' },
        input: { schema: inputSchema(instruction.replyLimit - 1) }, tools: ['urlContext'],
      }, replyInstruction()),
    },
    plan: {
      id: templateId('plan'),
      source: prompt({
        model: instruction.model, config: planConfig, output: { format: 'json', schema: responseSchema },
        input: { schema: inputSchema(instruction.replyLimit) },
      }, instruction.plan.systemInstruction),
    },
  };
}

// Only the current version's files are kept: git holds the earlier ones, and their deployed templates stay on the server.
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const current = Object.values(templates());
  for (const file of readdirSync(new URL('.', import.meta.url))) {
    if (file.endsWith('.prompt') && !current.some(({ id }) => file === id + '.prompt')) rmSync(new URL(file, import.meta.url));
  }
  for (const { id, source } of current) {
    writeFileSync(new URL(id + '.prompt', import.meta.url), source);
    console.log('Wrote ' + id + '.prompt');
  }
}
