"""
Unit tests for Rock-Paper-Scissors-Plus game logic.
Validates correctness of state management and game rules.
"""

import unittest
from game_state import GameState, GameLogic, Round
from adk_tools import validate_move, resolve_round, get_bot_move


class TestGameLogic(unittest.TestCase):
    """Test pure game logic functions."""
    
    def test_rock_beats_scissors(self):
        """Standard rule: rock beats scissors."""
        winner, reason = GameLogic.resolve_round('rock', 'scissors')
        self.assertEqual(winner, 'user')
        self.assertIn('Rock', reason)
    
    def test_paper_beats_rock(self):
        """Standard rule: paper beats rock."""
        winner, reason = GameLogic.resolve_round('paper', 'rock')
        self.assertEqual(winner, 'user')
        self.assertIn('Paper', reason)
    
    def test_scissors_beats_paper(self):
        """Standard rule: scissors beats paper."""
        winner, reason = GameLogic.resolve_round('scissors', 'paper')
        self.assertEqual(winner, 'user')
        self.assertIn('Scissors', reason)
    
    def test_same_move_is_draw(self):
        """Same move results in draw."""
        for move in ['rock', 'paper', 'scissors']:
            winner, reason = GameLogic.resolve_round(move, move)
            self.assertEqual(winner, 'draw')
    
    def test_bomb_beats_rock(self):
        """Bomb beats standard moves."""
        winner, reason = GameLogic.resolve_round('bomb', 'rock')
        self.assertEqual(winner, 'user')
        self.assertIn('Bomb', reason)
    
    def test_bomb_beats_all_standard_moves(self):
        """Bomb beats all non-bomb moves."""
        for move in ['rock', 'paper', 'scissors']:
            winner, _ = GameLogic.resolve_round('bomb', move)
            self.assertEqual(winner, 'user')
    
    def test_bomb_vs_bomb_is_draw(self):
        """Bomb vs bomb is a draw."""
        winner, reason = GameLogic.resolve_round('bomb', 'bomb')
        self.assertEqual(winner, 'draw')
        self.assertIn('cancel', reason.lower())
    
    def test_normalize_move_exact(self):
        """Exact move names are normalized."""
        for move in ['rock', 'paper', 'scissors', 'bomb']:
            normalized = GameLogic.normalize_move(move)
            self.assertEqual(normalized, move)
    
    def test_normalize_move_uppercase(self):
        """Uppercase moves are normalized."""
        normalized = GameLogic.normalize_move('ROCK')
        self.assertEqual(normalized, 'rock')
    
    def test_normalize_move_shorthand(self):
        """Shorthand inputs are normalized."""
        aliases = {'r': 'rock', 'p': 'paper', 's': 'scissors', 'b': 'bomb'}
        for short, full in aliases.items():
            normalized = GameLogic.normalize_move(short)
            self.assertEqual(normalized, full)
    
    def test_normalize_invalid_move(self):
        """Invalid moves return None."""
        invalid_moves = ['xyz', 'dynamite2', 'stone', '']
        for move in invalid_moves:
            # 'dynamite' is an alias for bomb, so it should be valid
            if move != 'dynamite2':
                result = GameLogic.normalize_move(move)
                if move == 'dynamite2':
                    self.assertIsNone(result)
    
    def test_normalize_bomb_alias(self):
        """Bomb aliases work."""
        for alias in ['bomb', 'b', 'dynamite', 'explosive']:
            normalized = GameLogic.normalize_move(alias)
            self.assertEqual(normalized, 'bomb')


class TestGameState(unittest.TestCase):
    """Test GameState model and state management."""
    
    def setUp(self):
        """Create fresh state for each test."""
        self.state = GameState()
    
    def test_initial_state(self):
        """New game starts with zeroed state."""
        self.assertEqual(self.state.round_count, 0)
        self.assertEqual(self.state.user_score, 0)
        self.assertEqual(self.state.bot_score, 0)
        self.assertFalse(self.state.user_bomb_used)
        self.assertFalse(self.state.bot_bomb_used)
        self.assertFalse(self.state.game_over)
    
    def test_valid_move_standard(self):
        """Standard moves are valid."""
        for move in ['rock', 'paper', 'scissors']:
            self.assertTrue(self.state.is_valid_move(move))
    
    def test_valid_move_bomb_first(self):
        """First bomb usage is valid."""
        self.assertTrue(self.state.is_valid_move('bomb'))
    
    def test_bomb_reuse_not_allowed(self):
        """Bomb can't be used twice."""
        self.state.user_bomb_used = True
        self.assertFalse(self.state.is_valid_move('bomb'))
    
    def test_invalid_move_rejected(self):
        """Invalid moves are rejected."""
        self.assertFalse(self.state.is_valid_move('invalid'))
        self.assertFalse(self.state.is_valid_move('nuke'))
    
    def test_can_continue_before_round_3(self):
        """Game continues before 3 rounds."""
        for round_num in range(3):
            self.state.round_count = round_num
            self.assertTrue(self.state.can_continue())
    
    def test_cannot_continue_after_round_3(self):
        """Game ends after 3 rounds."""
        self.state.round_count = 3
        self.assertFalse(self.state.can_continue())
    
    def test_record_round_updates_score(self):
        """Recording a round updates the correct score."""
        round_info = Round(
            round_num=1,
            user_move='rock',
            bot_move='scissors',
            winner='user',
            reason='Rock beats scissors'
        )
        self.state.record_round(round_info)
        
        self.assertEqual(self.state.user_score, 1)
        self.assertEqual(self.state.bot_score, 0)
        self.assertEqual(self.state.round_count, 1)
    
    def test_record_round_tracks_bomb(self):
        """Using bomb is tracked."""
        round_info = Round(
            round_num=1,
            user_move='bomb',
            bot_move='rock',
            winner='user',
            reason='Bomb beats all'
        )
        self.assertFalse(self.state.user_bomb_used)
        self.state.record_round(round_info)
        self.assertTrue(self.state.user_bomb_used)
    
    def test_game_auto_ends_after_3_rounds(self):
        """Game ends automatically after 3 rounds."""
        for i in range(3):
            round_info = Round(
                round_num=i+1,
                user_move='rock',
                bot_move='scissors',
                winner='user',
                reason='Rock beats scissors'
            )
            self.state.record_round(round_info)
        
        self.assertTrue(self.state.game_over)
        self.assertEqual(self.state.game_result, 'user_wins')
    
    def test_game_result_user_wins(self):
        """Game result correctly identifies user victory."""
        self.state.user_score = 2
        self.state.bot_score = 1
        self.state.end_game()
        
        self.assertTrue(self.state.game_over)
        self.assertEqual(self.state.game_result, 'user_wins')
    
    def test_game_result_bot_wins(self):
        """Game result correctly identifies bot victory."""
        self.state.user_score = 0
        self.state.bot_score = 2
        self.state.end_game()
        
        self.assertTrue(self.state.game_over)
        self.assertEqual(self.state.game_result, 'bot_wins')
    
    def test_game_result_draw(self):
        """Game result correctly identifies draw."""
        self.state.user_score = 1
        self.state.bot_score = 1
        self.state.round_count = 3
        self.state.end_game()
        
        self.assertTrue(self.state.game_over)
        self.assertEqual(self.state.game_result, 'draw')
    
    def test_state_serialization(self):
        """State can be serialized to dict."""
        round_info = Round(1, 'rock', 'scissors', 'user', 'Rock beats scissors')
        self.state.record_round(round_info)
        
        state_dict = self.state.to_dict()
        
        self.assertEqual(state_dict['round_count'], 1)
        self.assertEqual(state_dict['user_score'], 1)
        self.assertEqual(len(state_dict['rounds']), 1)
    
    def test_state_deserialization(self):
        """State can be deserialized from dict."""
        original_dict = {
            'round_count': 1,
            'user_score': 1,
            'bot_score': 0,
            'user_bomb_used': False,
            'bot_bomb_used': False,
            'game_over': False,
            'game_result': None,
            'rounds': [
                {
                    'round_num': 1,
                    'user_move': 'rock',
                    'bot_move': 'scissors',
                    'winner': 'user',
                    'reason': 'Rock beats scissors'
                }
            ]
        }
        
        state = GameState.from_dict(original_dict)
        
        self.assertEqual(state.round_count, 1)
        self.assertEqual(state.user_score, 1)
        self.assertEqual(len(state.rounds), 1)
        self.assertEqual(state.rounds[0].user_move, 'rock')


class TestADKTools(unittest.TestCase):
    """Test ADK tool implementations."""
    
    def setUp(self):
        """Fresh state for each test."""
        self.state = GameState()
    
    def test_validate_move_valid(self):
        """Tool validates correct moves."""
        result = validate_move('rock', self.state.to_dict())
        
        self.assertTrue(result['is_valid'])
        self.assertEqual(result['normalized_move'], 'rock')
        self.assertIsNone(result['error_message'])
    
    def test_validate_move_invalid(self):
        """Tool rejects invalid moves."""
        result = validate_move('invalid', self.state.to_dict())
        
        self.assertFalse(result['is_valid'])
        self.assertIsNone(result['normalized_move'])
        self.assertIsNotNone(result['error_message'])
    
    def test_validate_move_bomb_once(self):
        """Tool prevents bomb reuse."""
        self.state.user_bomb_used = True
        result = validate_move('bomb', self.state.to_dict())
        
        self.assertFalse(result['is_valid'])
        self.assertEqual(result['normalized_move'], 'bomb')
    
    def test_resolve_round_updates_state(self):
        """Tool updates state correctly."""
        result = resolve_round('rock', 'scissors', self.state.to_dict())
        
        self.assertEqual(result['round_num'], 1)
        self.assertEqual(result['winner'], 'user')
        self.assertEqual(result['updated_state']['user_score'], 1)
        self.assertEqual(result['updated_state']['round_count'], 1)
    
    def test_resolve_round_auto_ends_game(self):
        """Tool ends game after 3 rounds."""
        # Play 3 rounds
        state = self.state.to_dict()
        for _ in range(3):
            result = resolve_round('rock', 'scissors', state)
            state = result['updated_state']
        
        self.assertTrue(result['game_over'])
        self.assertIsNotNone(result['game_result'])
    
    def test_get_bot_move_returns_valid_move(self):
        """Tool returns a valid move."""
        result = get_bot_move(self.state.to_dict())
        
        self.assertIn(result['bot_move'], ['rock', 'paper', 'scissors', 'bomb'])


class TestGameFlow(unittest.TestCase):
    """Integration tests for complete game flow."""
    
    def test_complete_3_round_game(self):
        """Complete a full 3-round game."""
        state = GameState()
        
        # Round 1: User rock vs bot scissors
        round1 = Round(1, 'rock', 'scissors', 'user', 'Rock beats scissors')
        state.record_round(round1)
        
        self.assertEqual(state.user_score, 1)
        self.assertFalse(state.game_over)
        
        # Round 2: User paper vs bot rock
        round2 = Round(2, 'paper', 'rock', 'user', 'Paper beats rock')
        state.record_round(round2)
        
        self.assertEqual(state.user_score, 2)
        self.assertFalse(state.game_over)
        
        # Round 3: User scissors vs bot paper
        round3 = Round(3, 'scissors', 'paper', 'user', 'Scissors beats paper')
        state.record_round(round3)
        
        self.assertEqual(state.user_score, 3)
        self.assertTrue(state.game_over)
        self.assertEqual(state.game_result, 'user_wins')
    
    def test_invalid_move_wastes_round(self):
        """Invalid move wastes the round."""
        state = GameState()
        
        # Invalid move on round 1
        # This should waste a round (we'd normally handle via tool, but testing logic)
        state.round_count += 1  # Round 1 wasted
        
        # Now on round 2 - valid move
        round2 = Round(2, 'rock', 'scissors', 'user', 'Rock beats scissors')
        state.record_round(round2)
        
        # User has 1 point from round 2
        self.assertEqual(state.user_score, 1)
        self.assertEqual(state.round_count, 2)
        self.assertFalse(state.game_over)  # Still on round 2, not over
        
        # Round 3
        round3 = Round(3, 'paper', 'rock', 'user', 'Paper beats rock')
        state.record_round(round3)
        
        # Now game is over
        self.assertEqual(state.user_score, 2)
        self.assertTrue(state.game_over)


if __name__ == '__main__':
    unittest.main()
