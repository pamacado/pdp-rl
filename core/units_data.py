# pdp_emulator/core/units_data.py

from .constants import UnitTypes, LineageTypes, UnitEntityBuffTypes

class UnitsData:
    # --- Lineage 1: MAGICAL ---
    PX_MAGICAL = 1
    WZD = 2
    SOR = 3
    WRL = 4
    MGI = 5 # Level 4 Action Unit

    # --- Lineage 2: RANGED ---
    PX_RANGED = 6
    RNG = 7
    HWM = 8
    MSK = 9
    SNP = 10

    # --- Lineage 3: ROGUE ---
    PX_ROGUE = 11
    THF = 12
    NIN = 13
    ASN = 14
    BNT = 15

    # --- Lineage 4: WISE ---
    PX_WISE = 16
    PRS = 17
    SCH = 18
    ALC = 19
    SCI = 20

    # --- Lineage 5: WARMONGER ---
    PX_WARMONGER = 22
    BAR = 23
    VIK = 24
    WAR = 25
    PLD = 26

    # --- Lineage 6: MACABRE ---
    PX_MACABRE = 27
    NCR = 28
    VMP = 29
    WDR = 30
    PLG = 31

    # --- Lineage 7: LAWMEN ---
    PX_LAWMEN = 32
    CON = 33
    SHR = 34
    MNT = 35
    FBI = 36

    # --- Lineage 8: MUSICAL ---
    PX_MUSICAL = 37
    CHO = 38
    MIN = 39
    CMP = 40
    RCK = 41

    # --- Special Units ---
    PX_MEGA = 42
    PX_ANTI = 43

    # --- Buff / Logic Units ---
    BF_RNDLINEAGELOCK = 44 # Level 3 Obstacle Merge
    BF_5THTIER = 21        # Level 5 Hailstorm (Level 4 Action Merge)

    # --- Obstacles (Examples, we might not need all logic initially) ---
    ObsStg1_ROCK = 50
    ObsStg1_TREE = 51
    ObsStg2_ROCK = 52
    ObsStg2_ICE = 53
    ObsStg3_ROCK = 54
    ObsStg3_LAVA = 55
    ObsStg4_ROCK = 56
    ObsStg4_CACTUS = 57
    ObsStg5_ROCK = 58
    ObsStg5_BARREL = 59
    ObsStg6_ROCK = 60
    ObsStg6_SHRUB = 61

    # Base arrays
    lv1s = [PX_MAGICAL, PX_RANGED, PX_ROGUE, PX_WISE, PX_WARMONGER, PX_MACABRE, PX_LAWMEN, PX_MUSICAL]
    lv2s = [WZD, RNG, THF, PRS, BAR, NCR, CON, CHO]
    lv3s = [SOR, HWM, NIN, SCH, VIK, VMP, SHR, MIN]
    lv4s = [WRL, MSK, ASN, ALC, WAR, WDR, MNT, CMP]
    lv5s = [MGI, SNP, BNT, SCI, PLD, PLG, FBI, RCK]

    # Map Unit ID -> Object Data
    registry = {}

    @classmethod
    def register(cls, unit_id, abbr, lineage, ups_to, unit_type, buff_type=UnitEntityBuffTypes.NULL):
        cls.registry[unit_id] = {
            "abbr": abbr,
            "lineage": lineage,
            "upsTo": ups_to,
            "type": unit_type,
            "buffType": buff_type
        }

    @classmethod
    def initer(cls):
        # Lineage arrays mapped to Lineage ID
        cls.lineages = {
            LineageTypes.NONE: [],
            LineageTypes.MAGICAL: [cls.PX_MAGICAL, cls.WZD, cls.SOR, cls.WRL, cls.MGI],
            LineageTypes.RANGED: [cls.PX_RANGED, cls.RNG, cls.HWM, cls.MSK, cls.SNP],
            LineageTypes.ROGUE: [cls.PX_ROGUE, cls.THF, cls.NIN, cls.ASN, cls.BNT],
            LineageTypes.WISE: [cls.PX_WISE, cls.PRS, cls.SCH, cls.ALC, cls.SCI],
            LineageTypes.WARMONGER: [cls.PX_WARMONGER, cls.BAR, cls.VIK, cls.WAR, cls.PLD],
            LineageTypes.MACABRE: [cls.PX_MACABRE, cls.NCR, cls.VMP, cls.WDR, cls.PLG],
            LineageTypes.LAWMEN: [cls.PX_LAWMEN, cls.CON, cls.SHR, cls.MNT, cls.FBI],
            LineageTypes.MUSICAL: [cls.PX_MUSICAL, cls.CHO, cls.MIN, cls.CMP, cls.RCK]
        }

        # Magicals
        cls.register(cls.PX_MAGICAL, "PX_MAGICAL", LineageTypes.MAGICAL, cls.WZD, UnitTypes.PIXEL)
        cls.register(cls.WZD, "WZD", LineageTypes.MAGICAL, cls.SOR, UnitTypes.ACTION)
        cls.register(cls.SOR, "SOR", LineageTypes.MAGICAL, cls.WRL, UnitTypes.ACTION)
        cls.register(cls.WRL, "WRL", LineageTypes.MAGICAL, cls.MGI, UnitTypes.ACTION)
        cls.register(cls.MGI, "MGI", LineageTypes.MAGICAL, cls.BF_5THTIER, UnitTypes.ACTION)

        # Ranged
        cls.register(cls.PX_RANGED, "PX_RANGED", LineageTypes.RANGED, cls.RNG, UnitTypes.PIXEL)
        cls.register(cls.RNG, "RNG", LineageTypes.RANGED, cls.HWM, UnitTypes.ACTION)
        cls.register(cls.HWM, "HWM", LineageTypes.RANGED, cls.MSK, UnitTypes.ACTION)
        cls.register(cls.MSK, "MSK", LineageTypes.RANGED, cls.SNP, UnitTypes.ACTION)
        cls.register(cls.SNP, "SNP", LineageTypes.RANGED, cls.BF_5THTIER, UnitTypes.ACTION)

        # Rogue
        cls.register(cls.PX_ROGUE, "PX_ROGUE", LineageTypes.ROGUE, cls.THF, UnitTypes.PIXEL)
        cls.register(cls.THF, "THF", LineageTypes.ROGUE, cls.NIN, UnitTypes.ACTION)
        cls.register(cls.NIN, "NIN", LineageTypes.ROGUE, cls.ASN, UnitTypes.ACTION)
        cls.register(cls.ASN, "ASN", LineageTypes.ROGUE, cls.BNT, UnitTypes.ACTION)
        cls.register(cls.BNT, "BNT", LineageTypes.ROGUE, cls.BF_5THTIER, UnitTypes.ACTION)

        # Wise
        cls.register(cls.PX_WISE, "PX_WISE", LineageTypes.WISE, cls.PRS, UnitTypes.PIXEL)
        cls.register(cls.PRS, "PRS", LineageTypes.WISE, cls.SCH, UnitTypes.ACTION)
        cls.register(cls.SCH, "SCH", LineageTypes.WISE, cls.ALC, UnitTypes.ACTION)
        cls.register(cls.ALC, "ALC", LineageTypes.WISE, cls.SCI, UnitTypes.ACTION)
        cls.register(cls.SCI, "SCI", LineageTypes.WISE, cls.BF_5THTIER, UnitTypes.ACTION)

        # Warmonger
        cls.register(cls.PX_WARMONGER, "PX_WARMONGER", LineageTypes.WARMONGER, cls.BAR, UnitTypes.PIXEL)
        cls.register(cls.BAR, "BAR", LineageTypes.WARMONGER, cls.VIK, UnitTypes.ACTION)
        cls.register(cls.VIK, "VIK", LineageTypes.WARMONGER, cls.WAR, UnitTypes.ACTION)
        cls.register(cls.WAR, "WAR", LineageTypes.WARMONGER, cls.PLD, UnitTypes.ACTION)
        cls.register(cls.PLD, "PLD", LineageTypes.WARMONGER, cls.BF_5THTIER, UnitTypes.ACTION)

        # Macabre
        cls.register(cls.PX_MACABRE, "PX_MACABRE", LineageTypes.MACABRE, cls.NCR, UnitTypes.PIXEL)
        cls.register(cls.NCR, "NCR", LineageTypes.MACABRE, cls.VMP, UnitTypes.ACTION)
        cls.register(cls.VMP, "VMP", LineageTypes.MACABRE, cls.WDR, UnitTypes.ACTION)
        cls.register(cls.WDR, "WDR", LineageTypes.MACABRE, cls.PLG, UnitTypes.ACTION)
        cls.register(cls.PLG, "PLG", LineageTypes.MACABRE, cls.BF_5THTIER, UnitTypes.ACTION)

        # Lawmen
        cls.register(cls.PX_LAWMEN, "PX_LAWMEN", LineageTypes.LAWMEN, cls.CON, UnitTypes.PIXEL)
        cls.register(cls.CON, "CON", LineageTypes.LAWMEN, cls.SHR, UnitTypes.ACTION)
        cls.register(cls.SHR, "SHR", LineageTypes.LAWMEN, cls.MNT, UnitTypes.ACTION)
        cls.register(cls.MNT, "MNT", LineageTypes.LAWMEN, cls.FBI, UnitTypes.ACTION)
        cls.register(cls.FBI, "FBI", LineageTypes.LAWMEN, cls.BF_5THTIER, UnitTypes.ACTION)

        # Musical
        cls.register(cls.PX_MUSICAL, "PX_MUSICAL", LineageTypes.MUSICAL, cls.CHO, UnitTypes.PIXEL)
        cls.register(cls.CHO, "CHO", LineageTypes.MUSICAL, cls.MIN, UnitTypes.ACTION)
        cls.register(cls.MIN, "MIN", LineageTypes.MUSICAL, cls.CMP, UnitTypes.ACTION)
        cls.register(cls.CMP, "CMP", LineageTypes.MUSICAL, cls.RCK, UnitTypes.ACTION)
        cls.register(cls.RCK, "RCK", LineageTypes.MUSICAL, cls.BF_5THTIER, UnitTypes.ACTION)

        # Specials
        cls.register(cls.PX_MEGA, "PX_MEGA", LineageTypes.NONE, -1, UnitTypes.MEGAPIXEL, UnitEntityBuffTypes.MEGAPIXEL)
        cls.register(cls.PX_ANTI, "PX_ANTI", LineageTypes.NONE, -1, UnitTypes.ANTIPIXEL, UnitEntityBuffTypes.ANTIPIXEL)
        
        # Buffs resulting from merges
        cls.register(cls.BF_5THTIER, "BF_5THTIER", LineageTypes.NONE, -1, UnitTypes.BUFF, UnitEntityBuffTypes.HAILSTORM)
        cls.register(cls.BF_RNDLINEAGELOCK, "BF_RNDLINEAGELOCK", LineageTypes.NONE, -1, UnitTypes.BUFF, UnitEntityBuffTypes.RANDOM_LINEAGE_LOCK)

        # Obstacles Sample (Using Stage 1 for now)
        cls.register(cls.ObsStg1_ROCK, "ObsStg1_ROCK", LineageTypes.NONE, cls.BF_RNDLINEAGELOCK, UnitTypes.OBSTACLE)
        cls.register(cls.ObsStg1_TREE, "ObsStg1_TREE", LineageTypes.NONE, cls.BF_RNDLINEAGELOCK, UnitTypes.OBSTACLE)

    @classmethod
    def get_lv_of(cls, kind_id):
        if kind_id == cls.BF_5THTIER:
            return 6
        if kind_id in cls.lv1s:
            return 1
        if kind_id in cls.lv2s:
            return 2
        if kind_id in cls.lv3s:
            return 3
        if kind_id in cls.lv4s:
            return 4
        if kind_id in cls.lv5s:
            return 5
        return -1

    @classmethod
    def get_merge_value(cls, kind_id):
        if kind_id == cls.PX_MEGA:
            return 0
        if kind_id in cls.lv1s:
            return 1
        if kind_id in cls.lv2s:
            return 2
        if kind_id in cls.lv3s:
            return 3
        if kind_id in cls.lv4s:
            return 4
        if kind_id in cls.lv5s:
            return 5
            
        reg = cls.registry.get(kind_id, {})
        if reg.get("type") == UnitTypes.OBSTACLE:
            return 2
            
        return 0

# Initialize the static registry
UnitsData.initer()
