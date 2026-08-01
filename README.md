# NotifyMe - Personalized WhatsApp Message Notification Router

This project is an intelligent message routing engine designed for a WhatsApp notification system. It processes incoming messages (text, image, and voice) and determines whether to `notify`, `digest`, or `mute` each message based on personalized signals, historical behavior, and a deterministic safety guardrail.

## Architecture

The pipeline consists of the following modules:
1. **Data Loader**: Joins raw CSV files (`users.csv`, `group_members.csv`, `business_accounts.csv`, etc.) to provide context.
2. **Perception**: Uses a Vision LLM for images and an Audio transcription model for voice notes to convert multimodal messages to text and structured categories.
3. **Retrieval**: Uses TF-IDF cosine similarity to fetch relevant historical messages and joins them with user interaction events.
4. **Signals & Rules**: Extracts features and applies deterministic safety rules (e.g., domain mismatch for business accounts forces a scam/mute action).
5. **Decision Engine**: An LLM-powered module that uses an engineered prompt to make the final classification and routing decision.
6. **Evaluation**: Script to test against `sample_messages.csv` to compute metrics.

## Setup Instructions

1. Install Python 3.10+
2. Set up a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```
3. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
4. Set environment variables for OpenAI:
   Create a `.env` file in the root directory:
   ```
   OPENAI_API_KEY=your-openai-api-key
   ```

## Running the Pipeline

To run the end-to-end pipeline and generate `output.csv`:
```bash
python code/main.py
```

## Running Evaluation

To evaluate the pipeline against the sample messages:
```bash
python code/evaluation/main.py
```

## Running Tests

To verify there is no label leakage:
```bash
pytest code/tests/
```
