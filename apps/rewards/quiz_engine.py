"""
BlockOS Quiz Engine
Loads question banks from JSON and presents quiz questions.
Awards Redstone Dust for correct answers.
"""

import json
import os
import random
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List

# Add app dir to path
APP_DIR = Path(__file__).parent.resolve()
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

# Question bank directory
QUESTIONS_DIR = APP_DIR / "questions"


class Question:
    """A single quiz question."""

    def __init__(self, data: Dict[str, Any], lang: str = "de"):
        self.id = data["id"]
        self.category = data.get("category", "general")
        self.difficulty = data.get("difficulty", 1)
        self.lang = lang

        # German is source language
        self.question = data.get("question", "")
        self.question_en = data.get("question_en", "")
        self.options = data.get("options", [])
        self.correct = data.get("correct", 0)
        self.explanation = data.get("explanation", "")
        self.explanation_en = data.get("explanation_en", "")
        self.dust_reward = data.get("dust_reward", 5)

    def get_question_text(self) -> str:
        """Get question text in current language."""
        if self.lang == "en" and self.question_en:
            return self.question_en
        return self.question

    def get_explanation(self) -> str:
        """Get explanation in current language."""
        if self.lang == "en" and self.explanation_en:
            return self.explanation_en
        return self.explanation

    def check_answer(self, option_index: int) -> bool:
        """Check if the selected option is correct."""
        return option_index == self.correct

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict."""
        return {
            "id": self.id,
            "category": self.category,
            "difficulty": self.difficulty,
            "question": self.get_question_text(),
            "options": self.options,
            "correct": self.correct,
            "dust_reward": self.dust_reward,
        }


class QuestionBank:
    """Collection of questions loaded from JSON files."""

    def __init__(self, questions_dir: Optional[Path] = None):
        self.questions_dir = questions_dir or QUESTIONS_DIR
        self.questions: List[Question] = []
        self._load_all()

    def _load_all(self):
        """Load all JSON question banks from the directory."""
        if not self.questions_dir.exists():
            return
        for json_file in sorted(self.questions_dir.glob("*.json")):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    for item in data:
                        self.questions.append(Question(item))
                elif isinstance(data, dict) and "questions" in data:
                    for item in data["questions"]:
                        self.questions.append(Question(item))
            except Exception as e:
                print(f"Failed to load {json_file}: {e}")

    def get_all(self) -> List[Question]:
        """Get all questions."""
        return self.questions

    def get_by_category(self, category: str) -> List[Question]:
        """Get questions by category."""
        return [q for q in self.questions if q.category == category]

    def get_random(self, count: int = 10, category: Optional[str] = None,
                   difficulty: Optional[int] = None) -> List[Question]:
        """Get random questions, optionally filtered."""
        pool = self.questions
        if category:
            pool = [q for q in pool if q.category == category]
        if difficulty is not None:
            pool = [q for q in pool if q.difficulty == difficulty]
        if not pool:
            return []
        return random.sample(pool, min(count, len(pool)))

    def set_language(self, lang: str):
        """Set language for all questions."""
        for q in self.questions:
            q.lang = lang


class QuizSession:
    """A single quiz session."""

    def __init__(self, bank: QuestionBank, lang: str = "de"):
        self.bank = bank
        self.bank.set_language(lang)
        self.questions: List[Question] = []
        self.current_index = 0
        self.score = 0
        self.total_earned = 0
        self.answers: List[Dict[str, Any]] = []

    def start(self, count: int = 10, category: Optional[str] = None,
              difficulty: Optional[int] = None):
        """Start a new quiz session."""
        self.questions = self.bank.get_random(count, category, difficulty)
        self.current_index = 0
        self.score = 0
        self.total_earned = 0
        self.answers = []

    def current_question(self) -> Optional[Question]:
        """Get the current question."""
        if 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return None

    def answer(self, option_index: int) -> Dict[str, Any]:
        """Submit an answer for the current question."""
        q = self.current_question()
        if not q:
            return {"error": "no current question"}

        correct = q.check_answer(option_index)
        result = {
            "question_id": q.id,
            "correct": correct,
            "correct_option": q.correct,
            "explanation": q.get_explanation(),
            "dust_earned": q.dust_reward if correct else 0,
        }

        if correct:
            self.score += 1
            self.total_earned += q.dust_reward

        self.answers.append({
            "question_id": q.id,
            "selected": option_index,
            "correct": correct,
            "dust_earned": result["dust_earned"],
        })

        self.current_index += 1
        return result

    def is_complete(self) -> bool:
        """Check if all questions have been answered."""
        return self.current_index >= len(self.questions)

    def get_results(self) -> Dict[str, Any]:
        """Get session results."""
        return {
            "total_questions": len(self.questions),
            "score": self.score,
            "total_earned": self.total_earned,
            "answers": self.answers,
        }


if __name__ == "__main__":
    # Manual test
    bank = QuestionBank()
    print(f"Loaded {len(bank.get_all())} questions")
