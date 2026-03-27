# pdp_emulator/core/live_data.py

class LiveData:
    def __init__(self):
        # Lineage system
        self.shuffle_lineages = []
        self.last_lineage = 0
        self.forced_lineage = 0
        self.forced_lineage_turns = 0
        
        # Turn counters for item generation unlocking
        self.pxshuffle_tc = 0
        self.pxshuffle_index = 0
        
        # Tracking recent spawns to prevent spam
        self.last_megapixel_at = 0
        self.last_antipixel_at = 0
        
        # Board metrics (Mocked for now, will be linked to Board state)
        self.obstacles_active = 0
        self.active_levels = {
            1: False,
            2: False,
            3: False,
            4: False,
            5: False
        }
        
        # Active units by level list
        self.units_by_level = {
            1: [],
            2: [],
            3: [],
            4: [],
            5: []
        }

    def has_any_active_from_lv(self, level):
        return len(self.units_by_level.get(level, [])) > 0
        
    def get_rnd_active_from_lv(self, level, forced_lineage=0):
        # Simplified abstraction: returning a random active unit kind of the requested level
        import random
        pool = self.units_by_level.get(level, [])
        if not pool:
            return -1
            
        if forced_lineage != 0:
            filtered = [u for u in pool if u.lineage == forced_lineage]
            if not filtered:
                return -1
            pool = filtered
            
        return random.choice(pool).kind_id
