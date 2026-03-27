# pdp_emulator/core/board.py

from .constants import V_UNDERTHEHOOD, UnitTypes, LineageTypes
from .units_data import UnitsData

class Tile:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.occupant = None # Will hold Unit instances

    def is_free(self):
        return self.occupant is None
        
    def __repr__(self):
        if self.is_free():
            return "[_]"
        return f"[{self.occupant.kind_id}]"

class Board:
    def __init__(self):
        self.width = V_UNDERTHEHOOD.unitboard_tiles_w
        self.height = V_UNDERTHEHOOD.unitboard_tiles_h
        
        # 6x6 grid
        self.grid = [[Tile(x, y) for x in range(self.width)] for y in range(self.height)]
        
        # Storage slot (X=5, Y=-1)
        self.storage_slot = Tile(V_UNDERTHEHOOD.unitboard_storage_x, V_UNDERTHEHOOD.unitboard_storage_y)
        
        # Extra lists for fast querying
        self.units = []       # All active units on board (including storage)
        self.obstacles = []   # All obstacles
        
    def get_tile(self, x, y):
        if x == V_UNDERTHEHOOD.unitboard_storage_x and y == V_UNDERTHEHOOD.unitboard_storage_y:
            return self.storage_slot
            
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
            
        return None

    def get_free_tiles(self):
        free_tiles = []
        for y in range(self.height):
            for x in range(self.width):
                if self.grid[y][x].is_free():
                    free_tiles.append(self.grid[y][x])
        return free_tiles

    def place_unit(self, unit, x, y):
        target_tile = self.get_tile(x, y)
        if target_tile and target_tile.is_free():
            target_tile.occupant = unit
            unit.x = x
            unit.y = y
            self.units.append(unit)
            
            unit_data = UnitsData.registry.get(unit.kind_id, {})
            if unit_data.get("type") == UnitTypes.OBSTACLE:
                self.obstacles.append(unit)
                
            return True
        return False
        
    def remove_unit(self, unit):
        if unit in self.units:
            self.units.remove(unit)
            
        if unit in self.obstacles:
            self.obstacles.remove(unit)
            
        target_tile = self.get_tile(unit.x, unit.y)
        if target_tile and target_tile.occupant == unit:
            target_tile.occupant = None
            
        unit.x = -1
        unit.y = -1
        
    def get_adjacent_units(self, x, y):
        # Only checks cardinal directions, ignores out of bounds / storage slot bounds
        adj_units = []
        directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        for dx, dy in directions:
            tile = self.get_tile(x + dx, y + dy)
            if tile and tile.occupant:
                adj_units.append(tile.occupant)
        return adj_units

    def debug_print(self):
        print(f"STORAGE: {self.storage_slot}")
        for row in self.grid:
            print("".join(str(tile) for tile in row))

class Unit:
    def __init__(self, kind_id):
        self.kind_id = kind_id
        self.x = -1
        self.y = -1
        
        # Pull data from registry
        reg_data = UnitsData.registry.get(kind_id, {})
        self.lineage = reg_data.get("lineage", LineageTypes.NONE)
        self.type = reg_data.get("type", UnitTypes.PIXEL)
        self.ups_to = reg_data.get("upsTo", -1)
        self.buff_type = reg_data.get("buffType", 0)
        
        # The internal engine logic considers level 4 units as Level 5
        self.level = UnitsData.get_lv_of(kind_id)
        
    def __repr__(self):
        reg_data = UnitsData.registry.get(self.kind_id, {})
        abbr = reg_data.get("abbr", str(self.kind_id))
        return f"Unit({abbr} at {self.x},{self.y})"
