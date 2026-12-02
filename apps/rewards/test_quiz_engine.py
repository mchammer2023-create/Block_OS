"""
Unit tests for BlockOS Quiz Engine.
Tests: question loading, quiz session, answer checking, scoring.
"""

import sys
from pathlib import Path

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
sys.path.insert(0, str(APP_DIR))

from quiz_engine import Question, QuestionBank, QuizSession  # noqa: E402


def test_question_creation():
    """Test creating a Question object."""
    data = {
        "id": "test_001",
        "category": "math",
        "difficulty": 1,
        "question": "Was ist 2 + 2?",
        "question_en": "What is 2 + 2?",
        "options": ["3", "4", "5", "6"],
        "correct": 1,
        "explanation": "2 + 2 = 4",
        "explanation_en": "2 + 2 = 4",
        "dust_reward": 5,
    }
    q = Question(data, lang="de")
    assert q.id == "test_001"
    assert q.get_question_text() == "Was ist 2 + 2?"
    assert q.check_answer(1) is True
    assert q.check_answer(0) is False
    assert q.dust_reward == 5

    # Test English
    q.lang = "en"
    assert q.get_question_text() == "What is 2 + 2?"
    assert q.get_explanation() == "2 + 2 = 4"
    print("  PASS: test_question_creation")


def test_question_bank_loading():
    """Test loading questions from JSON files."""
    bank = QuestionBank()
    questions = bank.get_all()
    assert len(questions) == 100, f"Expected 100 questions, got {len(questions)}"

    # Check categories
    categories = set(q.category for q in questions)
    assert "math" in categories
    assert "spelling" in categories
    assert "typing" in categories
    assert "geography" in categories

    # Check each category has 25 questions
    for cat in categories:
        cat_questions = bank.get_by_category(cat)
        assert len(cat_questions) == 25, (
            f"Expected 25 {cat} questions, got {len(cat_questions)}"
        )

    print("  PASS: test_question_bank_loading")


def test_quiz_session():
    """Test a complete quiz session."""
    bank = QuestionBank()
    session = QuizSession(bank, lang="de")
    session.start(count=5, category="math", difficulty=1)

    assert len(session.questions) == 5
    assert session.is_complete() is False

    # Answer all questions
    while not session.is_complete():
        q = session.current_question()
        session.answer(q.correct)  # answer all correctly

    assert session.is_complete() is True
    results = session.get_results()
    assert results["score"] == 5
    assert results["total_earned"] == 25  # 5 * 5 dust
    print("  PASS: test_quiz_session")


def test_quiz_incorrect_answers():
    """Test incorrect answers don't earn dust."""
    bank = QuestionBank()
    session = QuizSession(bank, lang="de")
    session.start(count=3, category="math")

    # Answer all incorrectly (choose wrong option)
    while not session.is_complete():
        q = session.current_question()
        wrong = 0 if q.correct != 0 else 1
        session.answer(wrong)

    results = session.get_results()
    assert results["score"] == 0
    assert results["total_earned"] == 0
    print("  PASS: test_quiz_incorrect_answers")


def test_quiz_random_selection():
    """Test random question selection."""
    bank = QuestionBank()
    session = QuizSession(bank, lang="de")
    session.start(count=10, category="math")

    assert len(session.questions) == 10
    for q in session.questions:
        assert q.category == "math"
    print("  PASS: test_quiz_random_selection")


def test_quiz_difficulty_filter():
    """Test filtering by difficulty."""
    bank = QuestionBank()
    easy = bank.get_by_category("math")
    easy = [q for q in easy if q.difficulty == 1]
    assert len(easy) > 0, "Should have easy math questions"

    hard = bank.get_by_category("math")
    hard = [q for q in hard if q.difficulty == 3]
    assert len(hard) > 0, "Should have hard math questions"
    print("  PASS: test_quiz_difficulty_filter")


def test_quiz_language_switch():
    """Test switching language mid-session."""
    bank = QuestionBank()
    session = QuizSession(bank, lang="de")
    session.start(count=1, category="math")

    q = session.current_question()
    german_text = q.get_question_text()  # German

    session.bank.set_language("en")
    english_text = q.get_question_text()  # English (same object, lang changed)
    assert german_text != english_text
    print("  PASS: test_quiz_language_switch")


if __name__ == "__main__":
    print("Running quiz engine unit tests...")
    test_question_creation()
    test_question_bank_loading()
    test_quiz_session()
    test_quiz_incorrect_answers()
    test_quiz_random_selection()
    test_quiz_difficulty_filter()
    test_quiz_language_switch()
    print("All tests passed!")
