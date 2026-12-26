# Evaluation notes

## Reproduce the comparison

The [36 authored cases](scenarios.csv) contain 12 examples for each routing action. The [comparison](comparison/) uses generated fictional history, fixed timestamps and the same input cases for all four policies. Only input fields enter the router. The scorer verifies a one-to-one match before computing metrics.

```sh
# No key needed
python code/evaluation/main.py --synthetic-context
python code/evaluation/retrieval_benchmark.py

# Requires a Groq key and spends quota on the generated cases
python code/evaluation/main.py --mode all --synthetic-context
```

Results go to `benchmarks/runs/`. Use `--mode llm`, `--mode retrieval` or `--mode hybrid` to isolate one experiment. Without `--synthetic-context` the evaluation uses the project dataset's recipient context and historical evidence. Only the [offline baseline](baseline/) used that context in the recorded results.

The labels were authored for this project. The policy was refined after inspecting failures, including a missed evacuation alert. No independent annotator or blind test set was available. The challenge's 30 example rows are excluded. The historical 110-row submission has no public ground truth.

## What the comparison measures

- **Offline** combines priority rules, prior interactions and a deterministic policy.
- **LLM** receives the same extracted signals but no retrieved text or rule overrides.
- **Retrieval** adds up to three earlier matches.
- **Hybrid** uses priority rules first and sends unresolved cases to retrieval and the LLM.

The live runs used GPT-OSS 120B with GPT-OSS 20B as a fallback. Provider rate limits triggered retries. Each results file records the actual source counts, SDK calls, token totals, elapsed time and confusion matrix. SDK calls exclude internal transport retries. Rate limits and model mix differ, so the timings do not establish relative production speed. Per-row latency includes its batch call but excludes time waiting for earlier batches. Cost estimates assume USD 0.15/0.60 and 0.075/0.30 per million input/output tokens respectively and exclude media and failed requests. They are illustrative, not invoices.

The hybrid policy handled 18 cases locally and sent 18 for model inference. Its three action errors were a promotional offer, an account summary and a greeting. Offline errors were a school bus departure notice and a speculative crypto pitch. The critical-error counter specifically checks a true notify becoming mute or a scam/spam becoming notify. Digest errors are counted in the full confusion matrix.

## Retrieval experiment

[Sixteen group queries](retrieval.csv) each include an expected topic and at least one distractor. The score counts the top result only, with a minimum 0.08 similarity. TF-IDF matched 14/16, 48-dimensional latent semantic analysis matched 14/16 and an equal-weight blend matched 15/16. The blend gained one hit on a tiny topic-matching exercise. The default path keeps per-conversation TF-IDF for simplicity and isolates the cross-conversation latent index in this offline experiment.

## Next evaluation

Collect independently labelled examples with balanced coverage of languages, safety risks, quiet hours, contradictory captions and real transcripts. Freeze the evaluation data before tuning. Measure urgent recall, scam notifications and confidence calibration separately by modality.
