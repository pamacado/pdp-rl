# pdp_emulator/core/merge_logic.py

from .constants import UnitTypes, LineageTypes, UnitEntityBuffTypes, V_UNDERTHEHOOD
from .units_data import UnitsData
from .board import Unit

def resolve_merges(board, start_x, start_y, live_data=None):
    """
    Checks if the unit at (start_x, start_y) triggers a merge.
    Returns: A list of (new_unit_kind, tile_x, tile_y) that need to be processed next
    for chain-reactions, or an empty list if no merge happened.
    """
    start_tile = board.get_tile(start_x, start_y)
    if not start_tile or not start_tile.occupant or isinstance(start_tile.occupant, str):
        return []

    start_unit = start_tile.occupant
    
    # Cannot merge buff units or obstacles directly this way unless specific rule
    if getattr(start_unit, 'ups_to', -1) <= 0 and getattr(start_unit, 'type', None) != UnitTypes.MEGAPIXEL:
        return []

    target_kind = getattr(start_unit, 'kind_id', -1)
    
    if getattr(start_unit, 'type', None) == UnitTypes.MEGAPIXEL:
        # Replicating original ActionScript logic from MstMndMapper.getHighestAdjKindIncMerges
        # Only consider adjacent kinds that can actually form a merge 
        # (needs at least 2 adjacent to Mega, or 1 adjacent whose sibling is also the same kind)
        adj_units = board.get_adjacent_units(start_x, start_y)
        viable_kinds = set()
        kind_counts = {}
        for u in adj_units:
            u_ups_to = getattr(u, 'ups_to', -1)
            if u_ups_to > 0:
                kind_counts[u.kind_id] = kind_counts.get(u.kind_id, 0) + 1
                
        for u in adj_units:
            u_ups_to = getattr(u, 'ups_to', -1)
            if u_ups_to <= 0:
                continue
            kind = u.kind_id
            if kind_counts[kind] >= 2:
                viable_kinds.add(kind)
            else:
                # Check siblings
                u_adj = board.get_adjacent_units(u.x, u.y)
                for sib in u_adj:
                    if sib.x == start_x and sib.y == start_y:
                        continue
                    if sib.kind_id == kind:
                        viable_kinds.add(kind)
                        break
                        
        if not viable_kinds:
            return [] # No merge possible, triggers fallback heal
            
        viable_list = sorted(list(viable_kinds))
        
        best_ultimate_kind = -1
        best_base_kind = -1
        has_chain = False
        
        for base_kind in viable_list:
            sim_kind = base_kind
            
            # ActionScript logic: while(_loc2_.indexOf(UnitsData.upgradesTo(_loc5_)) > -1)
            # This means it keeps chaining IF the resulting upgraded kind is ALSO in the ADJACENT units list (kind_counts)!
            while True:
                next_kind = UnitsData.registry.get(sim_kind, {}).get("upsTo", -1)
                
                # Check if next_kind is strictly among the adjacent kinds (kind_counts)
                if next_kind > 0 and (next_kind in kind_counts):
                    sim_kind = next_kind
                    has_chain = True
                else:
                    break
                    
            if sim_kind > best_ultimate_kind:
                best_base_kind = base_kind
                best_ultimate_kind = sim_kind
                
        target_kind = best_base_kind if has_chain else best_ultimate_kind

    # Flood fill to find all connected units of `target_kind`
    # Also include the start tile, even if start_tile is a MegaPixel (which has a different kind_id)
    connected_group = set()
    open_list = [(start_x, start_y)]
    connected_group.add((start_x, start_y))
    
    # Track the actual "target_kind" nodes to continue the flood fill
    # but the very first iteration checks around the start tile.
    
    while open_list:
        cx, cy = open_list.pop()
        adj_units_tiles = _get_adjacent_same_kind(board, cx, cy, target_kind)
        for ax, ay in adj_units_tiles:
            if (ax, ay) not in connected_group:
                connected_group.add((ax, ay))
                open_list.append((ax, ay))

    min_required = 3
    # A Megapixel counts as exactly 1 unit within the connected_group, so it still requires 
    # a minimum total group size of 3 (1 Mega + 2 regulars, or 2 Megas + 1 regular) to merge.
        
    print(f'DEBUG: target_kind={target_kind}, group_size={len(connected_group)} group={connected_group}')

    if len(connected_group) >= min_required:
        # MERGE SUCCESS!
        base_merge_score = 0
        
        # Step 1: Remove all units in the group from board
        for tx, ty in connected_group:
            tile = board.get_tile(tx, ty)
            if tile and tile.occupant:
                base_merge_score += UnitsData.get_merge_value(tile.occupant.kind_id)
                board.remove_unit(tile.occupant)
                
        # The MegaPixel origin tile itself is sometimes already removed, 
        # but if it was the start_unit and it was a MegaPixel, we add its score (0 anyway)
        if getattr(start_unit, 'type', None) == UnitTypes.MEGAPIXEL:
            base_merge_score += UnitsData.get_merge_value(UnitsData.PX_MEGA)

        # Step 2: Spawn the upgraded unit at the epicenter
        upgraded_kind_id = UnitsData.registry.get(target_kind, {}).get("upsTo", -1)
        
        # Add the score of the newly resulting unit (original AS logic adds the result unit's value too)
        base_merge_score += UnitsData.get_merge_value(upgraded_kind_id)
        
        # If the level 5 units merge, they turn into a Buff/Spell, usually BF_5THTIER
        if upgraded_kind_id > 0:
            upgraded_data = UnitsData.registry.get(upgraded_kind_id, {})
            if upgraded_data.get("type") == UnitTypes.BUFF:
                if upgraded_kind_id == UnitsData.BF_5THTIER:
                    # Hailstorm: Destroy all L1s and Obstacles
                    for by in range(board.height):
                        for bx in range(board.width):
                            t = board.get_tile(bx, by)
                            if t.occupant:
                                occ_type = getattr(t.occupant, 'type', None)
                                occ_level = getattr(t.occupant, 'level', -1)
                                if occ_type == UnitTypes.OBSTACLE or (occ_type == UnitTypes.PIXEL and occ_level == 1):
                                    board.remove_unit(t.occupant)
                                    
                elif upgraded_kind_id == UnitsData.BF_RNDLINEAGELOCK:
                    import random
                    # Lineage Lock: Force next spawns to be of a single random lineage for 6-15 turns
                    if live_data:
                        # Only pick from currently active lineages
                        active_lins = list(set(live_data.shuffle_lineages))
                        if not active_lins:  # Fallback just in case
                            active_lins = LineageTypes.all_for_am
                        chosen_lineage = random.choice(active_lins)
                        turns = random.randint(6, 15)
                        live_data.forced_lineage = chosen_lineage
                        
                        # Note: ActionScript tracks forced_lineage_turns but for the emulator 
                        # we can handle its decrement in engine.process_global_turn()
                        setattr(live_data, 'forced_lineage_turns', turns)
                
                # Consume Buff instantly, don't place on board
                return [(upgraded_kind_id, start_x, start_y, base_merge_score)]
                
            new_unit = Unit(upgraded_kind_id)
            board.place_unit(new_unit, start_x, start_y)
            return [(upgraded_kind_id, start_x, start_y, base_merge_score)]
            
    return []

def _get_adjacent_same_kind(board, x, y, kind_id):
    result = []
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    for dx, dy in directions:
        nx, ny = x + dx, y + dy
        tile = board.get_tile(nx, ny)
        if tile and tile.occupant and not isinstance(tile.occupant, str):
            # Check if it matches the target kind OR is a MegaPixel
            # ActionScript explicitly allows Megapixels to mimic any unit during a merge scan
            if getattr(tile.occupant, 'kind_id', -1) == kind_id or getattr(tile.occupant, 'type', None) == UnitTypes.MEGAPIXEL:
                # Can only merge if it can still upgrade (and Megapixels skip this check since their ups_to is <= 0)
                if getattr(tile.occupant, 'type', None) == UnitTypes.MEGAPIXEL or getattr(tile.occupant, 'ups_to', -1) > 0:
                    result.append((nx, ny))
    return result
