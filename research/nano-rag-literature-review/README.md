# Gemini Nano RAG: evidence and techniques

Research checked **18 November 2026**, constrained by the owner's #BuildHybridAI 2026 entry. This review concerns Gemini Nano through Firebase AI Logic; other runtimes provide background evidence only. The [claim tracker](sources.csv) records accepted evidence and rejected or unresolved leads; [case studies](case-studies.md) separates deployments from prototypes. This is a literature review, not an independent reproduction or full submission audit.

**Finding:** Nano has measured benefits from supplied text evidence. The reviewed sources do not establish that retrieving similar lesion images improves Nano's interpretation of a target lesion. Retrieval can supply missing facts or demonstrations; it cannot be assumed to repair the model's perception of the target.

## Hackathon boundary

For the Chrome entry, the rules require **Gemini Nano 4 via Firebase AI Logic**, with App Check. Third-party libraries and data are permitted subject to usage rights. A standalone Prompt API or ML Kit implementation does not establish the required Firebase integration. [Official rules, §6](https://firebasehybridaihackathon.devpost.com/rules).

Firebase's Web interface supports single-turn text and inline JPEG/PNG input, structured output and a documented 9,216-token limit. On-device tools, URL context and multi-turn chat are unsupported. Consequently, application-side retrieval followed by a populated `generateContent()` prompt is technically compatible in principle; native Chrome session methods are not automatically Firebase features. [Firebase hybrid Web documentation](https://firebase.google.com/docs/ai-logic/hybrid/web/get-started).

| Researched approach | Relevance under this constraint |
|---|---|
| Evidence-first prompts and compact demonstrations | Transferable prompting concepts, with Nano 4 effectiveness unverified |
| Keyword/vector retrieval before generation | Supporting application logic; cannot replace the required inference integration |
| Direct Chrome/ML Kit case studies | Architecture evidence, not qualifying integration examples by themselves |
| Flamingo, alternative generators and custom LoRA | Background research, not replacements for the required Nano path |

The existing application routes photo inference through Firebase `ONLY_ON_DEVICE` and education through `ONLY_IN_CLOUD`; see the authoritative [project architecture](../../README.md#hybrid-ai-architecture). This code-level observation does not independently verify the installed Nano generation. Historical Nano 1/2 benchmarks and browser component IDs do not establish Nano 4 behavior or identity.

## What has actually been measured

Google's original Gemini report gives the following NaturalQuestions results. These are historical Nano 1/2 models, not a benchmark of today's Chrome component. The report does not supply a directly reusable Chrome retrieval configuration alongside this table. [Gemini report, Table 3, p. 9](https://storage.googleapis.com/deepmind-media/gemini/gemini_1_report.pdf#page=9).

| Model | Closed-book accuracy | Retrieved-context accuracy | Difference |
|---|---:|---:|---:|
| Nano 1 | 18.8% | 38.6% | +19.8 percentage points |
| Nano 2 | 24.8% | 46.5% | +21.7 percentage points |

**DoubleDipper** generates three QA demonstrations from the supplied passages, adding supporting paragraph IDs. Nano's mean rises from 41.6 to 56.5 with evidence identification, then 62.1 with demonstrations. This combines accuracy and token-F1 across seven columns, not one accuracy percentage. The main demonstrations use Gemma 2 2B. The paper does not pin a Chrome component/AICore build for Nano. [ACL Findings, December 2025, §4 and Tables 8–10](https://aclanthology.org/2025.findings-ijcnlp.42/).

**Interpretation:** this is evidence for helping Nano locate and use existing textual facts. DoubleDipper recycles the current context; it does not show that a vector database, externally retrieved visual examples, or medical-image comparison causes the improvement.

## Techniques and the evidence boundary

| Technique | Mechanism | What the evidence establishes |
|---|---|---|
| Retrieve text, then answer | Search an external corpus and place the matching passages beside the question | Historical Nano QA benefit; browser feasibility in the case studies |
| Identify evidence before answering | Return relevant passage IDs before the answer | Direct Nano improvement in DoubleDipper's baseline comparison |
| Generate demonstrations from the same context | Reuse short, answerable QA examples without duplicating the full document | Direct text-task benefit; limited benefit from adding more demonstrations |
| Keyword retrieval | Rank chunks by query terms | A documented Nano browser prototype; no need for embeddings to qualify as RAG |
| Semantic retrieval | Embed query and corpus, rank by similarity, retain source metadata | Current official components support it; component availability is not an end-to-end accuracy result |
| Retrieve visual demonstrations | Select similar images and append their labels/captions | Supported by other visual-language models; transfer to Nano remains unestablished |
| Chunk, summarize, merge | Compress documents that exceed the context budget | Nano-specific prototype evidence for long-document processing, not lesion recognition |
| Constrain output and reuse context | JSON schema, measured context budget, preprocessed context | API capabilities; valid formatting and faster preparation do not establish factual correctness |

The technique descriptions above synthesize the sources below and the linked case studies. They are not instructions to change Molecula.

**Visual example retrieval:** Flamingo's RICES selects examples using image-feature similarity, places nearer examples later in the prompt, and optionally ensembles six permutations using answer log-likelihoods. This is relevant precedent for reference selection and order sensitivity, but Flamingo is a different model trained for interleaved visual/text inputs. Its prose reports a 9.2% ImageNet gain while Table 7's 66.4→76.0 implies 9.6 points; this review therefore does not adopt that headline delta. [Flamingo, Appendix A.2 and Table 7](https://arxiv.org/html/2204.14198v2).

**Context compression:** CAG means *Chunked Augmented Generation* in this paper, not cache-augmented generation. The December 2024 preprint uses recursive compression around a historical 6,144-token window and reports 381 Wikipedia articles, compression, ROUGE and runtime measures. Counts disagree internally: the large category is 105 in §6.1 but approximately 65 in §7.4. It supplies no controlled downstream QA accuracy comparison. These limitations make it weaker evidence than the two Nano studies above. [CAG preprint](https://arxiv.org/abs/2412.18708).

## Adjacent components, not replacements for Firebase integration

**Chrome generation.** The current Prompt API documents multiple image inputs, including a two-image comparison example, plus `append()`, context measurement and structured output constraints. Thus multi-image input is a supported API pattern; accepting multiple images does not demonstrate reliable comparison. Web sampling uses `samplingMode`; extensions retain the legacy numeric parameters. Older tutorials using `window.ai.languageModel` need a version-aware reading. [Prompt API, updated 21 October 2026](https://developer.chrome.com/docs/ai/prompt-api).

**Android retrieval.** ML Kit's Embeddings API is a **preview requiring AICore Developer Preview enrollment**. Its documented model is separate from Nano: EmbeddingGemma 2 (`embedding_gemma_v2`), with text/image input and 768-dimensional output. The 256-token input budget includes 140 tokens per image; runtime modality checks remain necessary. Documentation pairs embeddings with AndroidX AppSearch and distinguishes retrieval queries from retrieval documents. [Embeddings guide](https://developers.google.com/ml-kit/genai/embedding/android). The release table dates `genai-embedding:1.0.0-alpha1` to **26 October 2026**. [ML Kit release notes](https://developers.google.com/ml-kit/release-notes).

**Portable retrieval.** MediaPipe Semantic Retriever combines embedding, storage and search for text, images and audio. Its browser example uses `@mediapipe/tasks-retrieval`, `MemoryVectorStore`, metadata filters and a result limit. It retrieves source material; generation is a separate step. [Semantic Retriever](https://developers.google.com/edge/mediapipe/solutions/retrieval/semantic_retriever). Universal Embedder documents modular EmbeddingGemma 2 bundles: 270M text, 440M text/vision, and 740M text/vision/audio parameters. These are embedding models, not replacement Nano generators. [Universal Embedder, updated 17 November 2026](https://developers.google.com/edge/mediapipe/solutions/retrieval/universal_embedder).

**Medical retrieval.** MedSigLIP is trained on medical image/text pairs including dermatology and supports semantic retrieval and classification. Its documentation describes 400M vision and 400M text encoders, 448×448 images and 64 text tokens. It does not establish a Nano-plus-MedSigLIP lesion-shape benefit. [MedSigLIP documentation](https://developers.google.com/health-ai-developer-foundations/medsiglip).

**Task tuning is a different mechanism.** Google's ML Kit task APIs use task-specific LoRA adaptation. Its image-description evaluation score rises from 86.9 to 92.3 versus the base model. That is a vendor task score, not a lesion accuracy benchmark, RAG result, or evidence that arbitrary custom LoRAs can be loaded into Chrome Nano. [ML Kit announcement, 20 May 2025](https://android-developers.googleblog.com/2025/05/on-device-gen-ai-apis-ml-kit-gemini-nano.html).

## Meaning for Molecula

There are three separate questions: whether the retriever selects useful evidence, whether Nano uses that evidence correctly, and whether Nano perceives the target image correctly. A higher similarity score answers none of the latter two questions by itself. Text grounding and visual demonstration retrieval place different demands on the generator.

The [completed local experiment](../nano-feature-retrieval-evaluation/README.md) remains the directly relevant evidence for this specific configuration: reviewed shape references reduced complete correct descriptions from 8/24 to 5/24, while unsupported claims rose from 5/24 to 10/24. It was a small development sample with informal, partially masked Codex review; the reserved holdout was not evaluated. The external literature neither invalidates that negative result nor proves that all future Nano visual-retrieval methods must fail.

My assessment is that **Nano text grounding is supported; Nano lesion-reference prompting remains unproven**. Under the hackathon constraint, the applicable research concerns context supplied through Firebase AI Logic. Additional embedding components are optional supporting technology, not a replacement inference path or an established remedy for the negative local result. Pixel screenshot search and address extraction remain background examples with different evidence requirements from geometric lesion description.

## Audit and limitations

The search covered Nano QA, Chrome RAG implementations, AICore/ML Kit retrieval, visual in-context learning, medical embeddings, and production cases. Search terms were recorded in [scope.md](scope.md) before synthesis. Primary sources support accepted claims; author-written prototype reports are labeled as such. An unsuccessful search for a controlled Nano lesion-RAG study is not proof that none exists.

External models and applications were not executed. Source code inspection establishes what the checked files contain, not that an application builds or works on current hardware. Model generation, runtime, task, metric and sample differences prevent combining these studies into one pooled effect estimate. Google also explicitly frames prompt evaluation by Nano model version. [Official evaluation guidance](https://developers.google.com/ml-kit/genai/prompt/android/evaluate-prompt).

The original PDFs are linked from [the third-party evidence notes](evidence/THIRD_PARTY.md), and their download hashes stay in the manifest. Downloaded HTML pages remain a local cache excluded from Git because the original page payloads contain provider-owned API identifiers. Their source URLs and exact hashes remain in [the download manifest](evidence/download-manifest.json); a clean checkout can retrieve them from those URLs. Table 3 and Tables 8–9 were rendered and visually checked; [evidence metadata](evidence/rendered-pages.json) records their source and page numbers. The [claim tracker](sources.csv) includes uncertain and excluded leads so they are not mistaken for verified findings later.
