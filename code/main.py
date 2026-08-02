import os
import csv
import pandas as pd
from dotenv import load_dotenv

from data_loader import DataLoader
from perception import process_text
from perception.image import process_images_batch
from perception.audio import process_audios_batch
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
    
    messages = loader.messages  # Full dataset for submission (use loader.sample_messages for local eval)
    output_rows = []
    
    print(f"Processing {len(messages)} messages via Batched Inference...")
    
    # 1. Gather media for batching
    image_indices = []
    image_paths = []
    
    audio_indices = []
    audio_paths = []
    
    for idx, row in messages.iterrows():
        message = row.to_dict()
        media_type = message.get("media_type")
        media_id = message.get("media_id")
        
        if media_type == "image" and not pd.isna(media_id) and media_id in loader.images.index:
            image_indices.append(idx)
            image_paths.append(loader.images.loc[media_id]["file_path"])
        elif media_type == "voice" and not pd.isna(media_id) and media_id in loader.voice_notes.index:
            audio_indices.append(idx)
            audio_paths.append(loader.voice_notes.loc[media_id]["file_path"])
            
    print(f"Batch processing {len(image_paths)} images...")
    image_results = process_images_batch(image_paths) if image_paths else []
    
    print(f"Batch processing {len(audio_paths)} audio files...")
    audio_results = process_audios_batch(audio_paths) if audio_paths else []
    
    # 2. Extract Signals and apply Guardrails
    signals_for_llm = []
    evidence_for_llm = []
    indices_for_llm = []
    
    final_decisions = {} # idx -> decision
    
    print("Extracting signals and checking deterministic guardrails...")
    for idx, row in messages.iterrows():
        message = row.to_dict()
        media_type = message.get("media_type")
        
        parsed = {"text": "", "category": "unknown"}
        if idx in image_indices:
            parsed = image_results[image_indices.index(idx)]
        elif idx in audio_indices:
            parsed = audio_results[audio_indices.index(idx)]
        else:
            text = str(message.get("message_text", ""))
            if text != "nan":
                parsed = process_text(text)
                
        signal = extractor.extract(message, parsed.get("text", ""), parsed.get("category", "unknown"))
        decision = apply_guardrails(signal)
        
        if decision:
            final_decisions[idx] = decision
        else:
            evidence = retriever.retrieve(message, top_k=3)
            signals_for_llm.append(signal)
            evidence_for_llm.append(evidence)
            indices_for_llm.append(idx)
            
    # 3. Batch LLM Decision
    print(f"Batch sending {len(signals_for_llm)} signals to LLM Decision Engine...")
    llm_decisions = engine.decide_batch(signals_for_llm, evidence_for_llm) if signals_for_llm else []
    
    for idx, dec in zip(indices_for_llm, llm_decisions):
        final_decisions[idx] = dec
        
    # 4. Build output
    for idx, row in messages.iterrows():
        message = row.to_dict()
        msg_id = message["message_id"]
        decision = final_decisions.get(idx, {"action": "mute", "message_type": "unknown", "reason": "Fallback", "confidence": 0.0, "evidence_message_ids": "none"})
        
        out_row = {
            "message_id": msg_id,
            "action": decision.get("action", "mute"),
            "message_type": decision.get("message_type", "unknown"),
            "reason": decision.get("reason", "No reason provided."),
            "confidence": decision.get("confidence", 0.5),
            "evidence_message_ids": decision.get("evidence_message_ids", "none")
        }
        output_rows.append(out_row)
        
    # Write output.csv
    output_path = "output.csv"
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        fieldnames = ["message_id", "action", "message_type", "reason", "confidence", "evidence_message_ids"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)
        
    print(f"Done. Wrote {len(output_rows)} rows to {output_path}")

if __name__ == "__main__":
    if not os.path.exists("dataset"):
        os.chdir("..")
    main()
