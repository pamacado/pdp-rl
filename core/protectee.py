# pdp_emulator/core/protectee.py

import random
from .constants import V_UNDERTHEHOOD
from .units_data import UnitsData

class ProtecteeData:
    registry = {}
    
    # Kinds extracted from AS3 ProtecteesData and UnitsData
    PRINCESS = 100 # Example IDs
    QUEEN = 101
    
    @classmethod
    def register(cls, kind_id, base_hp):
        cls.registry[kind_id] = {
            "baseHp": base_hp
        }
        
    @classmethod
    def get_base_hp(cls, kind_id):
        if kind_id in cls.registry:
            return cls.registry[kind_id]["baseHp"]
        return V_UNDERTHEHOOD.em_protshp # Fallback for Endless Mode

# Register base protectees (Placeholder IDs for now)
ProtecteeData.register(ProtecteeData.PRINCESS, 8)
ProtecteeData.register(ProtecteeData.QUEEN, 8)

class Protectee:
    MOVEMENT_STATIC = 1
    MOVEMENT_MOVED = 2
    MOVEMENT_TRAPPED = 3

    def __init__(self, kind_id, x, y):
        self.kind_id = kind_id
        self.x = x
        self.y = y
        
        # In Endless Mode, HP is forced to 8
        self.hp_orig = V_UNDERTHEHOOD.em_protshp
        self.hp = self.hp_orig
        
        self.movement_status = self.MOVEMENT_STATIC
        self.is_killed = False
        
        # Movement probabilities
        self.base_movement_probability = 70 # V_UNDERTHEHOOD.protectee_mv_prob_default
        self.max_movement_probability = 96  # V_UNDERTHEHOOD.protectee_mv_prob_max

    @property
    def movement_probability(self):
        # We don't have tar/celerity buffs active in base logic right now
        return min(self.base_movement_probability, self.max_movement_probability)

    def get_free_surrounding_tiles(self, board):
        # Returns list of tuples (x, y) 
        free_tiles = []
        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        
        for dx, dy in directions:
            target_x = self.x + dx
            target_y = self.y + dy
            tile = board.get_tile(target_x, target_y)
            # Must be a valid tile inside the 6x6 board, and free
            if tile and tile.is_free() and target_x < V_UNDERTHEHOOD.unitboard_tiles_w and target_y < V_UNDERTHEHOOD.unitboard_tiles_h:
                free_tiles.append((target_x, target_y))
                
        return free_tiles

    def alter_hp(self, amount, damage=True):
        if self.is_killed: return
        
        if damage:
            self.hp -= amount
            if self.hp <= 0:
                self.hp = 0
                self.is_killed = True
        else:
            self.hp += amount
            if self.hp > self.hp_orig:
                self.hp = self.hp_orig

    def effect_cure(self, amount):
        self.alter_hp(amount, damage=False)

    def do_movement_activity(self, board, force=False):
        """
        Called once per global turn. Protectee attempts to move randomly.
        Takes damage if trapped.
        """
        if self.is_killed:
            return
            
        self.movement_status = self.MOVEMENT_STATIC
        
        # Chance to move
        if not force:
            roll = random.randint(1, 100)
            if roll > self.movement_probability:
                return
                
        free_tiles = self.get_free_surrounding_tiles(board)
        
        if len(free_tiles) == 0:
            # Trapped!
            self.movement_status = self.MOVEMENT_TRAPPED
            # Take 1 damage in Endless Mode
            self.alter_hp(1, damage=True)
        else:
            # Pick random free tile and move
            chosen_tile = random.choice(free_tiles)
            
            # Update board occupancy
            old_tile = board.get_tile(self.x, self.y)
            new_tile = board.get_tile(chosen_tile[0], chosen_tile[1])
            
            old_tile.occupant = None
            new_tile.occupant = self
            
            self.x = chosen_tile[0]
            self.y = chosen_tile[1]
            
            self.movement_status = self.MOVEMENT_MOVED
