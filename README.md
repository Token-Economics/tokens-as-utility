# Tokens as a Utility

Working paper from [Token Economics](https://github.com/Token-Economics).

**Paper:** [tokens-as-utility.pdf](tokens-as-utility.pdf) · [arxiv.zip](arxiv.zip) · ACM `manuscript` `nonacm` · November 2026

```bash
make paper   # PDF
make arxiv   # arxiv.zip (also rebuilds the PDF)
```

**Authors:** Parag Paul (RigAi / Token Economics), Saurabh Sarkar (Chicory AI / Token Economics)

## Claim in one line

Open-weight inference already looks like a multi-seller market in a non-homogeneous unit (the 1990s fiber pattern, not 1935 electricity): on a public OpenRouter snapshot, the median high-to-low blended list-price ratio for the same open-weight model is about 2.2× across 69 models with three or more paid endpoints. Railroads, Bell, and power were built privately first; commissions wrote tariffs only after a countable unit existed. A token is not yet that unit.

## What we measured

Public OpenRouter catalog plus per-provider endpoints, pulled 27 November 2026, 22:59 UTC. Blended price is three parts input to one part output, in dollars per million tokens. Free endpoints dropped.

| Cut | N | Median spread | Notes |
| --- | ---: | ---: | --- |
| Open-weight, ≥3 paid endpoints | 69 | 2.2× | 41 ≥ 2×, 17 ≥ 5×, 3 ≥ 10× |
| Drop speed-tier tags | 69 | 2.2× | `fast` / `ultra` / `nitro` / `turbo` |
| fp8 only, no speed tag | 35 | 2.2× | Same median, smaller sample |
| DeepSeek V4.1 Flash 1017, raw | 57 | 47.7× | Cheap fp4 vs ultrafast tags |
| Same model, fp8, no speed tag | 22 | 4.7× | Tail shrinks; still not one price |
| Llama 3.3 70B Instruct input | 7 | $0.10–$0.72 / M | DeepInfra vs Amazon Bedrock |

This is raw list-price dispersion, not a markup, not a search-friction estimate, and not transacted prices. Endpoints differ in quantization, context, and advertised speed. OpenRouter skews toward developers.

## Repo layout

| Path | Role |
| --- | --- |
| [`paper.tex`](paper.tex) | ACM working-paper source |
| [`tokens-as-utility.pdf`](tokens-as-utility.pdf) | Compiled PDF (after `make paper`) |
| [`references.bib`](references.bib) | Bibliography |
| [`experiments/snapshot.py`](experiments/snapshot.py) | Pull `/api/v1/models` and per-model `/endpoints` |
| [`experiments/analyze.py`](experiments/analyze.py) | Spreads, robustness cuts, `generated/` macros |
| [`data/`](data/) | Snapshot JSON/CSV (committed) |
| [`generated/stats.tex`](generated/stats.tex) | Numbers inserted into the paper |

## Reproduce

```bash
python3 experiments/snapshot.py   # re-pull OpenRouter (optional; committed snapshot is enough)
python3 experiments/analyze.py
make paper                        # latexmk or pdflatex + bibtex
```

No third-party Python packages. The snapshot will change; that is part of the result.

## Nine follow-on papers

The draft is a literature map plus one measurement. The writing-sample candidates are:

1. **Same model, many sellers** — dispersion decomposition and Bresnahan–Reiss entry (best first empirical paper; this snapshot is table 1).
2. **The language tax** — tokenizer incidence across FLORES-200 (fastest to finish).
3. **Cost-of-service for inference** — engineering marginal cost of a token, then markups (uses a query-optimizer cost-model background).
4. **Metering the unobservable** — moral hazard when the seller reports hidden reasoning tokens (strongest theory; ACM EC).
5. Batch discounts as Boiteux–Steiner peak-load pricing.
6. Rate-of-return regulation under 10× annual cost decline.
7. Basis risk between GPU-hour futures and token bills.
8. Switching costs in LLM APIs (needs usage, not just list prices).
9. Universal basic compute versus cash.

## Related

- [Bergemann, Bonatti, Smolin (EC 2025)](https://arxiv.org/abs/2502.07736): token pricing theory.
- [Demirer, Fradkin, Tadelis, Peng (NBER w34608)](https://www.nber.org/papers/w34608): LLM market empirics.
- [Korinek and Vipra (Economic Policy 2025)](https://doi.org/10.1093/epolic/eiae057): concentration and market structure.

Questions: [parag@rigai.co](mailto:parag@rigai.co), [sarkar@chicory.ai](mailto:sarkar@chicory.ai)
