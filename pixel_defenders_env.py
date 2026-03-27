# pixel_defenders_env.py
# Gymnasium environment wrapper for the Pixel Defenders Puzzle engine (Endless Mode)

import gymnasium as gym
from gymnasium import spaces
import numpy as np
import sys
import os

# Add parent dir so we can import core modules
sys.path.insert(0, os.path.dirname(__file__))

from core.engine import GameEngine
from core.constants import V_UNDERTHEHOOD, UnitTypes, LineageTypes
from core.units_data import UnitsData
from core.protectee import Protectee


class PixelDefendersEnv(gym.Env):
    """
    Gymnasium environment for Pixel Defenders Puzzle - Endless Mode.
    
    Observation (44 float32 values):
        [0-35]  Board 6x6 flattened (kind_id per cell, 0 = empty)
        [36]    Current drop piece (kind_id)
        [37]    Storage piece (kind_id, 0 = empty)
        [38]    VIP HP
        [39]    VIP position X
        [40]    VIP position Y  
        [41]    Current turn number
        [42]    Action points remaining (shop_purchases_left)
        [43]    Can undo? (0 or 1)
    
    Actions (Discrete 43):
        0-35:   Place piece at cell (x = action % 6, y = action // 6)
        36:     Swap storage
        37:     Undo last move
        38:     Scare VIP (spend 1 action point)
        39-42:  Buy shop item 0-3 (Mega, Anti, Rock, Tree)
    """
    
    metadata = {"render_modes": ["human"], "render_fps": 4}
    
    # Maximum number of consecutive invalid actions before force-terminating
    MAX_INVALID_ACTIONS = 10
    
    def __init__(self, render_mode=None, core_gameplay_only=True):
        super().__init__()
        
        self.render_mode = render_mode
        self.core_gameplay_only = core_gameplay_only
        
        # Observation space: 2095 float32 values (One-Hot Encoded)
        self.observation_space = spaces.Box(
            low=0.0,
            high=1.0,  
            shape=(2095,),
            dtype=np.float32
        )
        
        # Action space: 43 discrete actions
        # 0-35: place at cell, 36: swap, 37: undo, 38: scare, 39-42: buy shop
        self.action_space = spaces.Discrete(43)
        
        self.engine = None
        self._consecutive_invalid = 0
        self.last_action = -1
        self._swapped_this_turn = False
        self._actions_since_merge = 0
        self._max_score_so_far = 0
        self._actions_without_progress = 0
        
    def reset(self, seed=None, options=None):
        """Reset the game and return initial observation."""
        super().reset(seed=seed)
        
        self.engine = GameEngine(seed=seed)
        self._consecutive_invalid = 0
        self.last_action = -1
        self._swapped_this_turn = False
        self._actions_since_merge = 0
        self._max_score_so_far = 0
        self._actions_without_progress = 0
        
        obs = self._get_obs()
        info = {}
        return obs, info
    
    def step(self, action):
        """Execute one action and return (obs, reward, terminated, truncated, info)."""
        prev_score = self.engine.score
        success = False
        info = {}
        shaping_reward = 0.0
        
        if action <= 35:
            # Place piece at board position
            x = action % 6
            y = action // 6
            
            drop_kind = -1
            if self.engine.current_drop is not None:
                drop_kind = getattr(self.engine.current_drop, 'kind_id', -1)
                
            success = self.engine.place_drop(x, y)
            
            if success and drop_kind != -1:
                drop_lineage = UnitsData.registry.get(drop_kind, {}).get("lineage", LineageTypes.NONE)
                if drop_lineage != LineageTypes.NONE:
                    # Check neighbors *after* placing. If it didn't merge, pieces are still there.
                    # If it merged, score is huge anyway.
                    for occ in self.engine.board.get_adjacent_units(x, y):
                        if not isinstance(occ, Protectee):
                            registry_entry = UnitsData.registry.get(occ.kind_id, {})
                            n_lineage = registry_entry.get("lineage")
                            n_tier = registry_entry.get("tier", 1)  # Default to tier 1
                            if n_lineage == drop_lineage:
                                # Prioritize clustering higher tier pieces
                                shaping_reward += 1.5 * n_tier
            
        elif action == 36:
            # Swap storage
            self.engine.swap_storage()
            success = True
            self._swapped_this_turn = True
            
        elif action == 37:
            # Undo
            success = self.engine.undo()
            
        elif action == 38:
            # Scare VIP
            if self.engine.protectees:
                vip = self.engine.protectees[0]
                if not vip.is_killed:
                    success = self.engine.scare_vip_at(vip.x, vip.y)
                    
        elif 39 <= action <= 42:
            # Buy shop item (0-3)
            shop_idx = action - 39
            success = self.engine.buy_shop_item(shop_idx)
        
        # Reset flags if turn advanced
        if action <= 35 and success:
            self._swapped_this_turn = False
            
        if not success:
            # Invalid action: small penalty, no turn advancement
            self._consecutive_invalid += 1
            info["invalid"] = True
            
            # Force terminate if agent keeps making invalid moves (stuck)
            if self._consecutive_invalid >= self.MAX_INVALID_ACTIONS:
                return self._get_obs(), -10.0, True, False, info
            
            return self._get_obs(), -1.0, False, False, info
        
        # Valid action: reset invalid counter
        self._consecutive_invalid = 0
        self.last_action = action
        self._actions_since_merge += 1
        
        # Reward = score delta + shaping
        score_delta = float(self.engine.score - prev_score)
        reward = score_delta + shaping_reward
        
        # Only true merges give > 50 points. A normal drop is 10.
        if score_delta >= 50.0:
            self._actions_since_merge = 0
            
        # Step penalty to discourage infinite loops and encourage progress
        reward -= 0.01
        
        # Penalize non-placement actions to discourage "cowardly" loops
        if action == 36: # Swap
            reward -= 0.5
        elif action == 37: # Undo
            reward -= 10.0
        elif action >= 38: # Scare / Shop
            reward -= 0.2
        
        # Game over conditions: VIP dead or board full with no valid moves
        terminated = self.engine.game_over
        
        # User requested BULLETPROOF anti-loop:
        # If the score doesn't strictly surpass our highest historical score within 10 actions, GAME OVER.
        # This completely destroys any oscillating Place/Undo loops since Undo drops the score.
        truncated = False
        if self.engine.score > self._max_score_so_far:
            self._max_score_so_far = self.engine.score
            self._actions_without_progress = 0
        else:
            self._actions_without_progress += 1
            
        if self._actions_without_progress >= 10:
            truncated = True
            reward -= 50.0  # Heavy penalty for stagnating
            
        if terminated or truncated:
            # Inject real score for the SB3 Custom Logger to read
            info["final_score"] = self.engine.score
            
        # Natively scale reward to keep neural networks stable (e.g. 300 points -> 3.0)
        reward = reward / 100.0
        
        return self._get_obs(), reward, terminated, truncated, info
    
    def _get_obs(self):
        """Build the 2095-element one-hot observation vector from current game state."""
        obs = np.zeros(2095, dtype=np.float32)
        idx = 0
        
        # [0-1979] Board state (36 cells * 55 features)
        for y in range(6):
            for x in range(6):
                tile = self.engine.board.get_tile(x, y)
                if tile is None or tile.is_free():
                    obs[idx + 0] = 1.0 # 0 means empty
                else:
                    occ = tile.occupant
                    if isinstance(occ, Protectee):
                        obs[idx + 54] = 1.0 # VIP marker
                    else:
                        kid = int(occ.kind_id)
                        if 1 <= kid <= 53:
                            obs[idx + kid] = 1.0
                idx += 55
        
        # [1980-2034] Current drop piece
        if self.engine.current_drop is None:
            obs[idx + 0] = 1.0
        else:
            kid = int(getattr(self.engine.current_drop, 'kind_id', 0))
            if 1 <= kid <= 53:
                obs[idx + kid] = 1.0
            elif isinstance(self.engine.current_drop, Protectee):
                obs[idx + 54] = 1.0
        idx += 55
        
        # [2035-2089] Storage piece
        storage = self.engine.board.storage_slot
        if storage is None or storage.occupant is None:
            obs[idx + 0] = 1.0
        else:
            kid = int(getattr(storage.occupant, 'kind_id', 0))
            if 1 <= kid <= 53:
                obs[idx + kid] = 1.0
            elif isinstance(storage.occupant, Protectee):
                obs[idx + 54] = 1.0
        idx += 55
        
        # [2090] VIP HP (normalized 0-8 max -> 0-1)
        if self.engine.protectees:
            vip = self.engine.protectees[0]
            obs[idx + 0] = float(vip.hp) / 8.0 if not vip.is_killed else 0.0
            # [2091-2092] VIP position (normalized 0-5 -> 0-1)
            obs[idx + 1] = float(vip.x) / 5.0
            obs[idx + 2] = float(vip.y) / 5.0
        idx += 3
        
        # [2093] Action points (normalized 0-5 -> 0-1)
        obs[idx + 0] = float(self.engine.shop_purchases_left) / 5.0
        idx += 1
        
        # [2094] Can undo
        obs[idx + 0] = 1.0 if self.engine.can_undo else 0.0
        
        return obs
    
    def action_masks(self):
        """
        Return a boolean mask of valid actions (length 43).
        Used by MaskablePPO from sb3-contrib.
        """
        mask = np.zeros(43, dtype=bool)
        
        if self.engine.game_over:
            return mask  # No valid actions when game is over
        
        drop = self.engine.current_drop
        if drop is None:
            return mask
        
        is_antipixel = getattr(drop, 'kind_id', -1) == 43 # UnitsData.PX_ANTI is 43
        
        # Actions 0-35: place piece at board cell
        for action_id in range(36):
            x = action_id % 6
            y = action_id // 6
            
            # Check forbidden undo tiles
            if (x, y) in self.engine.forbidden_undo_tiles:
                continue
            
            tile = self.engine.board.get_tile(x, y)
            if tile is None:
                continue
                
            if is_antipixel:
                # Antipixel: can only target occupied non-VIP cells
                if not tile.is_free() and not isinstance(tile.occupant, Protectee):
                    mask[action_id] = True
            else:
                # Normal piece: can only go on empty cells
                if tile.is_free():
                    mask[action_id] = True
        
        if self.core_gameplay_only:
            return mask
            
        # Action 36: swap storage (avoid infinite swaps per turn)
        mask[36] = not getattr(self, "_swapped_this_turn", False)
        
        # Action 37: undo (only if can_undo is True and not immediate re-undo)
        mask[37] = self.engine.can_undo and (self.last_action != 37)
        
        # Action 38: scare VIP (avoid infinite scare loops)
        if self.engine.shop_purchases_left > 0 and self.engine.protectees and (self.last_action != 38):
            vip = self.engine.protectees[0]
            if not vip.is_killed:
                # Check if VIP has free adjacent tiles
                free_adj = vip.get_free_surrounding_tiles(self.engine.board)
                if len(free_adj) > 0:
                    mask[38] = True
        
        # Actions 39-42: buy shop items (needs action points)
        if self.engine.shop_purchases_left > 0:
            for i in range(4):
                if i < len(self.engine.shop_items):
                    mask[39 + i] = True
        
        return mask
    
    def render(self):
        """Optional rendering (for human observation mode)."""
        if self.render_mode == "human":
            self.engine.debug_print_state()
