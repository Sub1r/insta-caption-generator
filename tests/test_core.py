from models import CaptionItem
from storage import delete_saved_caption, load_saved_captions, save_caption


def test_caption_formatted_text_adds_hash_prefix():
    item = CaptionItem(
        vibe_tag="Casual",
        hook="Morning coffee hits different.",
        body="Morning coffee hits different.",
        cta="What's your go-to order?",
        hashtags=["coffee", "#morningvibes", "  #latte  "],
    )
    result = item.formatted_text()
    assert "Morning coffee hits different." in result
    assert "What's your go-to order?" in result
    assert "#coffee" in result
    assert "#morningvibes" in result


def test_caption_formatted_text_without_cta_or_hashtags():
    item = CaptionItem(
        vibe_tag="Minimal",
        hook="Golden hour.",
        body="Golden hour.",
        cta="",
        hashtags=[],
    )
    assert item.formatted_text() == "Golden hour."


def test_storage_save_deduplicate_and_delete(tmp_path):
    temp_file = tmp_path / "saved_captions.json"
    item = CaptionItem(
        vibe_tag="Aesthetic",
        hook="Quiet mornings.",
        body="Quiet mornings.",
        cta="",
        hashtags=["#slowliving"],
    )

    assert save_caption(item, filepath=temp_file) is True
    # Duplicate save should return False
    assert save_caption(item, filepath=temp_file) is False

    saved = load_saved_captions(filepath=temp_file)
    assert len(saved) == 1
    assert saved[0]["vibe_tag"] == "Aesthetic"

    delete_saved_caption(0, filepath=temp_file)
    assert load_saved_captions(filepath=temp_file) == []