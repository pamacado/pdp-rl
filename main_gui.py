import os
import sys
import pygame
import argparse
import numpy as np
from core.engine import GameEngine
from core.constants import V_UNDERTHEHOOD
from gui.renderer import Renderer

def main():
    parser = argparse.ArgumentParser(description="Pixel Defenders Puzzle GUI")
    parser.add_argument("--ai", type=str, help="Path to trained RL model (.zip)")
    parser.add_argument("--record", type=str, help="Path to save recorded gameplay (.npz)")
    args = parser.parse_args()

    engine = GameEngine()
    renderer = Renderer(tile_size=80)
    
    # AI Setup
    model = None
    from pixel_defenders_env import PixelDefendersEnv
    env = PixelDefendersEnv()
    env.engine = engine # Link the env to our active engine

    if args.ai:
        print(f"Loading AI model from {args.ai}...")
        from sb3_contrib import MaskablePPO
        model = MaskablePPO.load(args.ai)
        print("AI Mode active: Press SPACE to let the AI take a turn.")

    # Recording data
    recorded_obs = []
    recorded_actions = []

    clock = pygame.time.Clock()
    running = True

    while running:
        # Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and model:
                    # AI Turn!
                    obs = env._get_obs()
                    mask = env.action_masks()
                    action, _states = model.predict(obs, action_masks=mask, deterministic=True)
                    
                    success = False
                    action_name = "unknown"
                    
                    # Map action back to engine calls
                    if action <= 35:
                        x, y = action % 6, action // 6
                        action_name = f"place_drop({x}, {y})"
                        success = engine.place_drop(x, y)
                    elif action == 36:
                        action_name = "swap_storage"
                        engine.swap_storage()
                        success = True
                    elif action == 37:
                        action_name = "undo"
                        success = engine.undo()
                    elif action == 38:
                        action_name = "scare_vip"
                        if engine.protectees:
                            success = engine.scare_vip_at(engine.protectees[0].x, engine.protectees[0].y)
                    elif 39 <= action <= 42:
                        idx = action - 39
                        action_name = f"buy_shop_item({idx})"
                        success = engine.buy_shop_item(idx)
                    
                    print(f"AI Turn {engine.total_turns}: Action {action} ({action_name}) -> Success: {success}")
                    env.last_action = action # Sync for next turn's mask
                    if engine.game_over:
                        print("GAME OVER detected by AI loop")

                # Manual actions for Human recording (and common shortcuts)
                if not model:
                    obs_before = env._get_obs()
                    action_idx = -1
                    if event.key == pygame.K_s: # Swap
                        engine.swap_storage()
                        action_idx = 36
                    elif event.key == pygame.K_u: # Undo
                        if engine.undo(): action_idx = 37
                    elif event.key == pygame.K_v: # Scare VIP
                        if engine.protectees:
                            if engine.scare_vip_at(engine.protectees[0].x, engine.protectees[0].y):
                                action_idx = 38
                    elif event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]:
                        shop_idx = event.key - pygame.K_1
                        if engine.buy_shop_item(shop_idx):
                            action_idx = 39 + shop_idx
                    
                    if action_idx != -1 and args.record:
                        recorded_obs.append(obs_before)
                        recorded_actions.append(action_idx)
                        print(f"RECORDED: Action {action_idx}")

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1 and not model: # Left click, human only
                    mouse_x, mouse_y = event.pos
                    obs_before = env._get_obs()
                    action_idx = -1
                    
                    # Convert mouse to grid coordinates
                    if renderer.margin_left <= mouse_x <= renderer.margin_left + renderer.cols * renderer.tile_size:
                        if renderer.margin_top <= mouse_y <= renderer.margin_top + renderer.rows * renderer.tile_size:
                            grid_x = (mouse_x - renderer.margin_left) // renderer.tile_size
                            grid_y = (mouse_y - renderer.margin_top) // renderer.tile_size
                            
                            # First, try to scare VIP
                            if engine.scare_vip_at(grid_x, grid_y):
                                print(f"Scared VIP at {grid_x}, {grid_y}")
                                action_idx = 38
                            elif engine.place_drop(grid_x, grid_y):
                                print(f"Placed unit at {grid_x}, {grid_y}")
                                action_idx = grid_y * 6 + grid_x
                                
                    # Check Storage Click
                    storage_x = renderer.margin_left + renderer.cols * renderer.tile_size + 20
                    storage_y = renderer.margin_top
                    if storage_x <= mouse_x <= storage_x + renderer.tile_size and storage_y <= mouse_y <= storage_y + renderer.tile_size:
                        engine.swap_storage()
                        print("Swapped storage")
                        action_idx = 36
                        
                    # Check Undo Click
                    undo_y = storage_y + renderer.tile_size + 20
                    if storage_x <= mouse_x <= storage_x + renderer.tile_size and undo_y <= mouse_y <= undo_y + 40:
                        if engine.undo():
                            print("Undo executed")
                            action_idx = 37
                            
                    # Check Shop Clicks
                    shop_start_y = undo_y + 60
                    for i in range(4):
                        btn_y = shop_start_y + i * 45
                        if storage_x <= mouse_x <= storage_x + renderer.tile_size and btn_y <= mouse_y <= btn_y + 40:
                            if engine.buy_shop_item(i):
                                print(f"Bought shop item {i}")
                                action_idx = 39 + i
                    
                    if action_idx != -1 and args.record:
                        recorded_obs.append(obs_before)
                        recorded_actions.append(action_idx)
                        print(f"RECORDED: Action {action_idx}")

        # Render Frame
        renderer.draw_state(engine)
        
        if engine.game_over:
            # Draw Game Over overlay
            go_surf = renderer.font_large.render("GAME OVER", True, (255, 0, 0))
            go_rect = go_surf.get_rect(center=(renderer.width//2, renderer.height//2))
            renderer.screen.blit(go_surf, go_rect)
            pygame.display.flip()
            pygame.time.wait(3000)
            running = False
            
        clock.tick(60)

    # Save recorded data on exit
    if args.record and recorded_obs:
        import numpy as np
        obs_array = np.array(recorded_obs, dtype=np.float32)
        actions_array = np.array(recorded_actions, dtype=np.int64)
        np.savez_compressed(args.record, obs=obs_array, actions=actions_array)
        print(f"--- GAMEPLAY RECORDED: {len(recorded_obs)} steps saved to {args.record} ---")

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
