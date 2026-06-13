import pytest
import json
from build_sentences import (get_seven_letter_word, parse_json_from_file, choose_sentence_structure,
                              get_pronoun, get_article, get_word, fix_agreement, build_sentence, structures)

def test_get_seven_letter_word():
    # Exactly 7 letters should be accepted and uppercased.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("builtins.input", lambda _prompt: "testing")
        assert get_seven_letter_word() == "TESTING"

def test_get_seven_letter_word_raises_value_error_for_short_input():
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("builtins.input", lambda _prompt: "short")
        with pytest.raises(ValueError):
            get_seven_letter_word()

def test_parse_json_from_file_success(tmp_path):
    payload = {"nouns": ["cat"], "verbs": ["run"], "adjectives": [], "adverbs": [], "prepositions": []}
    json_file = tmp_path / "words.json"
    json_file.write_text(json.dumps(payload), encoding="utf-8")

    result = parse_json_from_file(str(json_file))
    assert result == payload

def test_parse_json_from_file_missing_file_raises_file_not_found_error(tmp_path):
    missing_file = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        parse_json_from_file(str(missing_file))

def test_parse_json_from_file_invalid_json_raises_json_decode_error(tmp_path):
    bad_json_file = tmp_path / "bad.json"
    bad_json_file.write_text("{ not valid json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        parse_json_from_file(str(bad_json_file))

def test_choose_sentence_structure():
    result = choose_sentence_structure()
    assert result in structures

def test_choose_sentence_structure_uses_random_choice(monkeypatch):
    chosen = structures[2]

    def fake_choice(options):
        assert options == structures
        return chosen

    monkeypatch.setattr("build_sentences.random.choice", fake_choice)
    assert choose_sentence_structure() == chosen

def test_get_pronoun():
    assert get_pronoun() in ["he", "she", "they", "I", "we"]

def test_get_pronoun_uses_random_choice(monkeypatch):
    def fake_choice(options):
        assert options == ["he", "she", "they", "I", "we"]
        return "they"

    monkeypatch.setattr("build_sentences.random.choice", fake_choice)
    assert get_pronoun() == "they"

def test_get_article():
    assert get_article() in ["a", "the"]

def test_get_article_uses_random_choice(monkeypatch):
    def fake_choice(options):
        assert options == ["a", "the"]
        return "the"

    monkeypatch.setattr("build_sentences.random.choice", fake_choice)
    assert get_article() == "the"

def test_get_word():
    words = ["alpha", "bravo", "charlie"]
    assert get_word("A", words) == "alpha"
    assert get_word("B", words) == "bravo"
    assert get_word("C", words) == "charlie"

def test_get_word_raises_index_error_when_letter_out_of_range():
    with pytest.raises(IndexError):
        get_word("Z", ["only_one_item"])

def test_get_word_raises_type_error_when_letter_not_single_character():
    with pytest.raises(TypeError):
        get_word("AB", ["alpha"])

def test_fix_agreement():
    # Rule 1: he/she causes verb two words later to gain an s.
    sentence = ["he", "quickly", "run"]
    fix_agreement(sentence)
    assert sentence == ["he", "quickly", "runs"]

def test_fix_agreement_a_changes_to_an_before_vowel_sound_word():
    # Rule 2: article a becomes an when noun two words ahead starts with vowel.
    sentence = ["a", "small", "owl"]
    fix_agreement(sentence)
    assert sentence == ["an", "small", "owl"]

def test_fix_agreement_the_at_start_updates_verb_four_words_later():
    # Rule 3: leading 'the' updates verb at index+4.
    sentence = ["the", "small", "cat", "quietly", "sleep"]
    fix_agreement(sentence)
    assert sentence == ["the", "small", "cat", "quietly", "sleeps"]

def test_fix_agreement_no_changes_when_rules_do_not_apply():
    sentence = ["they", "quickly", "run"]
    original = sentence.copy()
    fix_agreement(sentence)
    assert sentence == original

def test_build_sentence():
    # Includes every structure token path once: ART, ADJ, NOUN, ADV, VERB, PREP, PRO.
    structure = ["ART", "ADJ", "NOUN", "ADV", "VERB", "PREP", "PRO"]
    seed = "ABCDEFG"
    data = {
        "adjectives": ["adjA"],
        "nouns": ["nounB"],
        "adverbs": ["advC"],
        "verbs": ["verbD"],
        "prepositions": ["prepE"],
    }

    calls = []

    def fake_get_article():
        calls.append("article")
        return "a"

    def fake_get_word(letter, speech_part):
        calls.append((letter, speech_part[0]))
        return speech_part[0]

    def fake_get_pronoun():
        calls.append("pronoun")
        return "they"

    def fake_fix_agreement(sentence):
        # Mutate to verify build_sentence passes list through before join/capitalize.
        sentence[4] = "verbDs"

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr("build_sentences.get_article", fake_get_article)
    monkeypatch.setattr("build_sentences.get_word", fake_get_word)
    monkeypatch.setattr("build_sentences.get_pronoun", fake_get_pronoun)
    monkeypatch.setattr("build_sentences.fix_agreement", fake_fix_agreement)

    try:
        result = build_sentence(seed, structure, data)
    finally:
        monkeypatch.undo()

    assert result == "A adja nounb advc verbds prepe they"
    assert calls == [
        "article",
        ("A", "adjA"),
        ("B", "nounB"),
        ("C", "advC"),
        ("D", "verbD"),
        ("E", "prepE"),
        "pronoun",
    ]

def test_build_sentence_raises_key_error_when_required_data_key_is_missing():
    # ADJ path should attempt data["adjectives"] and raise when absent.
    with pytest.raises(KeyError):
        build_sentence("ABCDEFG", ["ADJ"], {"nouns": []})