# pdp_emulator/core/unit_util.py

import random
from .constants import V_UNDERTHEHOOD, LineageTypes, UnitTypes
from .units_data import UnitsData

class UnitUtil:
    clone_last_lineage = False
    clone_last_lineage_again = False

    @staticmethod
    def _accumulated_obs_weight(live_data):
        # Flash: nested ternary - first >= 5 wins, then >= 7, etc.
        # The order in ActionScript is: <= 0 → 0, >= 5 → 10, >= 7 → 15, >= 9 → 20, >= 10 → 25, >= 11 → 32
        # Note: the ActionScript evaluates from >= 5 upward with nested ternaries
        # meaning the first match from the bottom wins (>= 11 is checked last as innermost)
        obs = live_data.obstacles_active
        if obs <= 0: return 0
        if obs >= 11: return 32
        if obs >= 10: return 25
        if obs >= 9: return 20
        if obs >= 7: return 15
        if obs >= 5: return 10
        return 0

    @staticmethod
    def _accumulated_mp_weight(free_tiles):
        if free_tiles <= 3: return 180
        if free_tiles <= 6: return 120
        if free_tiles <= 9: return 60
        return 0

    @staticmethod
    def _accumulated_ap_weight(free_tiles):
        if free_tiles <= 2: return 200
        if free_tiles <= 5: return 150
        if free_tiles <= 9: return 100
        if free_tiles <= 14: return 50
        return 0

    @classmethod
    def get_rnd_unit(cls, level, lineage=LineageTypes.NONE, live_data=None):
        if lineage == LineageTypes.NONE:
            pool = live_data.shuffle_lineages if live_data and live_data.shuffle_lineages else LineageTypes.all_for_am
            lineage = random.choice(pool)
        return UnitsData.lineages[lineage][level-1]
        
    @classmethod
    def get_rnd_obs(cls):
        return random.choice([UnitsData.ObsStg1_ROCK, UnitsData.ObsStg1_TREE])

    @classmethod
    def get_next_kind_by_weight(cls, live_data, board):
        forced_lineage = getattr(live_data, 'forced_lineage', LineageTypes.NONE)
        
        free_tiles = len(board.get_free_tiles())
        vip_count = len(getattr(board, 'protectees', [])) if hasattr(board, 'protectees') else 1
        free_tiles_flash = max(0, free_tiles - 1) if vip_count > 0 else free_tiles
        
        r1 = random.randint(0, 1000)
        
        # 1. Megapixel Check (Cumulative 0-35)
        if r1 <= V_UNDERTHEHOOD.weight_megapixel + cls._accumulated_mp_weight(free_tiles_flash):
            if live_data.last_megapixel_at <= 0:
                cls.clone_last_lineage = False
                cls.clone_last_lineage_again = False
                return UnitsData.PX_MEGA
            # If on cooldown, falls through to Antipixel / next checks

        # 2. Antipixel Check (Cumulative 35-70 normally)
        if r1 <= V_UNDERTHEHOOD.weight_antipixel + cls._accumulated_ap_weight(free_tiles_flash):
            if live_data.last_antipixel_at <= 0:
                cls.clone_last_lineage = False
                cls.clone_last_lineage_again = False
                if len(board.units) > 0:
                    return UnitsData.PX_ANTI
            # If Antipixel is on cooldown, the original game spawns a LV2 unit instead of falling through further
            cls.clone_last_lineage = False
            cls.clone_last_lineage_again = False
            return cls.get_rnd_unit(2, forced_lineage, live_data)

        # 3. Obstacle Check (Cumulative 70-120)
        if r1 <= V_UNDERTHEHOOD.weight_obstacle + cls._accumulated_obs_weight(live_data):
            cls.clone_last_lineage = False
            cls.clone_last_lineage_again = False
            return cls.get_rnd_obs()

        # 4. Clone last lineage check (Cumulative 120-700)
        if r1 <= V_UNDERTHEHOOD.weight_clonelastlineage:
            if cls.clone_last_lineage and live_data.last_lineage != LineageTypes.NONE:
                cls.clone_last_lineage = False
                cls.clone_last_lineage_again = True
                
                rsub = random.randint(0, 1000)
                lv = 1
                if rsub <= V_UNDERTHEHOOD.weight_lv_4 and live_data.has_any_active_from_lv(4): lv = 4
                elif rsub <= V_UNDERTHEHOOD.weight_lv_3 and live_data.has_any_active_from_lv(3): lv = 3
                elif rsub <= V_UNDERTHEHOOD.weight_lv_2: lv = 2
                
                lin = forced_lineage if forced_lineage != LineageTypes.NONE else live_data.last_lineage
                return UnitsData.lineages[lin][lv-1]

            elif cls.clone_last_lineage_again and live_data.last_lineage != LineageTypes.NONE:
                cls.clone_last_lineage_again = False
                rsub = random.randint(0, 1000)
                lv = 1
                if rsub <= V_UNDERTHEHOOD.weight_lv_4 and live_data.has_any_active_from_lv(4): lv = 4
                elif rsub <= V_UNDERTHEHOOD.weight_lv_3 and live_data.has_any_active_from_lv(3): lv = 3
                elif rsub <= V_UNDERTHEHOOD.weight_lv_2: lv = 2
                
                lin = forced_lineage if forced_lineage != LineageTypes.NONE else live_data.last_lineage
                return UnitsData.lineages[lin][lv-1]

        # 5. Natural selection (Not cloned) (Cumulative 700-1000, OR if clone skipped)
        cls.clone_last_lineage = True
        r_lv = random.randint(0, 1000)
        r2 = random.randint(0, 1000) <= V_UNDERTHEHOOD.weight_already_placed
        
        if r_lv <= V_UNDERTHEHOOD.weight_lv_4 and live_data.has_any_active_from_lv(4):
            if not r2: r2 = random.randint(0, 1000) < V_UNDERTHEHOOD.weight_already_placed_2ndChance
            if r2:
                placed = live_data.get_rnd_active_from_lv(4, forced_lineage)
                if placed != -1: return placed
            return cls.get_rnd_unit(4, forced_lineage, live_data)
            
        if r_lv <= V_UNDERTHEHOOD.weight_lv_3 and live_data.has_any_active_from_lv(3):
            if not r2: r2 = random.randint(0, 1000) < V_UNDERTHEHOOD.weight_already_placed_2ndChance
            if r2:
                placed = live_data.get_rnd_active_from_lv(3, forced_lineage)
                if placed != -1: return placed
            return cls.get_rnd_unit(3, forced_lineage, live_data)
            
        if r_lv <= V_UNDERTHEHOOD.weight_lv_2:
            if r2:
                placed = live_data.get_rnd_active_from_lv(2, forced_lineage)
                if placed != -1: return placed
            return cls.get_rnd_unit(2, forced_lineage, live_data)
            
        # Default Level 1
        if r2:
            placed = live_data.get_rnd_active_from_lv(1, forced_lineage)
            if placed != -1: return placed
        return cls.get_rnd_unit(1, forced_lineage, live_data)
