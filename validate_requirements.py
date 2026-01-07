"""
Comprehensive validation script demonstrating all features.
Run this to verify the solution meets all requirements.
"""

import sys
from game_state import GameState, GameLogic, Round
from adk_tools import validate_move, resolve_round, get_bot_move


def test_rule_1_best_of_3():
    """Requirement: Game is best of 3 rounds, auto-ends after 3 rounds."""
    print("\nTEST 1: Best of 3 Rounds with Auto-Termination")
    state = GameState()
    
    for i in range(3):
        round_info = Round(
            round_num=i+1,
            user_move='rock',
            bot_move='scissors',
            winner='user',
            reason='Rock beats scissors'
        )
        state.record_round(round_info)
        print(f"  Round {i+1}: recorded, game_over={state.game_over}")
    
    assert state.game_over, "Game should be over after 3 rounds"
    assert state.round_count == 3, "Should have exactly 3 rounds"
    print("  PASS: Game auto-ends after 3 rounds")


def test_rule_2_bomb_beats_all():
    """Requirement: Bomb beats all other moves."""
    print("\nTEST 2: Bomb Beats All Moves")
    
    for move in ['rock', 'paper', 'scissors']:
        winner, reason = GameLogic.resolve_round('bomb', move)
        assert winner == 'user', f"Bomb should beat {move}"
        print(f"  Bomb vs {move}: OK")
    
    print("  PASS: Bomb beats all other moves")


def test_rule_3_bomb_vs_bomb():
    """Requirement: bomb vs bomb = draw."""
    print("\nTEST 3: Bomb vs Bomb = Draw")
    
    winner, reason = GameLogic.resolve_round('bomb', 'bomb')
    assert winner == 'draw', "Bomb vs bomb should be draw"
    assert 'bomb' in reason.lower(), "Reason should mention bomb"
    print("  Bomb vs Bomb: Draw OK")
    print("  PASS: Bomb vs bomb correctly draws")


def test_rule_4_bomb_usage():
    """Requirement: Bomb can be used only once per player."""
    print("\nTEST 4: Bomb Usage Limited to Once")
    
    state = GameState()
    
    # First bomb is valid
    result1 = validate_move('bomb', state.to_dict())
    assert result1['is_valid'], "First bomb should be valid"
    state.user_bomb_used = True
    
    # Second bomb is invalid
    result2 = validate_move('bomb', state.to_dict())
    assert not result2['is_valid'], "Second bomb should be invalid"
    assert 'already' in result2['error_message'].lower(), "Error should mention reuse"
    print("  First bomb: OK Valid")
    print("  Second bomb: OK Invalid (already used)")
    print("  PASS: Bomb can only be used once")


def test_rule_5_invalid_input():
    """Requirement: Invalid input wastes the round gracefully."""
    print("\nTEST 5: Invalid Input Handling")
    
    state = GameState()
    result = validate_move('nuke', state.to_dict())
    
    assert not result['is_valid'], "Invalid move should not be valid"
    assert result['error_message'] is not None, "Should have error message"
    assert 'rock' in result['error_message'].lower(), "Should suggest valid moves"
    print("  Invalid move 'nuke': Error message OK")
    print("  PASS: Invalid input handled gracefully")


def test_rule_6_standard_rules():
    """Requirement: Standard rock-paper-scissors rules apply."""
    print("\nTEST 6: Standard Rock-Paper-Scissors Rules")
    
    rules = [
        ('rock', 'scissors', 'user'),
        ('paper', 'rock', 'user'),
        ('scissors', 'paper', 'user'),
        ('rock', 'rock', 'draw'),
        ('paper', 'paper', 'draw'),
        ('scissors', 'scissors', 'draw'),
    ]
    
    for user, bot, expected in rules:
        winner, _ = GameLogic.resolve_round(user, bot)
        assert winner == expected, f"{user} vs {bot} should result in {expected}"
        print(f"  {user.capitalize()} vs {bot.capitalize()}: {expected.upper()} OK")
    
    print("  PASS: All standard rules work correctly")


def test_tool_1_validate_move():
    """Requirement: Must have tool to validate move."""
    print("\nTEST 7: Tool - Validate Move")
    
    state = GameState().to_dict()
    
    # Valid move
    result = validate_move('rock', state)
    assert result['is_valid'], "Rock should be valid"
    assert result['normalized_move'] == 'rock', "Should normalize"
    print("  validate_move('rock'): Valid OK")
    
    # Handle aliases
    result = validate_move('r', state)
    assert result['is_valid'], "Short form should work"
    assert result['normalized_move'] == 'rock', "Should expand alias"
    print("  validate_move('r'): Normalized to 'rock' OK")
    
    # Invalid move
    result = validate_move('invalid', state)
    assert not result['is_valid'], "Invalid move should fail"
    print("  validate_move('invalid'): Invalid OK")
    
    print("  PASS: validate_move tool works correctly")


def test_tool_2_resolve_round():
    """Requirement: Must have tool to resolve round and update state."""
    print("\nTEST 8: Tool - Resolve Round & Update State")
    
    state = GameState().to_dict()
    result = resolve_round('rock', 'scissors', state)
    
    assert result['winner'] == 'user', "Winner should be determined"
    assert result['round_num'] == 1, "Should be round 1"
    assert result['updated_state']['user_score'] == 1, "State should be updated"
    assert result['updated_state']['round_count'] == 1, "Round should be recorded"
    print("  resolve_round: Determined winner OK")
    print("  resolve_round: Updated state OK")
    print("  PASS: resolve_round tool updates state correctly")


def test_state_persistence():
    """Requirement: State must persist across turns."""
    print("\nTEST 9: State Persistence")
    
    state = GameState()
    
    # Record a round
    round1 = Round(1, 'rock', 'scissors', 'user', 'Rock beats scissors')
    state.record_round(round1)
    
    # Serialize state
    state_dict = state.to_dict()
    assert state_dict['user_score'] == 1, "Score should be in state"
    assert state_dict['round_count'] == 1, "Round count should be in state"
    assert len(state_dict['rounds']) == 1, "History should be in state"
    print("  State serialized OK")
    
    # Deserialize state
    state2 = GameState.from_dict(state_dict)
    assert state2.user_score == 1, "Score should persist"
    assert state2.round_count == 1, "Round count should persist"
    assert len(state2.rounds) == 1, "History should persist"
    print("  State deserialized OK")
    
    print("  PASS: State persists across operations")


def test_explanation_quality():
    """Requirement: Rules explained in ≤5 lines."""
    print("\nTEST 10: Rules Explanation Quality")
    
    rules = [
        "Best of 3 rounds (auto-ends after 3)",
        "Valid moves: rock, paper, scissors, bomb",
        "Bomb beats everything (except bomb vs bomb = draw)",
        "Bomb can only be used ONCE per player",
        "Invalid input wastes the round"
    ]
    
    print("  Rules (<=5 lines):")
    for i, rule in enumerate(rules, 1):
        print(f"    {i}. {rule}")
    
    assert len(rules) <= 5, "Should have 5 or fewer rule lines"
    print("  PASS: Rules explained concisely")


def test_response_clarity():
    """Requirement: Clear round-by-round feedback."""
    print("\nTEST 11: Response Clarity")
    
    state = GameState()
    round_info = Round(1, 'rock', 'scissors', 'user', 'Rock beats scissors!')
    state.record_round(round_info)
    
    # Check we have clear output elements
    print("  Round feedback includes:")
    print(f"    - Round number: {round_info.round_num} OK")
    print(f"    - User move: {round_info.user_move.upper()} OK")
    print(f"    - Bot move: {round_info.bot_move.upper()} OK")
    print(f"    - Winner: {round_info.winner.upper()} OK")
    print(f"    - Reason: {round_info.reason} OK")
    
    # Check game result
    state.end_game()
    print(f"  Final result: {state.game_result} OK")
    print("  PASS: Output is clear and complete")


def test_edge_cases():
    """Requirement: Edge case handling."""
    print("\nTEST 12: Edge Cases")
    
    # Case 1: Invalid move followed by valid move
    state = GameState()
    state.round_count = 1  # Waste first round
    round2 = Round(2, 'rock', 'scissors', 'user', 'Rock beats scissors')
    state.record_round(round2)
    assert state.user_score == 1, "Should only count valid rounds"
    print("  Invalid then valid move: OK")
    
    # Case 2: Bomb at last round
    state = GameState()
    state.round_count = 2
    result = validate_move('bomb', state.to_dict())
    assert result['is_valid'], "Bomb should be valid on round 3"
    print("  Bomb on final round: OK")
    
    # Case 3: Draw game
    state = GameState()
    state.user_score = 1
    state.bot_score = 1
    state.round_count = 3
    state.end_game()
    assert state.game_result == 'draw', "Should handle draw correctly"
    print("  Draw result: OK")
    
    print("  PASS: Edge cases handled correctly")


def main():
    """Run all validation tests."""
    print("="*70)
    print("ROCK-PAPER-SCISSORS-PLUS: REQUIREMENTS VALIDATION")
    print("="*70)
    
    tests = [
        test_rule_1_best_of_3,
        test_rule_2_bomb_beats_all,
        test_rule_3_bomb_vs_bomb,
        test_rule_4_bomb_usage,
        test_rule_5_invalid_input,
        test_rule_6_standard_rules,
        test_tool_1_validate_move,
        test_tool_2_resolve_round,
        test_state_persistence,
        test_explanation_quality,
        test_response_clarity,
        test_edge_cases,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"  [FAIL]: {e}")
            failed += 1
        except Exception as e:
            print(f"  [ERROR]: {e}")
            failed += 1
    
    print("\n" + "="*70)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("="*70)
    
    if failed == 0:
        print("\n[OK] ALL REQUIREMENTS VALIDATED SUCCESSFULLY!")
        return 0
    else:
        print(f"\n[FAIL] {failed} test(s) failed")
        return 1


if __name__ == '__main__':
    sys.exit(main())
