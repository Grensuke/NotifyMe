import os
import csv
import pandas as pd
from dotenv import load_dotenv

from data_loader import DataLoader
from perception import process_text, process_image, process_audio
from retrieval import EvidenceRetriever
from signals import SignalExtractor
from rules import apply_guardrails
from decision import DecisionEngine

def main():
    load_dotenv()
    print("Loading data...")
    loader = DataLoader("dataset")
    retriever = EvidenceRetriever(loader)
    extractor = SignalExtractor(loader)
    engine = DecisionEngine()
    
    messages = loader.messages
    output_rows = []
    
    print(f"Processing {len(messages)} messages...")
    for idx, row in messages.iterrows():
        message = row.to_dict()
        msg_id = message["message_id"]
        
        # 1. Perception
        media_type = message.get("media_type")
        if pd.isna(media_type):
            media_type = ""
            
        parsed = {"text": "", "category": "unknown"}
        if media_type == "image":
            media_id = message.get("media_id")
            if media_id in loader.images.index:
                file_path = loader.images.loc[media_id]["file_path"]
                parsed = process_image(file_path)
        elif media_type == "voice":
            media_id = message.get("media_id")
            if media_id in loader.voice_notes.index:
                file_path = loader.voice_notes.loc[media_id]["file_path"]
                parsed = process_audio(file_path)
        else:
            text = str(message.get("message_text", ""))
            parsed = process_text(text)
            
        # 2. Extract Signals
        signal = extractor.extract(message, parsed.get("text", ""), parsed.get("category", "unknown"))
        
        # 3. Guardrails
        decision = apply_guardrails(signal)
        
        if not decision:
            # 4. Retrieval & LLM Decision
            evidence = retriever.retrieve(message, top_k=3)
            decision = engine.decide(signal, evidence)
            
        # 5. Build output row
        out_row = {
            "message_id": msg_id,
            "action": decision.get("action", "mute"),
            "message_type": decision.get("message_type", "unknown"),
            "reason": decision.get("reason", "No reason provided."),
            "confidence": decision.get("confidence", 0.5),
            "evidence_message_ids": decision.get("evidence_message_ids", "none")
        }
        output_rows.append(out_row)
        print(f"Processed {msg_id}: {out_row['action']} ({out_row['message_type']})")

    # Write output.csv
    output_path = "output.csv"
    with open(output_path, "w", newline="") as f:
        fieldnames = ["message_id", "action", "message_type", "reason", "confidence", "evidence_message_ids"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)
        
    print(f"Done. Wrote {len(output_rows)} rows to {output_path}")

if __name__ == "__main__":
    # Ensure current directory is correct or adjust paths
    if not os.path.exists("dataset"):
        os.chdir("..") # try parent if running from code/
    main()
