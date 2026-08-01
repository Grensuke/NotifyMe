import os
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix

def main():
    if not os.path.exists("output.csv"):
        print("output.csv not found. Please run the main pipeline first.")
        return
        
    if not os.path.exists("dataset/sample_messages.csv"):
        print("sample_messages.csv not found in dataset folder.")
        return

    output_df = pd.read_csv("output.csv")
    truth_df = pd.read_csv("dataset/sample_messages.csv")
    
    # We only care about messages in sample_messages.csv
    # Merge on message_id
    merged = output_df.merge(truth_df, on="message_id", suffixes=('_pred', '_truth'))
    
    if merged.empty:
        print("No intersecting messages found between output.csv and sample_messages.csv.")
        return
        
    print(f"Evaluating {len(merged)} sample messages...")
    
    # Accuracy
    action_acc = accuracy_score(merged['action_truth'], merged['action_pred'])
    type_acc = accuracy_score(merged['message_type_truth'], merged['message_type_pred'])
    
    print(f"\n--- Metrics ---")
    print(f"Action Accuracy: {action_acc:.2f}")
    print(f"Message Type Accuracy: {type_acc:.2f}")
    
    print("\n--- Action Confusion Matrix ---")
    labels = ["notify", "digest", "mute"]
    cm = confusion_matrix(merged['action_truth'], merged['action_pred'], labels=labels)
    cm_df = pd.DataFrame(cm, index=[f"True_{l}" for l in labels], columns=[f"Pred_{l}" for l in labels])
    print(cm_df)
    
    print("\n--- Safety-Critical Misses ---")
    # labeled scam/spam predicted as notify, or labeled notify predicted as mute
    critical_misses = merged[
        ((merged['message_type_truth'].isin(['scam', 'spam'])) & (merged['action_pred'] == 'notify')) |
        ((merged['action_truth'] == 'notify') & (merged['action_pred'] == 'mute'))
    ]
    
    if critical_misses.empty:
        print("No safety-critical misses detected! Great job.")
    else:
        print(f"Found {len(critical_misses)} safety-critical misses:")
        for _, row in critical_misses.iterrows():
            print(f"- Msg {row['message_id']}: True={row['action_truth']}({row['message_type_truth']}) -> Pred={row['action_pred']}({row['message_type_pred']})")

if __name__ == "__main__":
    # Ensure current directory is correct or adjust paths
    if not os.path.exists("dataset") and os.path.exists("../dataset"):
        os.chdir("..")
    main()
