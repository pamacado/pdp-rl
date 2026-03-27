# pdp_emulator/core/engine.py

from .constants import V_UNDERTHEHOOD, UnitTypes, LineageTypes, UnitEntityBuffTypes
from .units_data import UnitsData
from .board import Board, Unit, Tile
from .protectee import Protectee, ProtecteeData
from .live_data import LiveData
from .unit_util import UnitUtil
import random

class GameEngine:
    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)
            
        self.board = Board()
        self.live_data = LiveData()
        
        self.score = 0
        self.points_to_next_stock = V_UNDERTHEHOOD.em_points_req_for_stock
        
        self.total_turns = 1
        self.game_over = False
        self.can_undo = False
        
        self.protectees = []
        
        # Hand (next unit to place)
        self.current_drop = None
        
        # Shop / Stock items
        # The 4 original items available in Endless
        from .units_data import UnitsData
        self.shop_items = [
            UnitsData.PX_MEGA, 
            UnitsData.PX_ANTI, 
            UnitsData.ObsStg1_ROCK, 
            UnitsData.ObsStg1_TREE
        ]
        self.shop_purchases_left = 5
        
        self.undo_state_snapshot = None
        self.forbidden_undo_tiles = []
        self.init_endless_mode()

    def buy_shop_item(self, index):
        if self.shop_purchases_left <= 0:
            return False
            
        if index < 0 or index >= len(self.shop_items):
            return False
        
        item_id = self.shop_items[index]
        
        self.can_undo = False
        self.current_drop = Unit(item_id)
        self.shop_purchases_left -= 1
        return True

    def save_undo_state(self):
        # Deep copy is tricky with object refs. We'll manually serialize to a dict.
        import copy
        
        # Serialize the board grid manually
        grid_snapshot = []
        for row in self.board.grid:
            row_snap = []
            for tile in row:
                if tile.occupant is None or isinstance(tile.occupant, str):
                    row_snap.append(tile.occupant)
                elif hasattr(tile.occupant, 'hp_orig'):
                    # It's a Protectee instance
                    row_snap.append("PROTECTEE_PLACEHOLDER")
                else:
                    # Need copies of unit stats
                    u = tile.occupant
                    u_copy = Unit(u.kind_id)
                    u_copy.hp = hasattr(u, 'hp') and u.hp or 1
                    u_copy.ups_to = hasattr(u, 'ups_to') and u.ups_to or -1
                    row_snap.append(u_copy)
            grid_snapshot.append(row_snap)
            
        # Serialize protectees
        protectees_snap = []
        for p in self.protectees:
            p_copy = type(p)(p.kind_id, p.x, p.y)
            p_copy.hp = p.hp
            p_copy.hp_orig = p.hp_orig
            p_copy.movement_status = p.movement_status
            p_copy.is_killed = p.is_killed
            protectees_snap.append(p_copy)
            
        # Current hand & storage
        drop_kind = self.current_drop.kind_id if self.current_drop else None
        
        # Save VIPs
        vips = []
        for p in self.protectees:
            vips.append({
                "x": p.x,
                "y": p.y,
                "hp": p.hp,
                "hp_orig": getattr(p, "hp_orig", p.hp),
                "movement_status": p.movement_status,
                "is_killed": getattr(p, "is_killed", False)
            })

        storage_unit = self.board.storage_slot.occupant
        storage_snap = copy.copy(storage_unit) if storage_unit and not isinstance(storage_unit, str) else storage_unit
            
        self.undo_state_snapshot = {
            "score": self.score,
            "points_to_next_stock": self.points_to_next_stock,
            "total_turns": self.total_turns,
            "grid": grid_snapshot,
            "drop_kind": drop_kind,
            "vips": vips,
            "storage": storage_snap,
            "live_data": copy.deepcopy(self.live_data),
            "rng_state": random.getstate()
        }
        self.can_undo = True

    def undo(self):
        if not self.can_undo or not self.undo_state_snapshot:
            return False
            
        # Capture current VIP positions BEFORE restoring to forbid exploit placement
        self.forbidden_undo_tiles = [(p.x, p.y) for p in self.protectees]
            
        snap = self.undo_state_snapshot
        
        self.score = snap["score"]
        self.points_to_next_stock = snap["points_to_next_stock"]
        self.total_turns = snap["total_turns"]
        
        # Restore RNG state
        if "rng_state" in snap:
            random.setstate(snap["rng_state"])
            
        # Restore current_drop
        if snap["drop_kind"] is not None:
            self.current_drop = Unit(snap["drop_kind"])
        else:
            self.current_drop = None
            
        self.board.storage_slot.occupant = snap["storage"]
        self.live_data = snap["live_data"]
        
        # Restore Grid
        self.board.units = []
        self.board.obstacles = []
        
        for y, row in enumerate(snap["grid"]):
            for x, occupant in enumerate(row):
                # Ghost placeholder left from snapshot serialization
                if occupant == "PROTECTEE_PLACEHOLDER":
                    self.board.grid[y][x].occupant = None
                    continue
                    
                self.board.grid[y][x].occupant = occupant
                if occupant:
                    occupant.x = x
                    occupant.y = y
                    self.board.units.append(occupant)
                    from .units_data import UnitsData
                    unit_data = UnitsData.registry.get(occupant.kind_id, {})
                    if unit_data.get("type") == UnitTypes.OBSTACLE:
                        self.board.obstacles.append(occupant)
                
        # Restore Protectees referencing the board instead of isolated
        stored_vips = snap.get("vips", [])
        if len(stored_vips) == len(self.protectees):
            for i, p_snap in enumerate(stored_vips):
                p = self.protectees[i]
                p.x = p_snap["x"]
                p.y = p_snap["y"]
                p.hp = p_snap["hp"]
                p.hp_orig = p_snap["hp_orig"]
                p.movement_status = p_snap["movement_status"]
                p.is_killed = p_snap["is_killed"]
                self.board.get_tile(p.x, p.y).occupant = p
            
        self.can_undo = False
        self.undo_state_snapshot = None
        return True
    def init_endless_mode(self):
        # 1. Randomly select initial lineages
        all_lins = LineageTypes.all_for_am
        
        # Original logic: Start with 3 copies of the same lineage to force 1 type early game
        lin_1 = random.choice(all_lins)
        self.live_data.shuffle_lineages = [lin_1, lin_1, lin_1]
        
        # Setup shuffle timers
        self.live_data.pxshuffle_index = 1
        self.live_data.pxshuffle_tc = V_UNDERTHEHOOD.em_turns_to_shuffle_1
        
        # 2. Spawn VIP (Protectee)
        vip_x, vip_y = 2, 5 # Example default starting spot
        vip = Protectee(ProtecteeData.PRINCESS, vip_x, vip_y)
        self.protectees.append(vip)
        
        # We model the VIP in the board explicitly instead of an overlay for simplicity in ML
        # but in AS3 it's managed slightly differently. Let's just track it internally.
        # It blocks placing, so it occupies a tile
        self.board.get_tile(vip_x, vip_y).occupant = vip
        
        # 3. Initial Board Gen
        # Randomly spawn a few LV1 and LV2 units
        num_lv1 = random.randint(1, 4)
        for _ in range(num_lv1):
            free_tiles = self.board.get_free_tiles()
            if free_tiles:
                t = random.choice(free_tiles)
                self.board.place_unit(Unit(UnitUtil.get_rnd_unit(1, lin_1, self.live_data)), t.x, t.y)
                
        # 4. Generate first drop
        self.generate_next_drop()

    def add_score(self, amount):
        self.score += amount
        self.points_to_next_stock -= amount
        if self.points_to_next_stock <= 0:
            self.award_stock_item()
            self.points_to_next_stock = V_UNDERTHEHOOD.em_points_req_for_stock

    def award_stock_item(self):
        pass # To implement (Stock/Inventory system)

    def generate_next_drop(self):
        # 1. Check if game over condition triggered
        if self.board.get_tile(self.board.width//2, 0).is_free() is False:
             # Basic top collision logic, need to refine later
             pass
             
        kind = UnitUtil.get_next_kind_by_weight(self.live_data, self.board)
        self.current_drop = Unit(kind)
        
        # Track for Anti/Mega limits (Countdown Cooldowns)
        if kind == UnitsData.PX_MEGA:
            # Replicate spawnedMegapixel()
            if self.live_data.last_megapixel_at > 0:
                self.live_data.last_megapixel_at += V_UNDERTHEHOOD.weighting_mpcutoff_added
            else:
                self.live_data.last_megapixel_at = V_UNDERTHEHOOD.weighting_mpcutoff
            
        if kind == UnitsData.PX_ANTI:
            # Replicate spawnedAntipixel()
            if self.live_data.last_antipixel_at > 0:
                self.live_data.last_antipixel_at += V_UNDERTHEHOOD.weighting_apcutoff_added
            else:
                self.live_data.last_antipixel_at = V_UNDERTHEHOOD.weighting_apcutoff
            
        if self.current_drop.lineage != LineageTypes.NONE:
            self.live_data.last_lineage = self.current_drop.lineage

    def scare_vip_at(self, x, y):
        """
        Attempts to scare a VIP at the given coordinates.
        Consumes 1 shop purchase (Action Point) if successful.
        """
        if self.shop_purchases_left <= 0:
            return False
            
        target_vip = None
        for p in self.protectees:
            if p.x == x and p.y == y and not p.is_killed:
                target_vip = p
                break
                
        if not target_vip:
            return False
            
        if len(target_vip.get_free_surrounding_tiles(self.board)) == 0:
            return False # VIP is trapped, cannot be scared
            
        target_vip.do_movement_activity(self.board, force=True)
        self.shop_purchases_left -= 1
        self.forbidden_undo_tiles.clear()
        self.can_undo = False
        return True

    def swap_storage(self):
        # Swap current drop with storage. If storage empty, take it and gen next drop
        if self.board.storage_slot.occupant is None:
            self.board.storage_slot.occupant = self.current_drop
            self.generate_next_drop()
        else:
            temp = self.current_drop
            self.current_drop = self.board.storage_slot.occupant
            self.board.storage_slot.occupant = temp

    def place_drop(self, x, y):
        if (x, y) in self.forbidden_undo_tiles:
            return False # Block exploit
            
        target_tile = self.board.get_tile(x, y)
        if target_tile is None:
            return False # Invalid move
            
        is_antipixel = getattr(self.current_drop, 'kind_id', -1) == 43  # 43 is UnitsData.PX_ANTI
        
        # Validation for placement
        if is_antipixel:
            if target_tile.is_free():
                return False # Cannot drop Antipixel on empty tile
            if type(target_tile.occupant).__name__ == "Protectee":
                return False # Cannot drop Antipixel on VIP
        else:
            if not target_tile.is_free():
                return False # Regular unit on occupied tile
                
        # Snapshot state BEFORE placing for Undo
        self.save_undo_state()
            
        if is_antipixel:
            self.board.remove_unit(target_tile.occupant)
            self.add_score(V_UNDERTHEHOOD.em_points_per_drop)
            self.process_global_turn()
            self.generate_next_drop()
            return True
            
        success = self.board.place_unit(self.current_drop, x, y)
        if success:
            self.add_score(V_UNDERTHEHOOD.em_points_per_drop)
            
            # Process merges (chain reactions)
            # Send the initial coordinates to resolve_merges.
            # If a merge happens, it returns the (kind_id, x, y) of the UPGRADED unit.
            # We append those to pending_merges to check if the upgraded unit triggers ANOTHER merge.
            
            from .merge_logic import resolve_merges
            pending_merges = [(x, y)]
            first_drop_was_megapixel = getattr(self.current_drop, 'type', -1) == UnitTypes.MEGAPIXEL
            initial_merge_happened = False
            
            while pending_merges:
                mx, my = pending_merges.pop(0)
                new_merges = resolve_merges(self.board, mx, my, self.live_data)

                
                # Check root drop
                if mx == x and my == y and new_merges:
                    initial_merge_happened = True
                    
                if new_merges:
                    # new_merges contains (upgraded_kind_id, nx, ny, base_merge_score)
                    for upgraded_kind_id, nx, ny, base_merge_score in new_merges:
                        upgraded_data = UnitsData.registry.get(upgraded_kind_id, {})
                        if upgraded_data.get("type") != UnitTypes.BUFF:
                            pending_merges.append((nx, ny))
                            
                        # Calculate original game score
                        level = UnitsData.get_lv_of(upgraded_kind_id)
                        if upgraded_kind_id == UnitsData.BF_RNDLINEAGELOCK: 
                            level = 3 # Original gave 500 for obstacle merges as they count as Tier 3 highest

                        if 0 < level < len(V_UNDERTHEHOOD.EM_POINTS):
                            self.add_score(V_UNDERTHEHOOD.EM_POINTS[level])

            # Megapixel Area Heal Fallback
            if first_drop_was_megapixel and not initial_merge_happened:
                # Heal adjacent VIPs
                directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
                for dx, dy in directions:
                    tx, ty = x + dx, y + dy
                    if 0 <= tx < V_UNDERTHEHOOD.unitboard_tiles_w and 0 <= ty < V_UNDERTHEHOOD.unitboard_tiles_h:
                        tile = self.board.get_tile(tx, ty)
                        if tile and tile.occupant:
                            if type(tile.occupant).__name__ == "Protectee":
                                tile.occupant.effect_cure(1)
                
                # Remove the Megapixel since it was consumed
                self.board.remove_unit(self.current_drop)
            
            self.process_global_turn()
            self.generate_next_drop()
            
            return True
        return False

    def process_global_turn(self):
        self.total_turns += 1
        self.forbidden_undo_tiles.clear()
        
        # 1. VIP Movement
        for vip in self.protectees:
             vip.do_movement_activity(self.board)
             if vip.is_killed:
                 self.game_over = True
                 

        # 3. Lineage Lock countdown
        if getattr(self.live_data, 'forced_lineage_turns', 0) > 0:
            self.live_data.forced_lineage_turns -= 1
            if self.live_data.forced_lineage_turns <= 0:
                self.live_data.forced_lineage = LineageTypes.NONE
        # 2. Special Unit Cooldowns
        free_tiles = len(self.board.get_free_tiles())
        if self.live_data.last_megapixel_at > 0:
            self.live_data.last_megapixel_at -= 1
        if self.live_data.last_antipixel_at > 0:
            self.live_data.last_antipixel_at -= 2 if free_tiles < 9 else 1
            
        # 3. Shuffle timers
        if self.live_data.pxshuffle_index < 3:
            self.live_data.pxshuffle_tc -= 1
            if self.live_data.pxshuffle_tc <= 0:
                self.execute_lineage_shuffle()
                
        # 4. Sync units_by_level array for spawn probabilities
        self.live_data.units_by_level = {1: [], 2: [], 3: [], 4: [], 5: []}
        for u in self.board.units:
            lvl = UnitsData.get_lv_of(u.kind_id)
            if 1 <= lvl <= 5:
                # Need the unit object directly so it can access its lineage later
                # We could attach lineage dynamically to the object if it's missing, but it should be there.
                if not hasattr(u, "lineage"):
                    for lin_type, kinds in UnitsData.lineages.items():
                        if u.kind_id in kinds:
                            u.lineage = lin_type
                            break
                self.live_data.units_by_level[lvl].append(u)

    def execute_lineage_shuffle(self):
        # Reproduce UIAMPixels.shuffleEnded() + shuffleAnimTick() de Flash
        slot_idx = self.live_data.pxshuffle_index - 1  # 0-based
        all_lins = LineageTypes.all_for_am
        
        # Exclude currently active lineages so it strictly picks a missing one
        # This guarantees unlocking the 2nd and 3rd perfectly from [A, A, A]
        excluded = set(self.live_data.shuffle_lineages)
        
        available = [l for l in all_lins if l not in excluded]
        if not available:
            # Fallback
            available = [l for l in all_lins if l != self.live_data.shuffle_lineages[slot_idx]] or all_lins
            
        new_lin = random.choice(available)
        self.live_data.shuffle_lineages[slot_idx] = new_lin
        
        self._apply_lineages()
        
        # Avanza el índice (1-based, cicla de 1 a 3)
        self.live_data.pxshuffle_index += 1
        if self.live_data.pxshuffle_index > 3:
            self.live_data.pxshuffle_index = 1
        
        if self.live_data.pxshuffle_index == 2:
            self.live_data.pxshuffle_tc = V_UNDERTHEHOOD.em_turns_to_shuffle_2
        else:
            # Tercer shuffle no existe en el original: desactivar el timer
            self.live_data.pxshuffle_tc = 9999  # No volverá a llegar a 0

    def _apply_lineages(self):
        # In Flash, LiveData.applyLineages() rebuilds lv1Units/lv2Units/etc arrays from shuffle_lineages.
        # In Python, get_rnd_unit reads shuffle_lineages directly, so this is effectively a no-op.
        pass


    def debug_print_state(self):
        print("===" * 10)
        print(f"Turn: {self.total_turns} | Score: {self.score} | HP: {self.protectees[0].hp}")
        print(f"Lineages: {self.live_data.shuffle_lineages}")
        print(f"Next Drop: {self.current_drop}")
        self.board.debug_print()
        print("===" * 10)
