# pdp_emulator/gui/renderer.py

import pygame
from core.constants import LineageTypes, UnitTypes, V_UNDERTHEHOOD
from core.units_data import UnitsData

# --- Color Dictionary ---
COLORS = {
    "BG": (30, 30, 40),
    "GRID": (60, 60, 80),
    "TEXT": (255, 255, 255),
    "TEXT_DARK": (0, 0, 0),
    
    # Lineages
    LineageTypes.MAGICAL: (0, 200, 255),    # Cyan
    LineageTypes.RANGED: (50, 205, 50),     # Green
    LineageTypes.ROGUE: (148, 0, 211),      # Purple
    LineageTypes.WISE: (255, 215, 0),       # Yellow
    LineageTypes.WARMONGER: (220, 20, 60),  # Crimson Red
    LineageTypes.MACABRE: (139, 69, 19),    # Brown/Dark
    LineageTypes.LAWMEN: (30, 144, 255),    # Dodger Blue
    LineageTypes.MUSICAL: (255, 105, 180),  # Hot Pink
    
    # Specials
    "VIP": (255, 223, 0),         # Gold
    "OBSTACLE": (105, 105, 105),  # Gray
    "MEGAPIXEL": (255, 255, 255), # White
    "ANTIPIXEL": (10, 10, 10),    # Almost Black
    "STORAGE_BG": (50, 50, 70)
}

class Renderer:
    def __init__(self, tile_size=80):
        pygame.init()
        self.tile_size = tile_size
        self.cols = V_UNDERTHEHOOD.unitboard_tiles_w
        self.rows = V_UNDERTHEHOOD.unitboard_tiles_h
        
        # Calculate window size based on grid + UI space
        self.margin_top = 150
        self.margin_left = 50
        self.margin_right = 150 # Space for storage/info
        self.margin_bottom = 50
        
        self.width = self.cols * self.tile_size + self.margin_left + self.margin_right
        self.height = self.rows * self.tile_size + self.margin_top + self.margin_bottom
        
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Pixel Defenders Puzzle - Endless Mode Emulator")
        
        self.font_large = pygame.font.SysFont("Arial", 24, bold=True)
        self.font_medium = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 12, bold=True)

    def draw_state(self, engine):
        self.screen.fill(COLORS["BG"])
        self.draw_ui(engine)
        self.draw_grid()
        self.draw_units(engine)
        
        # Assuming cursor or hovered tile can be added later
        pygame.display.flip()

    def draw_ui(self, engine):
        # Top HUD
        score_txt = self.font_large.render(f"Score: {engine.score}", True, COLORS["TEXT"])
        turn_txt = self.font_large.render(f"Turn: {engine.total_turns}", True, COLORS["TEXT"])
        vip = engine.protectees[0] if engine.protectees else None
        hp_val = vip.hp if vip else 0
        hp_txt = self.font_large.render(f"VIP HP: {hp_val}", True, COLORS["TEXT"])
        
        self.screen.blit(score_txt, (20, 20))
        self.screen.blit(turn_txt, (250, 20))
        self.screen.blit(hp_txt, (400, 20))
        
        # Next Drop (Hand)
        drop_lbl = self.font_medium.render("Next Drop:", True, COLORS["TEXT"])
        self.screen.blit(drop_lbl, (20, 80))
        if engine.current_drop:
            self._draw_unit_icon(engine.current_drop, 120, 70, size=60)
            
        # Storage area (right side)
        storage_x = self.margin_left + self.cols * self.tile_size + 20
        storage_y = self.margin_top
        storage_lbl = self.font_medium.render("Stock", True, COLORS["TEXT"])
        self.screen.blit(storage_lbl, (storage_x, storage_y - 30))
        
        pygame.draw.rect(self.screen, COLORS["STORAGE_BG"], (storage_x, storage_y, self.tile_size, self.tile_size), border_radius=5)
        pygame.draw.rect(self.screen, COLORS["GRID"], (storage_x, storage_y, self.tile_size, self.tile_size), 2, border_radius=5)
        
        if engine.board.storage_slot.occupant:
            self._draw_unit_icon(engine.board.storage_slot.occupant, storage_x, storage_y, size=self.tile_size)

        # Undo Button
        undo_y = storage_y + self.tile_size + 20
        undo_color = (100, 200, 100) if engine.can_undo else (100, 100, 100)
        pygame.draw.rect(self.screen, undo_color, (storage_x, undo_y, self.tile_size, 40), border_radius=5)
        undo_txt = self.font_medium.render("UNDO", True, COLORS["TEXT_DARK"])
        self.screen.blit(undo_txt, (storage_x + 15, undo_y + 10))
        
        # Shop Area
        shop_start_y = undo_y + 60
        shop_lbl_txt = f"Stock ({engine.shop_purchases_left}/5 left)"
        shop_lbl = self.font_medium.render(shop_lbl_txt, True, COLORS["TEXT"])
        self.screen.blit(shop_lbl, (storage_x, shop_start_y - 25))
        
        for i in range(4):
            btn_y = shop_start_y + i * 45
            
            # Dim alpha if no purchases left
            bg_color = COLORS["STORAGE_BG"] if engine.shop_purchases_left > 0 else (30, 30, 40)
            pygame.draw.rect(self.screen, bg_color, (storage_x, btn_y, self.tile_size, 40), border_radius=4)
            pygame.draw.rect(self.screen, COLORS["GRID"], (storage_x, btn_y, self.tile_size, 40), 1, border_radius=4)
            
            if engine.shop_purchases_left > 0 and i < len(engine.shop_items):
                # Need a mini icon
                from core.board import Unit
                temp_u = Unit(engine.shop_items[i])
                self._draw_unit_icon(temp_u, storage_x, btn_y, size=40)

    def draw_grid(self):
        for row in range(self.rows):
            for col in range(self.cols):
                x = self.margin_left + col * self.tile_size
                y = self.margin_top + row * self.tile_size
                rect = (x, y, self.tile_size, self.tile_size)
                
                # Draw cell background and border
                pygame.draw.rect(self.screen, COLORS["BG"], rect)
                pygame.draw.rect(self.screen, COLORS["GRID"], rect, 1)

    def draw_units(self, engine):
        for row in range(self.rows):
            for col in range(self.cols):
                tile = engine.board.get_tile(col, row)
                if tile and not tile.is_free():
                    x = self.margin_left + col * self.tile_size
                    y = self.margin_top + row * self.tile_size
                    self._draw_unit_icon(tile.occupant, x, y, size=self.tile_size)

    def _draw_unit_icon(self, unit, x, y, size=80):
        center_x = x + size // 2
        center_y = y + size // 2
        radius = int(size * 0.4)
        
        # Background shape and color
        if isinstance(unit, str) or getattr(unit, 'kind_id', None) in [100, 101]: # VIP
            pygame.draw.polygon(self.screen, COLORS["VIP"], [
                (center_x, y + 10), (center_x - radius, y + size - 10), (center_x + radius, y + size - 10)
            ])
            label = "VIP"
            lbl_color = COLORS["TEXT_DARK"]
            
        elif unit.type == UnitTypes.OBSTACLE:
            if unit.kind_id == UnitsData.ObsStg1_ROCK:
                pygame.draw.rect(self.screen, (100, 100, 100), (x + 10, y + 10, size - 20, size - 20), border_radius=8)
                label = "ROCK"
            elif unit.kind_id == UnitsData.ObsStg1_TREE:
                pygame.draw.rect(self.screen, (34, 139, 34), (x + 10, y + 10, size - 20, size - 20), border_radius=8)
                label = "TREE"
            else:
                pygame.draw.rect(self.screen, COLORS["OBSTACLE"], (x + 10, y + 10, size - 20, size - 20), border_radius=8)
                label = "OBS"
            lbl_color = COLORS["TEXT"]
            
        elif unit.type == UnitTypes.MEGAPIXEL:
            pygame.draw.circle(self.screen, COLORS["MEGAPIXEL"], (center_x, center_y), radius)
            pygame.draw.circle(self.screen, COLORS["TEXT_DARK"], (center_x, center_y), radius, 2)
            label = "MEGA"
            lbl_color = COLORS["TEXT_DARK"]
            
        elif unit.type == UnitTypes.ANTIPIXEL:
            pygame.draw.circle(self.screen, COLORS["ANTIPIXEL"], (center_x, center_y), radius)
            pygame.draw.circle(self.screen, COLORS[LineageTypes.WARMONGER], (center_x, center_y), radius, 2)
            label = "ANTI"
            lbl_color = COLORS["TEXT"]
            
        elif unit.type == UnitTypes.BUFF:
            if unit.kind_id == UnitsData.BF_RNDLINEAGELOCK:
                # Draw a lock/shield shape (diamond for simplicity)
                pygame.draw.polygon(self.screen, (255, 140, 0), [ # Dark Orange
                    (center_x, y + 10), (x + size - 10, center_y), (center_x, y + size - 10), (x + 10, center_y)
                ])
                pygame.draw.polygon(self.screen, COLORS["TEXT"], [
                    (center_x, y + 10), (x + size - 10, center_y), (center_x, y + size - 10), (x + 10, center_y)
                ], 2)
                label = "LOCK"
                lbl_color = COLORS["TEXT_DARK"]
            else:
                pygame.draw.circle(self.screen, (255, 0, 255), (center_x, center_y), radius)
                label = "BUFF"
                lbl_color = COLORS["TEXT"]
            
        else:
            # Normal Pixel/Action unit
            color = COLORS.get(unit.lineage, COLORS["GRID"])
            
            if unit.level == 1:
                # Basic pixel - Small circle
                pygame.draw.circle(self.screen, color, (center_x, center_y), radius - 5)
            elif unit.level == 2:
                # Square
                pygame.draw.rect(self.screen, color, (x + 15, y + 15, size - 30, size - 30), border_radius=4)
            elif unit.level == 3:
                # Hexagon-like (simple polygon)
                pygame.draw.polygon(self.screen, color, [
                    (center_x, y + 10), (x + size - 10, center_y), (center_x, y + size - 10), (x + 10, center_y)
                ])
            elif unit.level >= 4:
                # Star-like or large circle with thick border
                pygame.draw.circle(self.screen, color, (center_x, center_y), radius)
                pygame.draw.circle(self.screen, COLORS["TEXT"], (center_x, center_y), radius, 3)

            # Text
            reg_data = UnitsData.registry.get(unit.kind_id, {})
            label = reg_data.get("abbr", f"ID{unit.kind_id}")
            lbl_color = COLORS["TEXT_DARK"] if unit.lineage in [LineageTypes.WISE, LineageTypes.MAGICAL] else COLORS["TEXT"]

        # Render Label
        txt_surf = self.font_small.render(label, True, lbl_color)
        txt_rect = txt_surf.get_rect(center=(center_x, center_y))
        self.screen.blit(txt_surf, txt_rect)
        
        # Render Level mark for generic units
        if getattr(unit, 'level', 0) > 0 and unit.type not in [UnitTypes.MEGAPIXEL, UnitTypes.ANTIPIXEL, UnitTypes.OBSTACLE]:
            lv_surf = self.font_small.render(f"L{unit.level}", True, COLORS["TEXT"])
            self.screen.blit(lv_surf, (x + 5, y + 5))
