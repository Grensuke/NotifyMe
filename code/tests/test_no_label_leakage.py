from signals import SignalExtractor


def test_no_label_leakage(data, row):
    labels = {"action", "message_type", "reason", "confidence", "evidence_message_ids"}
    assert not labels.intersection(data.messages.columns)
    extractor = SignalExtractor(data)
    before = extractor.extract(row, row["message_text"])
    row.update({key: "forbidden" for key in labels})
    assert before == extractor.extract(row, row["message_text"])
    assert "forbidden" not in str(before)
