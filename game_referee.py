"""
CLI Game Loop for Rock-Paper-Scissors-Plus.
Simplified version that can run without complex ADK orchestration.
"""

import json
from typing import Optional
from game_state import GameState, GameLogic, Round


class GameReferee:
    """Manages the game loop and referee logic."""
    
    def __init__(self):
        self.state = GameState()
    
    def display_rules(self):
        """Display game rules (≤5 lines)."""
        print("\n" + "="*60)
        print("🎮 ROCK-PAPER-SCISSORS-PLUS")
        print("="*60)
        print("\n📋 RULES:")
        print("  • Best of 3 rounds")
        print("  • Valid moves: rock, paper, scissors, bomb")
        print("  • Bomb beats everything (except bomb vs bomb = draw)")
        print("  • Bomb can only be used ONCE per player")
        print("  • Invalid input wastes the round\n")
    
    def handle_round(self, user_input: str) -> bool:
        """
        Process one round.
        Returns True if game should continue, False if game over.
        """
        # Validate move
        normalized_move = GameLogic.normalize_move(user_input)
        
        if normalized_move is None:
            print("❌ Invalid move! Valid moves: rock, paper, scissors, bomb")
            # Waste the round with invalid attempt
            self.state.round_count += 1
            if self.state.round_count >= 3:
                self.state.end_game()
                return False
            return True
        
        if normalized_move == 'bomb' and self.state.user_bomb_used:
            print("⚠️  Bomb already used! Choose rock, paper, or scissors.")
            # Waste the round with invalid attempt
            self.state.round_count += 1
            if self.state.round_count >= 3:
                self.state.end_game()
                return False
            return True
        
        # Get bot move
        bot_move = GameLogic.get_bot_move(self.state)
        
        # Resolve round
        winner, reason = GameLogic.resolve_round(normalized_move, bot_move)
        
        # Create round record
        round_num = self.state.round_count + 1
        round_info = Round(
            round_num=round_num,
            user_move=normalized_move,
            bot_move=bot_move,
            winner=winner,
            reason=reason
        )
        
        # Record round
        self.state.record_round(round_info)
        
        # Display round result
        self._display_round_result(round_info)
        
        return not self.state.game_over
    
    def _display_round_result(self, round_info: Round):
        """Display round result clearly."""
        print(f"\n🔄 **ROUND {round_info.round_num} RESULT**")
        print(f"  You:  {round_info.user_move.upper()}")
        print(f"  Bot:  {round_info.bot_move.upper()}")
        print(f"  → {round_info.reason}")
        
        if round_info.winner == 'user':
            print(f"  🎉 YOU WIN THIS ROUND!")
        elif round_info.winner == 'bot':
            print(f"  🤖 BOT WINS THIS ROUND!")
        else:
            print(f"  🤝 DRAW!")
        
        self._display_score()
    
    def _display_score(self):
        """Display current score."""
        print(f"\n📊 Score: You {self.state.user_score} - {self.state.bot_score} Bot")
        print(f"   Progress: Round {self.state.round_count}/3")
    
    def display_game_end(self):
        """Display final game result."""
        print("\n" + "="*60)
        print("🏁 GAME OVER - FINAL RESULTS")
        print("="*60)
        
        print(f"\nFinal Score: You {self.state.user_score} - {self.state.bot_score} Bot\n")
        
        print("🎯 Round Summary:")
        for r in self.state.rounds:
            result = "✓ WIN" if r.winner == 'user' else ("✗ LOSS" if r.winner == 'bot' else "- DRAW")
            print(f"  Round {r.round_num}: {r.user_move.upper():10} vs {r.bot_move.upper():10} → {result}")
        
        print("\n" + "-"*60)
        if self.state.game_result == 'user_wins':
            print("🏆 YOU WIN THE GAME! Congratulations!")
        elif self.state.game_result == 'bot_wins':
            print("🤖 BOT WINS THE GAME! Better luck next time!")
        else:
            print("🤝 DRAW! Well matched!")
        print("-"*60 + "\n")
    
    def run(self):
        """Main game loop."""
        self.display_rules()
        
        while not self.state.game_over:
            print(f"\n--- Round {self.state.round_count + 1} of 3 ---")
            user_move = input("Your move (rock/paper/scissors/bomb): ").strip()
            
            if not user_move:
                print("Please enter a move!")
                continue
            
            if not self.handle_round(user_move):
                break
        
        self.display_game_end()


def main():
    """Entry point."""
    referee = GameReferee()
    referee.run()


if __name__ == '__main__':
    main()
