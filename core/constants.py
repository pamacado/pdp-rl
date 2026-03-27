# pdp_emulator/core/constants.py

class UnitEntityBuffTypes:
    NULL = 0
    MEGAPIXEL = 1
    RANDOM_LINEAGE_LOCK = 2
    ANTIPIXEL = 3
    HAILSTORM = 4
    LINEACT = 5
    LINEHEAL = 6

class LineageTypes:
    NONE = 0
    MAGICAL = 1
    RANGED = 2
    ROGUE = 3
    WARMONGER = 4
    MACABRE = 5
    WISE = 6
    LAWMEN = 7
    MUSICAL = 8
    
    all_gen_debug = [MAGICAL, RANGED, ROGUE, WARMONGER, MACABRE, WISE, LAWMEN, MUSICAL]
    all_for_am = [MAGICAL, RANGED, ROGUE] # User explicitly requested only 3 lineages for the ML experiment


class V_UNDERTHEHOOD:
    # Board definitions
    unitboard_tiles_w = 6
    unitboard_tiles_h = 6
    unitboard_tiles = unitboard_tiles_w * unitboard_tiles_h
    unitboard_tiles_pls1 = unitboard_tiles_w + 1

    # Storage coordinate (X=5, Y=-1) based on ActionScript:
    # See pdpuzzle/consts/V_UNDERTHEHOOD.as around line 69+
    unitboard_storage_x = 5
    unitboard_storage_y = -1

    # Points/Scoring (approximate from em_points)
    em_points_per_drop = 10
    em_points_per_merge_base = 300
    EM_POINTS = [10, 0, 100, 500, 2000, 10000, 25000]

    # Stock (Inventory) constants
    em_points_req_for_stock = 20000
    
    # Spawn Weights (Out of 1000)
    weight_megapixel = 35
    weight_antipixel = 70
    weight_obstacle = 120
    weight_lv_1 = 852
    weight_lv_2 = 98
    weight_lv_3 = 10
    weight_lv_4 = 0
    weight_already_placed = 400
    weight_already_placed_2ndChance = 600
    weight_clonelastlineage = 700
    weight_clonelastlineage_endless = 550
    weight_withlinlock_lv_2 = weight_lv_2 + 40
    weight_withlinlock_lv_3 = weight_lv_3 + 8
    weight_withlinlock_lv_4 = weight_lv_4 + 1
    
    weighting_mpcutoff = 35
    weighting_mpcutoff_added = 75
    weighting_apcutoff = 18
    weighting_apcutoff_added = 35

    # Shuffle Lineage Thresholds
    em_turns_to_shuffle_1 = 75
    em_turns_to_shuffle_2 = 75
    
    # VIP HP
    tuts_protshp = 12
    em_protshp = 8
    am_protshp = 12

class UnitTypes:
    PIXEL = 1
    ACTION = 2
    OBSTACLE = 3
    ANTIPIXEL = 4
    MEGAPIXEL = 5
    BUFF = 6
