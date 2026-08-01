import os
import sys
import pandas as pd
import pytest

# Add parent directory to path so we can import code modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from data_loader import DataLoader

def test_no_label_leakage():
    """
    Ensures that the DataLoader does not leak the target label columns 
    ('action', 'message_type', 'reason', 'confidence', 'evidence_message_ids') 
    when loading the inference data.
    """
    test_dir = "test_dataset"
    os.makedirs(test_dir, exist_ok=True)
    
    # Create empty fake files with their required index columns so DataLoader doesn't crash
    fake_files = {
        "users.csv": ["user_id"],
        "groups.csv": ["group_id"],
        "group_members.csv": ["user_id", "group_id"],
        "business_accounts.csv": ["business_id"],
        "user_business_history.csv": ["user_id", "business_id"],
        "daily_notification_summary.csv": ["user_id"],
        "message_history.csv": ["message_id"],
        "message_events.csv": ["message_id"],
        "images.csv": ["image_id"],
        "voice_notes.csv": ["voice_note_id"],
        "sample_messages.csv": ["message_id"]
    }
    
    for f, cols in fake_files.items():
        pd.DataFrame(columns=cols).to_csv(os.path.join(test_dir, f), index=False)

    # Create a messages.csv with forbidden label columns
    forbidden_cols = ["action", "message_type", "reason", "confidence", "evidence_message_ids"]
    
    mock_data = {
        "message_id": ["m1"],
        "user_id": ["u1"],
        "conversation_type": ["personal"],
        "message_text": ["test text"],
        "action": ["notify"],
        "message_type": ["urgent"],
        "reason": ["reason"],
        "confidence": [0.9],
        "evidence_message_ids": ["none"]
    }
    
    df = pd.DataFrame(mock_data)
    df.to_csv(os.path.join(test_dir, "messages.csv"), index=False)
    
    # Initialize DataLoader with test dir
    loader = DataLoader(test_dir)
    loaded_messages = loader.messages
    
    # Check if the pipeline logic accesses these labels
    from signals import SignalExtractor
    extractor = SignalExtractor(loader)
    
    msg_dict = loaded_messages.iloc[0].to_dict()
    signal = extractor.extract(msg_dict, "parsed", "unknown")
    
    # Ensure signal object does not contain any of the forbidden labels
    for col in forbidden_cols:
        assert col not in signal, f"Label leakage detected: '{col}' found in signal object!"
        
    # Cleanup
    import shutil
    shutil.rmtree(test_dir)
