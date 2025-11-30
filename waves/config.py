# config.py

DIALOGUE_CSV_PATH = 'dialogues.csv'
LANGUAGE = "fr"

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60
TILE_SIZE = 64
MAP_WIDTH = 50
MAP_HEIGHT = 50

# Colors
BLACK      = (0, 0, 0)
WHITE      = (255, 255, 255)
RED        = (255, 0, 0)
GREEN      = (0, 255, 0)
BLUE       = (0, 0, 255)
YELLOW     = (255, 255, 0)
PURPLE     = (128, 0, 128)
ORANGE     = (255, 165, 0)
BROWN      = (139, 69, 19)
DARK_GREEN = (0, 100, 0)
GRAY       = (128, 128, 128)
GOLD       = (212, 175, 55)
TURQUOISE  = (39, 245, 245)
GOLD       = (212, 175, 55)
TEAL       = (78, 205, 196)
WHITE      = (255, 255, 255)
GRAY       = (50, 50, 50)
PURPLE     = (179, 5, 242)
DARK_BLUE  = (3, 11, 166)


# sound volume
chest_open_sound = 0.5
money_collect_sound = 0.5
xp_collect_sound = 0.5
level_up_sound = 0.7
main_music = 0.4
nav_sound = 0.5
menu_select_sound = 0.5

# Element types for weapons and spirits
ELEMENTS = {
    "FIRE": RED,
    "WATER": BLUE,
    "EARTH": BROWN,
    "AIR": (200, 200, 255)
}
# Configuration des autels
# Configuration des autels
ALTAR_CONFIG = {
    'spawn_after_time': 30,  # Secondes avant premier autel
    'spawn_after_kills': 10,  # Kills avant premier autel  
    'chance_to_spawn': 0.3,   # Chance qu'un autel apparaisse
    'max_altars': 2,          # Nombre maximum d'autels simultanés
    'upgrade_costs': {
        'health': 50,
        'speed': 75, 
        'damage': 100,
        'heal': 30,
        'weapon_upgrade_base': 80
    }
}

# Configuration des dialogues (ajoutez ces clés)
"""DIALOGUE_CONFIG = {
    'csv_path': 'dialogues.csv',
    'default_language': 'fr',
    'dialogues': {
        'boss_warning': "L'air devient lourd... Le Boss approche!",
        'boss_defeated': "Victoire! Le Boss est vaincu! Passage au niveau suivant...",
        'upgrade_success': "Amélioration acquise!",
        'not_enough_money': "Pas assez d'argent pour cet achat..."
    }
}"""
DIALOGUE_CONFIG = {
    'csv_path': 'dialogues.csv',
    'default_language': 'fr'
}
# Configuration des touches manette
CONTROLLER_BUTTONS = {
    'confirm': 'A',           # Croix PS / A Xbox
    'cancel': 'B',            # Cercle PS / B Xbox
    'pause': 'START'
}

# Thèmes de map
# Dans MAP_THEMES, ajoutez pour chaque thème :

MAP_THEMES = {
    'forest': {
        'colors': [(34, 139, 34), (50, 205, 50)],
        'tile_border': (20, 100, 20),
        'enemy_path': 'images/forest/mob',
        'environment_path': 'images/forest/environment',
        'environment_density': 0.08,
        'tile_path': 'images/forest/tiles'  # ⭐ NOUVEAU
    },
    'water': {
        'colors': [(0, 105, 148), (0, 150, 200)],
        'tile_border': (0, 80, 120),
        'enemy_path': 'images/water/mob',
        'environment_path': 'images/water/environment',
        'environment_density': 0.05,
        'tile_path': 'images/water/tiles'  # ⭐ NOUVEAU
    },
    'ground': {
        'colors': [(139, 115, 85), (160, 135, 100)],
        'tile_border': (110, 90, 60),
        'enemy_path': 'images/ground/mob',
        'environment_path': 'images/ground/environment',
        'environment_density': 0.06,
        'tile_path': 'images/ground/tiles'  # ⭐ NOUVEAU
    },
    'lava': {
        'colors': [(178, 34, 34), (220, 60, 60)],
        'tile_border': (150, 40, 40),
        'enemy_path': 'images/lava/mob',
        'environment_path': 'images/lava/environment',
        'environment_density': 0.04,
        'tile_path': 'images/lava/tiles'  # ⭐ NOUVEAU
    },
    'boss': {
        'colors': [(75, 0, 130), (100, 0, 170)],
        'tile_border': (60, 0, 100),
        'enemy_path': 'images/boss/mob',
        'environment_path': 'images/boss/environment',
        'environment_density': 0.03,
        'tile_path': 'images/boss/tiles'  # ⭐ NOUVEAU
    }
}

# Niveaux du jeu
GAME_LEVELS = [
    {'theme': 'forest', 'duration': 300, 'name': 'Forêt Élémentaire'},       # 5 minutes
    {'theme': 'water', 'duration': 600, 'name': 'Océan Profond'},            # 10 minutes  
    {'theme': 'ground', 'duration': 900, 'name': 'Terres Arides'},           # 15 minutes
    {'theme': 'lava', 'duration': 1200, 'name': 'Volcan Enflammé'},          # 20 minutes
    {'theme': 'boss', 'duration': 1800, 'name': 'Antre du Boss Final'}       # 30 minutes
]
"""GAME_LEVELS = [
    {'theme': 'forest', 'duration': 30, 'name': 'Forêt Élémentaire'},       # 5 minutes
    {'theme': 'water', 'duration': 30, 'name': 'Océan Profond'},            # 10 minutes  
    {'theme': 'ground', 'duration': 30, 'name': 'Terres Arides'},           # 15 minutes
    {'theme': 'lava', 'duration': 30, 'name': 'Volcan Enflammé'}, 
    {'theme': 'boss', 'duration': 30, 'name': 'Antre du Boss Final'},         # 20 minutes
           # 30 minutes
]
"""
