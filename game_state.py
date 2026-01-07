"""
Game state management for Rock-Paper-Scissors-Plus.
Handles state persistence, move validation, and round resolution.
"""

from dataclasses import dataclass, field
from typing import Optional, List
import json


@dataclass
class Round:
    """Represents a single round's result."""
    round_num: int
    user_move: str
    bot_move: str
    winner: str  # 'user', 'bot', or 'draw'
    reason: str  # Explanation of outcome


@dataclass
class GameState:
    """
    Central game state model.
    Separates state from logic for clarity and testability.
    """
    round_count: int = 0
    user_score: int = 0
    bot_score: int = 0
    rounds: List[Round] = field(default_factory=list)
    user_bomb_used: bool = False
    bot_bomb_used: bool = False
    game_over: bool = False
    game_result: Optional[str] = None  # 'user_wins', 'bot_wins', 'draw'

    def is_valid_move(self, move: str) -> bool:
        """Check if move is valid and not already used (bomb)."""
        valid_moves = ['rock', 'paper', 'scissors', 'bomb']
        if move.lower() not in valid_moves:
            return False
        
        # Check bomb usage
        if move.lower() == 'bomb' and self.user_bomb_used:
            return False
        
        return True

    def can_continue(self) -> bool:
        """Check if game can continue (less than 3 rounds)."""
        return self.round_count < 3

    def record_round(self, round_info: Round) -> None:
        """Record a round result and update scores."""
        self.rounds.append(round_info)
        self.round_count += 1
        
        if round_info.winner == 'user':
            self.user_score += 1
        elif round_info.winner == 'bot':
            self.bot_score += 1
        
        # Track bomb usage
        if round_info.user_move == 'bomb':
            self.user_bomb_used = True
        if round_info.bot_move == 'bomb':
            self.bot_bomb_used = True
        
        # Auto-end game after 3 rounds
        if self.round_count >= 3:
            self.end_game()

    def end_game(self) -> None:
        """Finalize game and determine winner."""
        self.game_over = True
        
        if self.user_score > self.bot_score:
            self.game_result = 'user_wins'
        elif self.bot_score > self.user_score:
            self.game_result = 'bot_wins'
        else:
            self.game_result = 'draw'

    def to_dict(self) -> dict:
        """Serialize state to dictionary for tool output."""
        return {
            'round_count': self.round_count,
            'user_score': self.user_score,
            'bot_score': self.bot_score,
            'user_bomb_used': self.user_bomb_used,
            'bot_bomb_used': self.bot_bomb_used,
            'game_over': self.game_over,
            'game_result': self.game_result,
            'rounds': [
                {
                    'round_num': r.round_num,
                    'user_move': r.user_move,
                    'bot_move': r.bot_move,
                    'winner': r.winner,
                    'reason': r.reason
                }
                for r in self.rounds
            ]
        }

    @staticmethod
    def from_dict(data: dict) -> 'GameState':
        """Deserialize state from dictionary."""
        state = GameState(
            round_count=data.get('round_count', 0),
            user_score=data.get('user_score', 0),
            bot_score=data.get('bot_score', 0),
            user_bomb_used=data.get('user_bomb_used', False),
            bot_bomb_used=data.get('bot_bomb_used', False),
            game_over=data.get('game_over', False),
            game_result=data.get('game_result')
        )
        
        # Reconstruct rounds
        for r in data.get('rounds', []):
            state.rounds.append(Round(
                round_num=r['round_num'],
                user_move=r['user_move'],
                bot_move=r['bot_move'],
                winner=r['winner'],
                reason=r['reason']
            ))
        
        return state


class GameLogic:
    """Pure game logic functions - no side effects."""

    @staticmethod
    def resolve_round(user_move: str, bot_move: str) -> tuple[str, str]:
        """
        Determine round winner.
        Returns: (winner: 'user'|'bot'|'draw', reason: str)
        """
        user_move = user_move.lower()
        bot_move = bot_move.lower()

        # Bomb beats all except bomb
        if user_move == 'bomb' and bot_move != 'bomb':
            return 'user', "Bomb destroys all!"
        if bot_move == 'bomb' and user_move != 'bomb':
            return 'bot', "Bomb destroys all!"

        # Bomb vs bomb
        if user_move == 'bomb' and bot_move == 'bomb':
            return 'draw', "Both bombs cancel each other out!"

        # Standard rules
        if user_move == bot_move:
            return 'draw', "Same move - it's a draw!"

        wins_against = {
            'rock': 'scissors',
            'paper': 'rock',
            'scissors': 'paper'
        }

        if wins_against.get(user_move) == bot_move:
            return 'user', f"{user_move.capitalize()} beats {bot_move}!"
        else:
            return 'bot', f"{bot_move.capitalize()} beats {user_move}!"

    @staticmethod
    def get_bot_move(game_state: GameState) -> str:
        """
        Determine bot's move.
        Simple strategy:
        - Use bomb strategically (if behind and not used)
        - Otherwise random from rock/paper/scissors
        """
        import random

        # If bot is behind in round count and hasn't used bomb, consider using it
        if (game_state.round_count >= 2 and 
            game_state.bot_score < game_state.user_score and 
            not game_state.bot_bomb_used):
            # 70% chance to use bomb when behind
            if random.random() < 0.7:
                return 'bomb'

        # Otherwise play randomly
        return random.choice(['rock', 'paper', 'scissors'])

    @staticmethod
    def normalize_move(user_input: str) -> Optional[str]:
        """
        Normalize user input to valid move or None.
        Handles common variations and typos.
        """
        normalized = user_input.strip().lower()

        # Direct matches
        if normalized in ['rock', 'paper', 'scissors', 'bomb']:
            return normalized

        # Handle common typos/variations
        aliases = {
            'r': 'rock',
            'p': 'paper',
            's': 'scissors',
            'b': 'bomb',
            'dynamite': 'bomb',
            'explosive': 'bomb',
        }

        return aliases.get(normalized)
