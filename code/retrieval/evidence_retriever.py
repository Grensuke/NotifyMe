import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class EvidenceRetriever:
    def __init__(self, data_loader):
        self.data_loader = data_loader

    def retrieve(self, message: dict, top_k: int = 3) -> list:
        """
        Retrieves top relevant historical messages for a given user and sender/group/business.
        """
        user_id = message.get("user_id")
        sender_id = message.get("sender_user_id")
        group_id = message.get("group_id")
        business_id = message.get("business_id")
        query_text = str(message.get("message_text", ""))

        # 1. Filter candidates
        history_df = self.data_loader.message_history
        events_df = self.data_loader.message_events

        if history_df.empty:
            return []

        # Find rows for this user and this specific sender (or group/business)
        mask = (history_df['user_id'] == user_id)
        if group_id and pd.notna(group_id) and group_id != "":
            mask &= (history_df['group_id'] == group_id)
        elif business_id and pd.notna(business_id) and business_id != "":
            mask &= (history_df['business_id'] == business_id)
        elif sender_id and pd.notna(sender_id) and sender_id != "":
            mask &= (history_df['sender_user_id'] == sender_id)
        else:
            # If no sender identity is found (shouldn't happen per schema, but fallback)
            return []
            
        candidates = history_df[mask].copy()

        if candidates.empty:
            return []

        # Ensure message_text is string and replace NaNs
        candidates['message_text'] = candidates['message_text'].fillna("").astype(str)
        
        # 2. Rank candidates using TF-IDF and cosine similarity
        texts = candidates['message_text'].tolist()
        
        # If query is empty (like for non-transcribed audio/image that failed), just use recent ones
        if query_text == "nan" or not query_text or query_text.strip() == "":
            candidates = candidates.sort_values(by="created_at", ascending=False).head(top_k)
        else:
            # Add query text to compute similarities
            all_texts = [query_text] + texts
            try:
                vectorizer = TfidfVectorizer(stop_words='english')
                tfidf_matrix = vectorizer.fit_transform(all_texts)
                cosine_sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
                
                candidates['similarity'] = cosine_sim
                candidates = candidates.sort_values(by='similarity', ascending=False).head(top_k)
            except ValueError:
                # Fallback if vocabulary is empty (e.g., all stop words)
                candidates = candidates.sort_values(by="created_at", ascending=False).head(top_k)

        # 3. Join with events to pull reaction data
        if not candidates.empty:
            candidate_ids = candidates.index.tolist() # index is message_id
            
            # Extract events for these message IDs
            events = events_df[events_df['message_id'].isin(candidate_ids)].copy()
            events.set_index('message_id', inplace=True)
            
            # Combine history and events
            results = []
            for msg_id, row in candidates.iterrows():
                result = {
                    "message_id": msg_id,
                    "text": row['message_text'],
                    "similarity": row.get('similarity', 0.0)
                }
                
                if msg_id in events.index:
                    event = events.loc[msg_id]
                    result.update({
                        "opened": bool(event.get('message_opened', False)),
                        "replied": bool(event.get('message_replied', False)),
                        "dismissed": bool(event.get('notification_dismissed', False)),
                        "muted_after": bool(event.get('muted_after_message', False)),
                        "reported": bool(event.get('message_reported', False))
                    })
                results.append(result)
            return results
            
        return []
