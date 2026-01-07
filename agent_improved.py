"""
Improved Agent for Rock-Paper-Scissors-Plus using Google Generative AI ADK.
Better handling of tool orchestration and state management.
"""

import google.generativeai as genai
import json
import os
from typing import Optional, Any
from game_state import GameState
import adk_tools


class GameRefereeAgent:
    """AI agent for game refereeing using Google Generative AI."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the agent with Google API key."""
        if api_key is None:
            api_key = os.getenv('GOOGLE_API_KEY')
        
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY environment variable not set. "
                "Please set it or pass api_key parameter."
            )
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        self.current_state = GameState()
        self.conversation_history = []
        self.tools = self._define_tools()
    
    def _define_tools(self) -> list:
        """Define ADK tools with schemas."""
        return [
            {
                'type': 'function',
                'function': {
                    'name': 'validate_move',
                    'description': 'Validate a user move. Checks if move is valid and handles bomb usage constraints.',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'move': {
                                'type': 'string',
                                'description': 'The user\'s move (rock, paper, scissors, bomb, or variations)'
                            },
                            'game_state_dict': {
                                'type': 'object',
                                'description': 'Current game state as a dictionary',
                                'properties': {
                                    'round_count': {'type': 'integer'},
                                    'user_score': {'type': 'integer'},
                                    'bot_score': {'type': 'integer'},
                                    'user_bomb_used': {'type': 'boolean'},
                                    'bot_bomb_used': {'type': 'boolean'},
                                    'game_over': {'type': 'boolean'},
                                    'game_result': {'type': ['string', 'null']},
                                    'rounds': {'type': 'array'}
                                }
                            }
                        },
                        'required': ['move', 'game_state_dict']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'resolve_round',
                    'description': 'Resolve a round by determining winner and updating game state.',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'user_move': {
                                'type': 'string',
                                'description': 'Validated user move'
                            },
                            'bot_move': {
                                'type': 'string',
                                'description': 'Bot\'s move'
                            },
                            'game_state_dict': {
                                'type': 'object',
                                'description': 'Current game state'
                            }
                        },
                        'required': ['user_move', 'bot_move', 'game_state_dict']
                    }
                }
            },
            {
                'type': 'function',
                'function': {
                    'name': 'get_bot_move',
                    'description': 'Get the bot\'s move for the current round based on strategy.',
                    'parameters': {
                        'type': 'object',
                        'properties': {
                            'game_state_dict': {
                                'type': 'object',
                                'description': 'Current game state'
                            }
                        },
                        'required': ['game_state_dict']
                    }
                }
            }
        ]
    
    def _execute_tool(self, tool_name: str, args: dict) -> dict:
        """Execute a tool call."""
        game_state_dict = self.current_state.to_dict()
        
        if tool_name == 'validate_move':
            return adk_tools.validate_move(args['move'], game_state_dict)
        elif tool_name == 'resolve_round':
            return adk_tools.resolve_round(
                args['user_move'],
                args['bot_move'],
                game_state_dict
            )
        elif tool_name == 'get_bot_move':
            return adk_tools.get_bot_move(game_state_dict)
        else:
            return {'error': f'Unknown tool: {tool_name}'}
    
    def start_game(self) -> str:
        """Start the game and return initial message."""
        system_prompt = """You are an AI Game Referee for Rock-Paper-Scissors-Plus.

GAME RULES (brief, ≤5 lines):
- Best of 3 rounds (auto-ends after 3)
- Moves: rock, paper, scissors, bomb
- Bomb beats all except bomb (bomb vs bomb = draw)
- Bomb can be used ONCE per player
- Invalid input wastes the round

YOUR RESPONSIBILITIES:
1. Welcome and explain rules briefly
2. Ask for user's move
3. Process rounds: validate → get bot move → resolve → show results
4. Track score and auto-end after 3 rounds
5. Show final result

IMPORTANT:
- Always use tools for validation and resolution
- Update game state via tools
- Never lie about rules or state
- Keep responses concise and clear

Let's start!"""
        
        self.conversation_history.append({
            'role': 'user',
            'parts': [system_prompt]
        })
        
        response = self.model.generate_content(
            self.conversation_history,
            tools=self.tools,
            tool_choice='auto'
        )
        
        return self._process_response(response)
    
    def process_user_move(self, user_input: str) -> tuple[str, bool]:
        """
        Process user move and return (response, game_over).
        """
        self.conversation_history.append({
            'role': 'user',
            'parts': [f"My move is: {user_input}"]
        })
        
        response = self.model.generate_content(
            self.conversation_history,
            tools=self.tools,
            tool_choice='auto'
        )
        
        response_text = self._process_response(response)
        return response_text, self.current_state.game_over
    
    def _process_response(self, response: Any) -> str:
        """Process model response and execute tools if needed."""
        messages = []
        
        for part in response.parts:
            if hasattr(part, 'text') and part.text:
                messages.append(part.text)
            elif hasattr(part, 'function_call'):
                # Execute tool
                tool_result = self._execute_tool(
                    part.function_call.name,
                    part.function_call.args
                )
                
                # Update state if resolve_round was called
                if part.function_call.name == 'resolve_round':
                    self.current_state = GameState.from_dict(tool_result['updated_state'])
                
                # Add to conversation for model context
                self.conversation_history.append({
                    'role': 'model',
                    'parts': [part]
                })
                
                self.conversation_history.append({
                    'role': 'user',
                    'parts': [{
                        'function_response': {
                            'name': part.function_call.name,
                            'response': tool_result
                        }
                    }]
                })
                
                # Get follow-up response
                follow_up = self.model.generate_content(
                    self.conversation_history,
                    tools=self.tools,
                    tool_choice='auto'
                )
                
                # Recursively process follow-up
                messages.append(self._process_response(follow_up))
        
        if not messages:
            return ""
        
        # Add current response to history
        self.conversation_history.append({
            'role': 'model',
            'parts': [part for part in response.parts]
        })
        
        return '\n'.join(messages).strip()
    
    def run(self):
        """Run the game loop."""
        print("\n" + "="*60)
        print("🎮 ROCK-PAPER-SCISSORS-PLUS (AI Referee)")
        print("="*60 + "\n")
        
        # Start game
        initial_message = self.start_game()
        print(initial_message)
        
        # Game loop
        while not self.current_state.game_over:
            try:
                user_move = input("\n→ Your move: ").strip()
                if not user_move:
                    print("Please enter a move!")
                    continue
                
                response, game_over = self.process_user_move(user_move)
                print(response)
                
                if game_over:
                    break
            
            except KeyboardInterrupt:
                print("\n\nGame interrupted.")
                break
            except Exception as e:
                print(f"Error: {e}")
                print("Please try again.")
        
        print("\n" + "="*60)
        print("Game Over")
        print("="*60 + "\n")


def main():
    """Entry point."""
    try:
        agent = GameRefereeAgent()
        agent.run()
    except ValueError as e:
        print(f"Error: {e}")
        print("\nTo use the agent version:")
        print("1. Get a Google API key from https://makersuite.google.com/app/apikey")
        print("2. Set environment variable: set GOOGLE_API_KEY=your_key")
        print("3. Run this script again")
        print("\nAlternatively, use the CLI version: python game_referee.py")


if __name__ == '__main__':
    main()
