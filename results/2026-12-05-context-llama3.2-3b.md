# Context benchmark: llama3.2 3B on Ollama (Dec 5, 2026)

The first run of the v0.2 context benchmark. One small model, 15 questions, so this shows the method and two real failure modes, not a ranking.

## Setup
| Item | Value |
|---|---|
| Model | `ollama/llama3.2` (Llama 3.2 3B Instruct, Q4_K_M, Ollama model id `a80c4f17acd5`) |
| Runtime | Ollama 0.40.21, 4 CPU cloud container, no GPU |
| Data | fictional 100-section staff handbook, 6,615 tokens in full; 15 questions, 5 each with the answer near the start, middle and end |
| Settings | temperature 0, seed 7, max tokens 64, one request at a time |
| Cost | $0 (local model) |

Reproduce, one run per strategy:
```bash
.venv/bin/inspect eval evalharness/context_benchmark.py --model ollama/llama3.2 --temperature 0 --seed 7 --max-tokens 64 --max-connections 1 -T strategy=retrieve -T k=5
.venv/bin/python -m evalharness.compare logs/*.eval --by position
```
The last row below needs the Ollama server started with `OLLAMA_CONTEXT_LENGTH=16384`.

## Results
| Strategy | Context window | Accuracy | Start | Middle | End | Input tokens per question | Seconds per question |
|---|---|---|---|---|---|---|---|
| none | default 4,096 | 0% | 0% | 0% | 0% | 83 | 0.9 |
| recent (last 20 sections) | default 4,096 | 27% | 0% | 0% | 67% | 1,380 | 2.2 |
| full handbook | default 4,096 | 33% | 0% | 0% | 83% | 2,050 (cut from 6,613) | 12.8 |
| full handbook | 16,384 | 73% | 100% | 40% | 83% | 6,613 | 11.1 |
| **retrieve (top 5 sections)** | default 4,096 | **100%** | 100% | 100% | 100% | **407** | **3.7** |

## What it shows

**1. Ollama silently cut the prompt.** With the default settings the full handbook (6,615 tokens) went in, and Ollama kept 2,050 tokens: it logged `truncating input prompt limit=2050 prompt=6615 keep=4` as a warning on the server, and nothing reached the client. The cut kept only the end of the prompt, so the instruction at the top ("answer using only the handbook... reply with the answer only") was gone too. The model then answered confidently about the wrong site:

> "The question is actually asking about the forklift charging form number at the Dunmore site, not the Ashford site."

It "corrected" the question to fit the part of the handbook it could still see. A team testing an app this way would see wrong answers, not an error. The harness caught it only because the questions are spread across the document and scored by position.

**2. With the whole handbook visible, the middle still got lost.** With a 16k window nothing was cut. Start questions were 5 of 5 and end questions 4 of 5, but middle questions only 2 of 5. This matches the pattern Liu et al. named in "Lost in the Middle: How Language Models Use Long Contexts" (2023), here on a small model and a small sample.

**3. Retrieval was the most accurate, and far cheaper than the full handbook.** The top 5 sections by plain TF-IDF held the answer for all 15 questions, and the model got all 15 right with 16 times fewer input tokens than the full handbook. Easy retrieval is part of that: the questions name the topic and site in the same words the handbook uses. Paraphrased questions would test retrieval much harder (NEXT.md).

**4. A recency window is only as good as what it kept.** Keeping the last 20 sections answered only questions about those sections, which is the expected result for a chat that drops old turns, and a reminder that "the model forgot" is often "the app dropped it".

## Measurement notes
- Ollama reports reused prompt tokens as cached reads, not as input. The first version of the token count missed them (a "recent" question showed 18 input tokens instead of 1,378). `evalharness.cost` now adds cached reads into the input token total, with a test.
- Seconds per question include one slow cold start per run while Ollama reads the shared prefix for the first time (123 seconds for the first full-handbook question, about 3 seconds for each one after). Means hide that; paid APIs with prompt caching behave differently again.
- 15 questions, so each one is about 7 points of accuracy. The middle result of 2 of 5 is suggestive, not proof.
