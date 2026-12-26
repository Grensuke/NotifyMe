# NotifyMe | Internship project notes

**NotifyMe — Personalized Notification Router**

[Live demo](https://grensuke.github.io/NotifyMe/) · [Source code](https://github.com/Grensuke/NotifyMe)

Python · FastAPI · React · TypeScript · scikit-learn · SQLite · Groq

- Built a notification router for text, images and voice notes with OCR, Whisper transcription and TF-IDF retrieval over 412 historical messages.
- Combined priority rules with batched LLM inference, routing 18 of 36 synthetic cases locally and reducing reported token use by 46% versus an LLM-only baseline.
- Developed a React dashboard and FastAPI service to inspect routing decisions, compare recipient preferences and trace historical evidence across 110 sample messages.

For backend roles, lead with the API and mention the validated batch responses, SQLite metadata storage and automated tests. For AI roles, lead with retrieval and the four-policy comparison. Keep the synthetic qualifier next to the benchmark.

## Evidence to bring to an interview

- [Dashboard walkthrough](demo.md)
- [Four-way comparison](../benchmarks/comparison/)
- [Safety, privacy and failure cases](architecture.md)
- [Automated tests](../code/tests/)

## Interview introduction

“If I mute a busy group, how do I still catch messages addressed to me? That’s one problem I tackled with NotifyMe. The router checks safety and priority rules, then retrieves earlier messages from the same conversation when needed. I built a React view where you can compare two recipients and trace a decision back to a past reply. On 36 synthetic cases the hybrid router used about 46% fewer tokens than the model-only version, but the offline policy got one more action right than the hybrid. I’d want a separately labelled test set before recommending either for real users.”

For a short demo, use the [fictional inbox walkthrough](demo.md#fictional-portfolio-demo). For a technical follow-up, show the [recorded results](../benchmarks/comparison/) and explain one missed case.

Describe NotifyMe as an offline challenge project with opt-in live model inference. Avoid claiming deployment to WhatsApp, verified real-world accuracy, millions of users or guaranteed scam prevention.
