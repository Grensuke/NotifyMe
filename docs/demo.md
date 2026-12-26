# One-minute walkthrough

1. Open the inbox and select **Contact 046**. The payment worker needs attention within 20 minutes. Show the reason and the prior reply rate. The urgency rule decides before retrieval.
2. Search for **msg_103**. Expand the cited historical message. Explain how TF-IDF retrieves a similar request and why a previous reply affects delivery.
3. Open **Simulator → Shopping offer**. Switch between the two recipients. The first opted out and gets **Mute**. The second accepts promotions and gets **Digest**. Now choose **Suspicious link** and switch again. The credential request stays muted for both.
4. In the local app choose **Custom** and try “Please call me now about the release.” Show where the action, source and timing appear.
5. Open **Analytics**. Explain the distinction between the 110 unlabelled challenge messages and the 36 authored regression cases. Point out that offline mode lacks media extraction.

## Interview topics

**Why keep a local policy?** It makes the demo reproducible and provides a fallback during provider outages. The live CLI refuses to replace a submission with degraded predictions.

**Why not always use an LLM?** Strong rules can cut the number of messages sent for routing. Compare token use and missed urgent messages as well as accuracy. Rules can still fail on ambiguous language.

**What would you test next?** Freeze a larger independently annotated multilingual set before changing the policy again. Include images with conflicting captions, quiet-hour emergencies and suspicious links from familiar contacts. Have another person label a subset to measure disagreement.

**What would production require?** Authentication, recipient authorization, consent and retention controls, calibrated decision thresholds, monitoring by language and modality, and a real delivery integration.
