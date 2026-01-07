"""
ADK Tools for Rock-Paper-Scissors-Plus Game.
Implements required tools using Google Generative AI ADK.
"""

import json
from typing import Any
from game_state import GameState, GameLogic, Round


def validate_move(move: str, game_state_dict: dict) -> dict:
    """
    ADK Tool 1: Validate user move.
    
    Args:
        move: User's move input (will be normalized)
        game_state_dict: Current game state as dictionary
    
    Returns:
        {
            'is_valid': bool,
            'normalized_move': str or None,
            'error_message': str or None
        }
    """
    game_state = GameState.from_dict(game_state_dict)
    
    # Normalize the move
    normalized = GameLogic.normalize_move(move)
    
    if normalized is None:
        return {
            'is_valid': False,
            'normalized_move': None,
            'error_message': f'Invalid move: "{move}". Valid moves are: rock, paper, scissors, bomb'
        }
    
    # Check if bomb was already used
    if normalized == 'bomb' and game_state.user_bomb_used:
        return {
            'is_valid': False,
            'normalized_move': normalized,
            'error_message': 'Bomb already used in this game! Choose rock, paper, or scissors.'
        }
    
    return {
        'is_valid': True,
        'normalized_move': normalized,
        'error_message': None
    }


def resolve_round(user_move: str, bot_move: str, game_state_dict: dict) -> dict:
    """
    ADK Tool 2: Resolve a round and update game state.
    
    Args:
        user_move: Normalized user move
        bot_move: Normalized bot move
        game_state_dict: Current game state as dictionary
    
    Returns:
        {
            'round_num': int,
            'winner': str ('user', 'bot', 'draw'),
            'reason': str,
            'updated_state': dict,
            'game_over': bool,
            'game_result': str or None
        }
    """
    game_state = GameState.from_dict(game_state_dict)
    
    # Resolve the round
    winner, reason = GameLogic.resolve_round(user_move, bot_move)
    
    # Create round record
    round_num = game_state.round_count + 1
    round_info = Round(
        round_num=round_num,
        user_move=user_move,
        bot_move=bot_move,
        winner=winner,
        reason=reason
    )
    
    # Record round (updates scores, tracks bombs, auto-ends game at 3 rounds)
    game_state.record_round(round_info)
    
    return {
        'round_num': round_num,
        'user_move': user_move,
        'bot_move': bot_move,
        'winner': winner,
        'reason': reason,
        'updated_state': game_state.to_dict(),
        'game_over': game_state.game_over,
        'game_result': game_state.game_result
    }


def get_bot_move(game_state_dict: dict) -> dict:
    """
    ADK Tool 3: Get bot's move for current round.
    
    Args:
        game_state_dict: Current game state as dictionary
    
    Returns:
        {
            'bot_move': str,
            'strategy_note': str
        }
    """
    game_state = GameState.from_dict(game_state_dict)
    bot_move = GameLogic.get_bot_move(game_state)
    
    strategy_note = "Random choice"
    if bot_move == 'bomb':
        strategy_note = "Strategic bomb play"
    
    return {
        'bot_move': bot_move,
        'strategy_note': strategy_note
    }


def format_game_summary(game_state_dict: dict) -> str:
    """
    Format game state for display.
    Utility function for response generation.
    """
    state = GameState.from_dict(game_state_dict)
    
    summary = f"\n📊 **Game Status** (Round {state.round_count}/3)\n"
    summary += f"Score: You {state.user_score} - {state.bot_score} Bot\n"
    
    if state.rounds:
        summary += "\n**Rounds:**\n"
        for r in state.rounds:
            summary += f"  Round {r.round_num}: You ({r.user_move}) vs Bot ({r.bot_move}) → {r.winner.upper()} ({r.reason})\n"
    
    return summary
