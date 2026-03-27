# pdp_emulator/main_cli.py
import sys
import os

# Create relative imports bridge
from core.engine import GameEngine

def run_cli_test():
    engine = GameEngine()
    
    print("Welcome to Endless Mode CLI Test")
    
    while not engine.game_over:
        engine.debug_print_state()
        
        cmd = input("Command (x y to place, 'q' to quit): ")
        if cmd.lower() == 'q':
            break
            
        parts = cmd.strip().split()
        if len(parts) == 2:
            try:
                x, y = int(parts[0]), int(parts[1])
                success = engine.place_drop(x, y)
                if not success:
                    print("Invalid placement!")
            except ValueError:
                print("Coordinates must be integers")
        else:
            print("Invalid input format")

if __name__ == "__main__":
    run_cli_test()
