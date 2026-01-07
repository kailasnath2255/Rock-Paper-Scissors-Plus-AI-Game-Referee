"""
Main Agent for Rock-Paper-Scissors-Plus Game Referee.
Uses Google Generative AI SDK with tool integration.
"""

import google.generativeai as genai
import json
import os
from typing import Optional
from game_state import GameState
import adk_tools


def configure_adk():
    """Configure Google Generative AI SDK."""
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable not set")
    genai.configure(api_key=api_key)


def create_game_referee_agent():
    """
    Create the game referee agent with tool definitions.
    Returns the agent (model with tools).
    """
    model = genai.GenerativeModel('gemini-2.0-flash')
    
    # Define tools for the agent
    tools = [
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
                            'description': 'Current game state as a dictionary'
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
    
    return model, tools


def run_game_referee(initial_game_state: GameState):
    """
    Main game loop using the agent.
    Handles conversation and state management.
    """
    configure_adk()
    model, tools = create_game_referee_agent()
    
    current_state = initial_game_state
    
    # Initial prompt to agent
    system_prompt = """You are an AI Game Referee for Rock-Paper-Scissors-Plus.

GAME RULES:
- Best of 3 rounds (auto-ends after 3 rounds)
- Valid moves: rock, paper, scissors, bomb
- bomb beats all moves (except bomb vs bomb = draw)
- bomb can only be used ONCE per player
- Invalid input wastes the round

YOUR ROLE:
1. Greet the user and explain rules (in ≤5 lines)
2. For each round:
   - Ask for their move
   - Use validate_move tool to check it
   - If invalid: inform user, waste the round (but still resolve with their invalid attempt as 'invalid')
   - If valid: Use get_bot_move to decide your move
   - Use resolve_round tool to determine winner
   - Show round results with clear feedback
3. After 3 rounds: Display final score and winner

IMPORTANT STATE MANAGEMENT:
- All state mutations MUST use tools (validate_move, resolve_round, get_bot_move)
- You will receive updated game_state after each tool call
- Track round count, score, bomb usage, and game-over status
- NEVER assume state - reference the tool outputs

CLARITY:
- Show round number, both moves, and outcome clearly
- Explain why each move won/lost
- For invalid moves, acknowledge and use the round
- At game end, show final score and clear winner

Current Game State:
""" + json.dumps(current_state.to_dict(), indent=2)
    
    conversation_history = [
        {
            'role': 'user',
            'parts': [system_prompt]
        }
    ]
    
    # Initial agent response (should explain rules and ask for first move)
    print("\n" + "="*60)
    print("🎮 ROCK-PAPER-SCISSORS-PLUS REFEREE")
    print("="*60)
    
    response = model.generate_content(
        conversation_history,
        tools=tools,
        tool_choice='auto'
    )
    
    # Process initial response
    assistant_message = {'role': 'model', 'parts': []}
    for part in response.parts:
        if hasattr(part, 'text') and part.text:
            print(part.text)
            assistant_message['parts'].append(part)
        elif part.function_call:
            # Handle function calls in initial response
            pass
    
    conversation_history.append(assistant_message)
    
    # Main game loop
    round_count = 0
    while round_count < 3:
        # Get user input
        user_input = input("\n→ Your move: ").strip()
        
        if not user_input:
            print("Please enter a valid move!")
            continue
        
        round_count += 1
        
        # Add user message
        conversation_history.append({
            'role': 'user',
            'parts': [f"My move is: {user_input}"]
        })
        
        # Agent processes move and determines round
        response = model.generate_content(
            conversation_history,
            tools=tools,
            tool_choice='auto'
        )
        
        # Process response and tool calls
        assistant_message = {'role': 'model', 'parts': []}
        
        for part in response.parts:
            if hasattr(part, 'text') and part.text:
                print(part.text)
                assistant_message['parts'].append(part)
            elif part.function_call:
                assistant_message['parts'].append(part)
                
                # Execute tool call
                tool_result = execute_tool_call(
                    part.function_call.name,
                    part.function_call.args,
                    current_state
                )
                
                # Update state if resolve_round was called
                if part.function_call.name == 'resolve_round':
                    current_state = GameState.from_dict(tool_result['updated_state'])
                
                conversation_history.append(assistant_message)
                
                # Add tool result
                conversation_history.append({
                    'role': 'user',
                    'parts': [
                        {
                            'function_response': {
                                'name': part.function_call.name,
                                'response': tool_result
                            }
                        }
                    ]
                })
                
                # Get follow-up response
                response = model.generate_content(
                    conversation_history,
                    tools=tools,
                    tool_choice='auto'
                )
                
                assistant_message = {'role': 'model', 'parts': []}
                for follow_part in response.parts:
                    if hasattr(follow_part, 'text') and follow_part.text:
                        print(follow_part.text)
                        assistant_message['parts'].append(follow_part)
                    elif follow_part.function_call:
                        assistant_message['parts'].append(follow_part)
        
        conversation_history.append(assistant_message)
        
        # Check if game is over
        if current_state.game_over:
            break
    
    print("\n" + "="*60)
    print("GAME OVER")
    print("="*60)


def execute_tool_call(tool_name: str, args: dict, current_state: GameState) -> dict:
    """Execute a tool call and return the result."""
    game_state_dict = current_state.to_dict()
    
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


def main():
    """Entry point."""
    initial_state = GameState()
    run_game_referee(initial_state)


if __name__ == '__main__':
    main()
