# NotifyMe | Internship project notes

**NotifyMe — Personalized Notification Router**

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

Describe NotifyMe as an offline challenge project with opt-in live model inference. Avoid claiming deployment to WhatsApp, verified real-world accuracy, millions of users or guaranteed scam prevention.
