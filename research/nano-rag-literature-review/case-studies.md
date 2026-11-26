# Nano RAG case studies and source audit

Checked 18 November 2026. These cases complement the quantitative evidence in the [main review](README.md), whose [hackathon boundary](README.md#hackathon-boundary) governs applicability. They do not establish a qualifying Firebase AI Logic integration by themselves. “Documented prototype” means the implementer's account or inspected code, not independent execution in this research task.

| Case | Technique and use | Evidence strength and limits |
|---|---|---|
| Pixel Screenshots | Summarize screenshots and search saved information | Shipped product account; no controlled RAG accuracy result or public retriever specification |
| Kakao Mobility | Few-shot address extraction; separate parking-image evaluation | Production business results for addresses; parking feature unlaunched at publication; not a retrieved-reference case |
| ChromeRAG | Browser page chunks, keyword retrieval, Nano synthesis with source labels | Author-documented prototype and repository; no accuracy benchmark |
| PGlite + Nano | Local pgvector search feeding Chrome Nano | Author-documented browser demo on synthetic facts; no controlled evaluation |
| Hybrid query router | Nano decides local versus backend handling | Author implementation; cloud path means the full system is not wholly on-device |
| offline-rag-android | Cosine search over manually assigned vectors, AICore generation wrapper | Inspected scaffolding; no learned text embedding pipeline in the checked retrieval file |

**Pixel Screenshots.** Google's December 2024 account describes searchable screenshot information, AI summaries and organization. A separate August 2025 Tensor G5 article explicitly connects Nano with Screenshots. The sources establish user-facing functionality, not a disclosed vector architecture or lesion-image comparison capability. [Screenshots product account](https://blog.google/products-and-platforms/devices/pixel/google-pixel-screenshots-tips/), [Nano attribution](https://blog.google/products-and-platforms/devices/pixel/tensor-g5-pixel-10/).

**Kakao Mobility, 30 October 2025.** Address extraction used roughly 200 evaluation examples, iterative prompting and few-shot examples, with a Gemini Flash fallback. Reported business outcomes were 24% shorter order completion and 45% higher conversion for new users, 6% for existing users. A separate parking-photo task used over 200 labeled images, but the article explicitly says that feature had not launched. It names accuracy/precision/recall/F1 without publishing values. None of these figures establishes retrieved-image accuracy. [Official case study](https://developer.android.com/blog/posts/kakao-mobility-uses-gemini-nano-on-device-to-reduce-costs-and-boost-call-conversion-by-45).

**ChromeRAG, May 2026.** The author describes storing page chunks in `chrome.storage.local`, returning eight keyword-ranked chunks and asking Nano for source-labeled answers. This demonstrates the architecture of RAG without a separate embedding model. The author calls it a prototype; prompting for citations is not evidence that every citation is correct. [Implementer's field note](https://navitecai.com/perspectives/retrieval-without-infrastructure), [repository](https://github.com/JustinNarracott/chromerag).

**PGlite + Gemini Nano, 22 January 2025.** The Japanese implementation report uses browser-side PostgreSQL/WASM with pgvector and Chrome 132 on an M3 MacBook. Its example corpus contains invented planets, which helps distinguish supplied facts from prior model knowledge. It includes code and an output screenshot but no comparative scoring. This is browser-local database use, not necessarily a remote PostgreSQL service. The historical API syntax is not current implementation guidance. [Implementer's report](https://dev.classmethod.jp/articles/local-llm-gemini-nano/).

**Hybrid query router, 12 November 2025.** The author implements Nano-based routing with structured categories and a FastAPI RAG backend for escalated queries. It illustrates using a small model as one stage in a larger system; the article does not establish end-to-end local processing or a controlled Nano accuracy gain. [Implementation account](https://ajv009.com/blog/0017-chrome-ai-prompt-api/).

**offline-rag-android, inspected snapshot.** `KotlinRag.kt` contains four documents with manually created three-dimensional vectors and cosine top-k retrieval. `LLM.kt` calls the AICore generation API, so the generation path should not be dismissed as hardcoded merely because a stale comment says “simulated.” Conversely, this code does not demonstrate learned semantic embeddings or arbitrary document ingestion. Downloaded files and SHA256 hashes preserve the checked snapshot; compilation and device compatibility were not tested. [Repository](https://github.com/nicolas-raoul/offline-rag-android), [retrieval source](https://github.com/nicolas-raoul/offline-rag-android/blob/main/app/src/main/java/io/github/nicolasraoul/android_offline_rag/KotlinRag.kt).

## Claims excluded from the Nano evidence

| Candidate | Reason for exclusion or qualification |
|---|---|
| PYXON's “100% accuracy” RAG claim | Its named tested models are Gemma, DeepSeek, Qwen and Llama, not Gemini Nano. The full paper is not linked, so the evaluation protocol cannot be checked. Nano appears in introductory framing only. [Author summary](https://www.pyxon.ai/blogs/rag-edge-weak-llm-benchmark). |
| `omaru12345/nano-rag` | The inspected root exposes documentation and planning files; the advertised Rust/Kotlin implementation was not established. README performance targets are not measured results. The project name alone does not establish a Gemini Nano integration. [Repository](https://github.com/omaru12345/nano-rag). |
| MedExplainer search results | The named model is “Gemini Nano Banana.” This is not evidence about the on-device Nano runtime; no result from it is included. [Publisher page](https://link.springer.com/article/10.1007/s44443-026-00507-x). |
| Old AI Edge RAG guide | The previously linked `ai.google.dev/edge/mediapipe/solutions/genai/rag` endpoint returned 404 during research. Current retrieval components are described in the main review; no silent equivalence between downloadable Gemma and managed Nano is assumed. |
| Japanese WII 2025 comparison | Discovered but not fully inspected; excluded from accepted claims. [Proceedings PDF](https://www.jstage.jst.go.jp/article/wii/21/0/21_54/_pdf/-char/en). |

There is enough evidence to distinguish useful techniques and real applications from unsupported performance claims. There is not enough to assign a general Nano RAG accuracy, a medical-image accuracy, or an expected gain for Molecula.
