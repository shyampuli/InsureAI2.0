# PPT-ready latency and multilingual quality summary

## Slide 1 - Latency Optimization – Approach

**Problem**

- Original pipeline spent significant time on Nemotron reasoning, repeated connections and extra SQLite lookups.
- The optimized baseline still produced mixed-script insurance answers, copied English status labels and occasionally misstated monetary values.

**Previous flow**

User → optional STT → JWT and safety → multilingual intent → targeted SQLite → direct Nemotron → basic language check → optional TTS

**Refined flow**

User → optional STT → JWT and safety → deterministic intent → targeted SQLite → localized factual reference → ONE Nemotron call → language and factual checks → final short answer → optional TTS

**Main improvements**

- Native insurance vocabulary, localized dates and exact identifiers/amounts in five languages.
- Compact reference and additional facts with a 384-token generation ceiling.
- Local reference fallback for malformed responses; no second LLM call.
- Thread-pool execution, pooled HTTP connections, duplicate voice/query protection and streamed binary MP3 playback.
- Langfuse stage timing and existing security checks maintained.

## Slide 2 - Latency Optimization – Results

| Observed live benchmark | Before refinement | After refinement |
|---|---:|---:|
| Median of 20 text scenarios | 1.78 s | 1.23 s |
| Telugu claim status | 2.08 s | 1.22 s |
| Telugu coverage | 1.98 s | 0.98 s |
| Telugu voice premium (historical refinement) | 3.73 s | 4.78 s |
| Voice turn until first audio (paired streaming benchmark) | 3.81 s | **1.64 s** |
| Voice turn until complete audio (paired streaming benchmark) | 3.81 s | **2.88 s** |

**Quality and performance**

- 20 live language/intent scenarios completed with one model call each.
- 18 final text answers matched the model output; two Telugu answers used the local reference wording.
- 31.1% lower median across the text scenarios. Nine individual samples were faster.
- Streaming reduced the paired median time to first audio by **57.0%** and complete delivery by **24.5%**. The complete-turn median is below both the earlier 3.73 s baseline and the 4.78 s refinement observation.
- Browser playback started in 0.22–0.34 s for English, Hindi, Telugu and Tamil in the observed streaming samples. French retains local browser speech.
- Remaining bottleneck: external Nemotron inference, STT variability and the remaining streamed synthesis.

**Security and testing**

JWT, customer isolation, prompt shield, content safety, parameterized queries, output validation and security events retained.

**455 passed, 1 skipped**; frontend build succeeded. Includes the multilingual intent matrix, policy-activity voice regressions and authenticated binary audio streaming tests.

*Measurement note: the historical text and voice figures use individual live samples; the paired streaming voice figures are medians of three runs per mode using the same Telugu recording. Login, recording and playback duration excluded. Browser playing-event measurements are individual samples. Provider latency varies.*
