# One-minute walkthrough

[Launch the public demo](https://grensuke.github.io/NotifyMe/) · [Download the 28-second illustrated walkthrough](https://raw.githubusercontent.com/Grensuke/NotifyMe/main/docs/notifyme.mp4)

## Fictional portfolio demo

Open the [portfolio build](../README.md#portfolio-demo). Start with the family message and select **Why now?** to show how a direct mention cuts through a muted group. Then open Kabir’s pickup request and expand **Decision details** to show the earlier reply. Finish with **Compare → Shopping offer**. One recipient opted out of promotions and the other gets a digest. Switch to **Suspicious link** to show where the same safety rule applies to both.

## Full local dashboard
1. In **Briefing → Priority**, open **Why now?** under **Contact 046**. The payment worker needs attention within 20 minutes. Expand **Decision details** to see the prior reply rate and the rule that ran before retrieval.
2. Search for **msg_103**. Open **Why now? → Decision details** and expand the cited match. Explain how TF-IDF retrieves a similar request and why a previous reply affects delivery. Bookmark the message and find it in **Saved**.
3. Open **Compare → Shopping offer**. The recipient who opted out gets **Mute**. The second recipient gets **Digest**. Choose **Suspicious link** to show that the credential request stays muted for both.
4. In the server version, choose **Custom** and try “Please call me now about the release.” Select **Compare recipients** and expand the details for source and timing.
5. Use the chart icon to open **Analytics**. The counts cover 110 unlabelled challenge messages. The separate regression suite uses 36 authored cases. Point out that offline mode lacks media extraction.

## Interview topics

**Why keep a local policy?** It makes the demo reproducible and provides a fallback during provider outages. The live CLI refuses to replace a submission with degraded predictions.

**Why not always use an LLM?** Strong rules can cut the number of messages sent for routing. Compare token use and missed urgent messages as well as accuracy. Rules can still fail on ambiguous language.

**What would you test next?** Freeze a larger independently annotated multilingual set before changing the policy again. Include images with conflicting captions, quiet-hour emergencies and suspicious links from familiar contacts. Have another person label a subset to measure disagreement.

**What would production require?** Authentication, recipient authorization, consent and retention controls, calibrated decision thresholds, monitoring by language and modality, and a real delivery integration.
