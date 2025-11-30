# main.py

import pygame
import random
import math
import sys
import csv

from config import *
from gamepad_controller import Controller

# Initialize Pygame
pygame.init()
controller = Controller()

# ==================== NOUVELLE CLASSE : TIMER ====================
class GameTimer:
    def __init__(self):
        self.start_time = pygame.time.get_ticks()
        self.paused_time = 0
        self.pause_start = None
        self.is_paused = False
        
    def pause(self):
        if not self.is_paused:
            self.pause_start = pygame.time.get_ticks()
            self.is_paused = True
            
    def resume(self):
        if self.is_paused:
            self.paused_time += pygame.time.get_ticks() - self.pause_start
            self.is_paused = False
            self.pause_start = None
            
    def get_elapsed_time(self):
        """Retourne le temps écoulé en secondes"""
        current_time = pygame.time.get_ticks()
        if self.is_paused:
            return (self.pause_start - self.start_time - self.paused_time) / 1000
        return (current_time - self.start_time - self.paused_time) / 1000
    
    def get_formatted_time(self):
        """Retourne le temps au format MM:SS"""
        total_seconds = int(self.get_elapsed_time())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"
    
    def reset(self):
        self.start_time = pygame.time.get_ticks()
        self.paused_time = 0
        self.pause_start = None
        self.is_paused = False

# ==================== CLASSE PLAYER MODIFIÉE ====================
class Player:
    def __init__(self, x, y, sprite_manager=None):
        self.x = x
        self.y = y
        self.radius = 20
        self.speed = 5
        self.health = 100
        self.max_health = 100
        self.defense = 5
        self.attack = 5
        self.experience = 0
        self.level = 1
        self.experience_to_level = 100
        self.money = 0
        self.weapons = []
        self.passive_items = []
        self.color = PURPLE
        self.invincible = False
        self.invincible_timer = 0
        self.needs_level_up = False
        self.kills = 0
        # Animation du joueur
        self.sprite_manager = sprite_manager
        self.direction = 'right'  # Direction par défaut
        self.moving = False
        self.animation_frame = 0
        self.animation_timer = 0
        self.animation_speed = 5  # Plus petit = plus rapide
        # ⭐ AJOUT : Initialiser le rect pour les collisions
        self.rect = pygame.Rect(0, 0, self.radius * 2, self.radius * 2)
        self.rect.center = (x, y)
        try:
            self.level_up_sound = pygame.mixer.Sound("sounds/sound_effect/lvl_up.mp3")
            self.level_up_sound.set_volume(level_up_sound)
        except Exception as e:
            print(f"⚠ Impossible de charger le son de player lvl up: {e}")
            self.collect_sound = None
        
    def add_kill(self):
        """⭐ NOUVEAU : Ajoute un kill au compteur"""
        self.kills += 1
  
    def move(self, dx, dy, collidable_objects):
        # Déterminer la direction du mouvement
        self.moving = (dx != 0 or dy != 0)
        
        if self.moving:
            # Déterminer la direction principale
            if abs(dx) > abs(dy):
                self.direction = 'right' if dx > 0 else 'left'
            else:
                self.direction = 'down' if dy > 0 else 'up'
            
            # Animer seulement quand le joueur bouge
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.animation_timer = 0
                self.animation_frame = (self.animation_frame + 1) % 3  # 3 frames d'animation
        
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071
            
        new_x = self.x + dx * self.speed
        new_y = self.y + dy * self.speed

        """old_rect = self.rect.copy()
        self.rect.centerx = int(new_x)
        self.rect.centery = int(new_y)"""

        # ⭐ MODIFIED: Move and check collisions on each axis separately
        self.x += dx * self.speed
        self.rect.centerx = int(self.x)
        for obj in collidable_objects:
            if self.rect.colliderect(obj.rect):
                if dx > 0: self.rect.right = obj.rect.left
                if dx < 0: self.rect.left = obj.rect.right
                self.x = self.rect.centerx

        self.y += dy * self.speed
        self.rect.centery = int(self.y)
        for obj in collidable_objects:
            if self.rect.colliderect(obj.rect):
                if dy > 0: self.rect.bottom = obj.rect.top
                if dy < 0: self.rect.top = obj.rect.bottom
                self.y = self.rect.centery
        
        """if 0 <= new_x <= MAP_WIDTH * TILE_SIZE:
            self.x = new_x
        if 0 <= new_y <= MAP_HEIGHT * TILE_SIZE:
            self.y = new_y"""
    
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        # Utiliser le sprite si disponible
        if self.sprite_manager:
            sprite = self.sprite_manager.get_player_sprite(self.direction, self.animation_frame)
            if sprite:
                sprite_rect = sprite.get_rect(center=(int(screen_x), int(screen_y)))
                screen.blit(sprite, sprite_rect)
                
                # Barre de vie au-dessus du sprite
                bar_width = 40
                bar_height = 6
                health_ratio = self.health / self.max_health
                health_y = screen_y - 40  # Au-dessus du sprite
                
                pygame.draw.rect(screen, RED, (screen_x - bar_width//2, health_y, bar_width, bar_height))
                pygame.draw.rect(screen, GREEN, (screen_x - bar_width//2, health_y, bar_width * health_ratio, bar_height))
                return
        
        # Fallback sur la forme géométrique
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)
        
        bar_width = 40
        bar_height = 6
        health_ratio = self.health / self.max_health
        pygame.draw.rect(screen, RED, (screen_x - bar_width//2, screen_y - self.radius - 10, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (screen_x - bar_width//2, screen_y - self.radius - 10, bar_width * health_ratio, bar_height))
            
    def gain_experience(self, amount):
        self.experience += amount
        if self.experience >= self.experience_to_level:
            self.needs_level_up = True
            return True
        return False
            
    def level_up(self):
        if self.level_up_sound:
            self.level_up_sound.play()
        self.level += 1
        self.experience -= self.experience_to_level
        
        base_increase = 50
        self.experience_to_level += base_increase + (self.level * 10)
        
        if self.experience_to_level > 10000:
            self.experience_to_level = 10000
            
        self.max_health += 10
        self.health = self.max_health
        self.needs_level_up = False
        return True
        
    def take_damage(self, amount):
        if not self.invincible:
            self.health -= amount
            self.invincible = True
            self.invincible_timer = 60
            return True
        return False
        
    def update(self):
        if self.invincible:
            self.invincible_timer -= 1
            if self.invincible_timer <= 0:
                self.invincible = False


# ==================== CLASSE DIALOGUE ====================
class DialogueSystem:
    def __init__(self, csv_path, language):
        self.csv_path = csv_path
        self.language = language
        self.dialogues = {}
        self.active = False
        self.current_dialogue_key = None
        self.current_dialogue_lines = []
        self.current_line_index = 0
        self.font = pygame.font.SysFont(None, 28)
        self.load_dialogues()

    def load_dialogues(self):
        with open(self.csv_path, newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                key = row['key']
                lang = row['language']
                text = row['text']
                if lang == self.language:
                    if key not in self.dialogues:
                        self.dialogues[key] = []
                    self.dialogues[key].append(text)

    def start_dialogue(self, dialogue_key):
        if dialogue_key in self.dialogues:
            self.current_dialogue_key = dialogue_key
            self.current_dialogue_lines = self.dialogues[dialogue_key]
            self.current_line_index = 0
            self.active = True

    def next_line(self):
        self.current_line_index += 1
        if self.current_line_index >= len(self.current_dialogue_lines):
            self.active = False
            return False  # Plus de lignes
        return True  # Il reste des lignes

    def draw(self, screen):
        if self.active:
            # Fond du dialogue
            dialogue_rect = pygame.Rect(50, SCREEN_HEIGHT - 150, SCREEN_WIDTH - 100, 100)
            pygame.draw.rect(screen, (0, 0, 0, 200), dialogue_rect)
            pygame.draw.rect(screen, WHITE, dialogue_rect, 2)

            # Texte
            text = self.current_dialogue_lines[self.current_line_index]
            text_surface = self.font.render(text, True, WHITE)
            screen.blit(text_surface, (dialogue_rect.x + 20, dialogue_rect.y + 20))

            # Instruction pour continuer
            continue_text = self.font.render("Appuyez sur A pour continuer...", True, YELLOW)
            screen.blit(continue_text, (dialogue_rect.x + 20, dialogue_rect.y + 60))

class DialogueManager:
    def __init__(self, csv_path, language='fr'):
        self.dialogues = {}
        self.current_dialogue = None
        self.current_line = None
        self.active = False
        self.font = pygame.font.SysFont(None, 28)
        self.character_font = pygame.font.SysFont(None, 24)
        self.language = language
        
        # Système de typing
        self.typing_active = False
        self.full_text = ""
        self.displayed_text = ""
        self.typing_speed = 2  # Caractères par frame
        self.typing_timer = 0
        self.current_char_index = 0
        
        # Son de typing
        self.typing_sound = None
        self.sound_counter = 0
        self.sound_interval = 3  # Son tous les 3 caractères
        
        self.load_dialogues(csv_path)
        self.create_typing_sound()
    
    def create_typing_sound(self):
        """Crée un son de beep synthétique pour le typing"""
        try:
            import numpy as np
            
            # Fréquence du beep
            frequency = 800  # Hz
            sample_rate = 22050
            duration = 0.03  # 30ms - très court
            
            # Générer le beep
            t = np.linspace(0, duration, int(sample_rate * duration))
            wave = np.sin(2 * np.pi * frequency * t)
            
            # Envelope pour éviter les clics
            envelope = np.exp(-t * 50)
            wave = wave * envelope
            
            # Convertir en int16 stéréo
            wave = (wave * 32767 * 0.3).astype(np.int16)
            stereo = np.column_stack((wave, wave))
            
            self.typing_sound = pygame.sndarray.make_sound(stereo)
            self.typing_sound.set_volume(0.2)
            print("✓ Son de typing créé avec succès")
            
        except Exception as e:
            print(f"⚠ Impossible de créer le son: {e}")
            self.typing_sound = None
    
    def load_dialogues(self, csv_path):
        """Charge les dialogues depuis le CSV"""
        try:
            with open(csv_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    if row['language'] == self.language:
                        dialogue_id = row['id']
                        self.dialogues[dialogue_id] = {
                            'character': row['character'],
                            'text': row['text'],
                            'next_id': row['next_id']
                        }
            print(f"✓ Dialogues chargés: {len(self.dialogues)} lignes")
        except Exception as e:
            print(f"✗ Erreur chargement dialogues: {e}")
            self.dialogues = {
                'boss_intro': {
                    'character': 'Gardien', 
                    'text': 'Un boss apparaît !',
                    'next_id': 'end'
                }
            }
    
    def start_dialogue(self, dialogue_id):
        """Démarre un dialogue avec effet de typing"""
        if dialogue_id not in self.dialogues:
            print(f"⚠ Dialogue '{dialogue_id}' introuvable")
            return False
        
        self.current_dialogue = dialogue_id
        self.current_line = self.dialogues[dialogue_id]
        self.active = True
        
        # Réinitialiser le typing
        self.full_text = self.current_line['text']
        self.displayed_text = ""
        self.typing_active = True
        self.current_char_index = 0
        self.typing_timer = 0
        self.sound_counter = 0
        
        print(f"📖 Dialogue démarré: {dialogue_id}")
        return True
    
    def start_random_boss_dialogue(self, boss_name):
        """Démarre un dialogue aléatoire pour un boss spécifique"""
        # Chercher les dialogues avec "random" dans l'ID
        random_dialogues = []
        
        for dialogue_id in self.dialogues.keys():
            if boss_name in dialogue_id and 'random' in dialogue_id:
                random_dialogues.append(dialogue_id)
        
        if random_dialogues:
            chosen = random.choice(random_dialogues)
            print(f"🎲 Dialogue aléatoire choisi: {chosen}")
            return self.start_dialogue(chosen)
        else:
            print(f"⚠ Pas de dialogues aléatoires pour '{boss_name}'")
            return self.start_dialogue(f"{boss_name}_intro")
    
    def skip_typing(self):
        """Affiche tout le texte d'un coup"""
        if self.typing_active:
            self.displayed_text = self.full_text
            self.typing_active = False
            print("⏩ Typing skippé")
    
    def next_line(self):
        """Passe à la ligne suivante"""
        # Si on est en train de taper, afficher tout d'abord
        if self.typing_active:
            self.skip_typing()
            return True  # Reste sur la même ligne
        
        # Sinon, passer à la ligne suivante
        if self.current_line and self.current_line['next_id'] != 'end':
            next_id = self.current_line['next_id']
            print(f"➡️ Passage à: {next_id}")
            return self.start_dialogue(next_id)
        else:
            print("✓ Dialogue terminé")
            self.active = False
            return False
    
    def update(self):
        """Met à jour l'animation de typing"""
        if not self.active or not self.typing_active:
            return
        
        # Ajouter des caractères selon la vitesse
        for _ in range(self.typing_speed):
            if self.current_char_index < len(self.full_text):
                self.displayed_text += self.full_text[self.current_char_index]
                self.current_char_index += 1
                
                # Jouer un son tous les X caractères
                self.sound_counter += 1
                if self.sound_counter >= self.sound_interval:
                    self.sound_counter = 0
                    if self.typing_sound:
                        try:
                            self.typing_sound.play()
                        except:
                            pass
            else:
                # Typing terminé
                self.typing_active = False
                break
    
    def draw(self, screen):
        """Dessine la boîte de dialogue"""
        if not self.active:
            return
        
        SCREEN_WIDTH = screen.get_width()
        SCREEN_HEIGHT = screen.get_height()
        
        # Boîte de dialogue
        dialogue_rect = pygame.Rect(50, SCREEN_HEIGHT - 180, SCREEN_WIDTH - 100, 130)
        
        # Fond avec transparence
        bg_surface = pygame.Surface((dialogue_rect.width, dialogue_rect.height), pygame.SRCALPHA)
        bg_surface.fill((0, 0, 0, 220))
        screen.blit(bg_surface, dialogue_rect.topleft)
        
        # Bordure dorée
        pygame.draw.rect(screen, (255, 215, 100), dialogue_rect, 3)
        
        if self.current_line:
            # Nom du personnage avec fond coloré
            name_text = self.character_font.render(
                self.current_line['character'], 
                True, 
                (255, 255, 255)
            )
            name_bg = pygame.Rect(
                dialogue_rect.x + 20, 
                dialogue_rect.y + 10,
                name_text.get_width() + 20,
                name_text.get_height() + 10
            )
            pygame.draw.rect(screen, (50, 50, 100), name_bg)
            pygame.draw.rect(screen, (255, 215, 100), name_bg, 2)
            screen.blit(name_text, (name_bg.x + 10, name_bg.y + 5))
            
            # Texte du dialogue
            text_surface = self.font.render(self.displayed_text, True, (255, 255, 255))
            screen.blit(text_surface, (dialogue_rect.x + 20, dialogue_rect.y + 50))
            
            # Indicateur de continuation (flèche clignotante)
            if not self.typing_active:
                blink_phase = (pygame.time.get_ticks() // 400) % 2
                if blink_phase == 0:
                    arrow = self.character_font.render("▼", True, (255, 215, 100))
                    screen.blit(arrow, (dialogue_rect.right - 40, dialogue_rect.bottom - 35))
        
        # Instructions
        if self.typing_active:
            instruction = "ESPACE/A : afficher tout"
        else:
            instruction = "ESPACE/A : continuer"
        
        inst_text = self.character_font.render(instruction, True, (200, 200, 200))
        screen.blit(inst_text, (dialogue_rect.x + 20, dialogue_rect.bottom - 25))

# ==================== CLASSE AUTEL ====================
class Altar:
    def __init__(self, x, y, altar_type="boss", sprite_manager=None):
        self.x = x
        self.y = y
        self.radius = 50
        self.altar_type = altar_type
        self.activated = False
        self.sprite_manager = sprite_manager
        self.pulse_timer = 0
        self.pulse_speed = 5
        self.glow_intensity = 0
        
        # Couleurs selon le type
        self.colors = {
            'boss': {'main': (200, 0, 0), 'glow': (255, 50, 50)},
            'elemental': {'main': (0, 100, 200), 'glow': (50, 150, 255)},
            'heal': {'main': (0, 200, 0), 'glow': (50, 255, 50)},
            'upgrade': {'main': (200, 200, 0), 'glow': (255, 255, 50)}
        }
        
        self.animation_frame = 0
        self.animation_timer = 0
        # Charger le sprite
        self.sprite = None
        if sprite_manager:
            self.sprite = sprite_manager.get_altar_sprite(altar_type)
        
    def update(self):
        """Animation de pulsation"""
        self.pulse_timer += 1
        self.glow_intensity = (math.sin(self.pulse_timer / self.pulse_speed) + 1) / 2
        
        # Animation du sprite (changement de frame lent)
        self.animation_timer += 1
        if self.animation_timer >= 20:  # Changer de frame toutes les 20 updates
            self.animation_timer = 0
            self.animation_frame = (self.animation_frame + 1) % 3  # 3 frames d'animation
        
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        # Utiliser le sprite si disponible
        if self.sprite:
            # Effet de glow pulsé
            if self.glow_intensity > 0.5:
                # Créer une surface pour l'effet de glow
                glow_size = int(100 * (1 + self.glow_intensity * 0.2))
                glow_surface = pygame.Surface((glow_size, glow_size), pygame.SRCALPHA)
                
                # Dessiner un cercle de glow
                glow_color = (*self.colors.get(self.altar_type, self.colors['boss'])['glow'], 
                             int(150 * self.glow_intensity))
                pygame.draw.circle(glow_surface, glow_color, 
                                 (glow_size//2, glow_size//2), glow_size//2)
                
                screen.blit(glow_surface, 
                          (screen_x - glow_size//2, screen_y - glow_size//2))
            
            # Dessiner le sprite de l'autel
            sprite_rect = self.sprite.get_rect(center=(int(screen_x), int(screen_y)))
            screen.blit(self.sprite, sprite_rect)
            
        else:
            # Fallback sur les formes géométriques (votre code existant)
            color_config = self.colors.get(self.altar_type, self.colors['boss'])
            
            # Effet de glow
            glow_radius = int(self.radius * (1 + self.glow_intensity * 0.3))
            glow_surface = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(glow_surface, (*color_config['glow'], 100), 
                              (glow_radius, glow_radius), glow_radius)
            screen.blit(glow_surface, (screen_x - glow_radius, screen_y - glow_radius))
            
            # Cercle principal
            pygame.draw.circle(screen, color_config['main'], (int(screen_x), int(screen_y)), self.radius)
            pygame.draw.circle(screen, (255, 255, 255), (int(screen_x), int(screen_y)), self.radius, 3)
            
            # Symbole selon le type
            if self.altar_type == "boss":
                pygame.draw.circle(screen, (50, 50, 50), (int(screen_x), int(screen_y)), 20)
                pygame.draw.circle(screen, (255, 0, 0), (int(screen_x - 8), int(screen_y - 5)), 4)
                pygame.draw.circle(screen, (255, 0, 0), (int(screen_x + 8), int(screen_y - 5)), 4)
            else:
                pygame.draw.circle(screen, (255, 255, 255), (int(screen_x), int(screen_y)), 15, 2)
    
    def activate(self, player):
        # Les autels boutique (non-boss) peuvent être réactivés
        if self.altar_type == "boss":
            if self.activated:
                return None
            self.activated = True
            return self.activate_boss_altar(player)
        
        # Autels boutique : toujours activables
        if self.altar_type == "heal":
            return self.activate_heal_altar(player)
        elif self.altar_type == "upgrade":
            return self.activate_upgrade_altar(player)
        else:
            return self.activate_elemental_altar(player)
    
    def activate_boss_altar(self, player):
        print("⚡ Autel du Boss activé ! Le boss arrive...")
        return {"type": "boss_summon", "message": "L'autel invoque un puissant boss!"}
    
    def activate_heal_altar(self, player):
        cost = 50  # ⭐ NOUVEAU : Coût pour le soin
        if player.money >= cost:
            player.money -= cost
            player.health = player.max_health
            print("💚 Autel de Soin activé ! Santé restaurée.")
            return {"type": "heal", "message": f"Votre santé est restaurée pour {cost} pièces!"}
        else:
            print("❌ Pas assez d'argent pour le soin !")
            return {"type": "heal_failed", "message": f"Pas assez d'argent! Il faut {cost} pièces."}
    
    def activate_upgrade_altar(self, player):
        if player.weapons:
            weapon = random.choice(player.weapons)
            if weapon.level_up():
                print(f"🔺 Autel d'Amélioration ! {weapon.name} niveau {weapon.level}")
                return {"type": "upgrade", "message": f"{weapon.name} amélioré niveau {weapon.level}!"}
        return None
    
    def activate_elemental_altar(self, player):
        elements = ["FIRE", "WATER", "EARTH", "AIR"]
        available_elements = [e for e in elements if e not in [w.element for w in player.weapons]]
        
        if available_elements:
            element = random.choice(available_elements)
            weapon_name = f"{element.capitalize()} Spirit"
            player.weapons.append(Weapon(weapon_name, element, 15, 40))
            print(f"🌀 Autel Élémentaire ! {weapon_name} obtenu.")
            return {"type": "element", "message": f"Vous obtenez {weapon_name}!"}
        return None

class Enemy:
    def __init__(self, x, y, enemy_type="basic", sprite_manager=None):
        self.x = x
        self.y = y
        self.type = enemy_type
        self.set_stats_by_type()
        self.color = random.choice(list(ELEMENTS.values()))
        self.attack_cooldown = 0
        # Gestion des sprites animés
        self.animated_sprite = None
        if sprite_manager is not None:
            self.sprite_manager = sprite_manager
            self.animated_sprite = sprite_manager.get_animated_sprite(enemy_type)
        
    def set_stats_by_type(self):
        if self.type == "basic":
            self.radius = 15
            self.speed = 2
            self.health = 30
            self.max_health = 30
            self.damage = 10
            self.experience_value = 20
            self.money_value = 5
            self.scale = (30, 30)
        elif self.type == "fast":
            self.radius = 12
            self.speed = 3.5
            self.health = 20
            self.max_health = 20
            self.damage = 8
            self.experience_value = 15
            self.money_value = 3
            self.scale = (24, 24)
        elif self.type == "tank":
            self.radius = 25
            self.speed = 1.2
            self.health = 80
            self.max_health = 80
            self.damage = 15
            self.experience_value = 40
            self.money_value = 10
            self.scale = (50, 50)
            
    def move_towards_player(self, player_x, player_y):
        dx = player_x - self.x
        dy = player_y - self.y
        dist = max(0.1, math.sqrt(dx*dx + dy*dy))
        
        dx /= dist
        dy /= dist
        
        self.x += dx * self.speed
        self.y += dy * self.speed
        # Met à jour l'animation avec la direction du mouvement
        if self.animated_sprite:
            self.animated_sprite.update(dx, dy)
        
    def take_damage(self, amount):
        self.health -= amount
        return self.health <= 0
        
    def update(self, player_x, player_y):
        self.move_towards_player(player_x, player_y)
        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
            
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y

        # Utilise le sprite animé si disponible
        if self.animated_sprite:
            sprite = self.animated_sprite.get_current_sprite()
            if sprite:
                sprite_rect = sprite.get_rect(center=(int(screen_x), int(screen_y)))
                screen.blit(sprite, sprite_rect)
                
                # Dessine la barre de vie au-dessus du sprite
                bar_width = 30
                bar_height = 4
                health_ratio = self.health / self.max_health
                health_y = screen_y - self.radius - 15  # Un peu plus haut pour le sprite
                
                pygame.draw.rect(screen, RED, (screen_x - bar_width//2, health_y, bar_width, bar_height))
                pygame.draw.rect(screen, GREEN, (screen_x - bar_width//2, health_y, bar_width * health_ratio, bar_height))
                return
        
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)
        
        bar_width = 30
        bar_height = 4
        health_ratio = self.health / self.max_health
        pygame.draw.rect(screen, RED, (screen_x - bar_width//2, screen_y - self.radius - 8, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (screen_x - bar_width//2, screen_y - self.radius - 8, bar_width * health_ratio, bar_height))

class Projectile:
    def __init__(self, x, y, dx, dy, damage, element, speed=8, radius=5):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.damage = damage
        self.element = element
        self.speed = speed
        self.radius = radius
        self.color = ELEMENTS.get(element, WHITE)
        self.lifetime = 180
        
    def update(self):
        self.x += self.dx * self.speed
        self.y += self.dy * self.speed
        self.lifetime -= 1
        return self.lifetime <= 0
        
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)

class ExperienceOrb:
    def __init__(self, x, y, value, sprite_manager=None):
        self.x = x
        self.y = y
        self.value = value
        self.radius = 8
        self.color = TURQUOISE
        self.magnet_radius = 100
        self.sprite_manager = sprite_manager

        try:
            self.collect_sound = pygame.mixer.Sound("sounds/sound_effect/xp.mp3")
            self.collect_sound.set_volume(xp_collect_sound)
        except Exception as e:
            print(f"⚠ Impossible de charger le son de experience_orb: {e}")
            self.collect_sound = None
        
    def update(self, player_x, player_y):
        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist < self.magnet_radius:
            speed = min(5, self.magnet_radius - dist) / 10
            dx /= dist
            dy /= dist
            self.x += dx * speed
            self.y += dy * speed
            
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        # ⭐ CORRECTION : Utiliser le bon sprite et vérifier si sprite_manager existe
        if self.sprite_manager:
            sprite = self.sprite_manager.get_sprite('experience_orb')  # ⭐ CORRECTION : 'experience_orb' au lieu de 'chest_open'
            
            if sprite:
                sprite_rect = sprite.get_rect(center=(int(screen_x), int(screen_y)))
                screen.blit(sprite, sprite_rect)
                return
        
        # Fallback sur la forme géométrique
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)
        
class Money:
    def __init__(self, x, y, value, sprite_manager=None):
        self.sprite_manager = sprite_manager
        self.x = x
        self.y = y
        self.value = value
        self.radius = 6
        self.color = YELLOW
        self.magnet_radius = 80

        try:
            self.collect_sound = pygame.mixer.Sound("sounds/sound_effect/money.mp3")
            self.collect_sound.set_volume(money_collect_sound)
        except Exception as e:
            print(f"⚠ Impossible de charger le son de money: {e}")
            self.collect_sound = None
        
    def update(self, player_x, player_y):
        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        
        if dist < self.magnet_radius:
            speed = min(4, self.magnet_radius - dist) / 10
            dx /= dist
            dy /= dist
            self.x += dx * speed
            self.y += dy * speed
            

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        # ⭐ CORRECTION : Utiliser le bon sprite et vérifier si sprite_manager existe
        if self.sprite_manager:
            sprite = self.sprite_manager.get_sprite('money')  # ⭐ CORRECTION : 'experience_orb' au lieu de 'chest_open'
            
            if sprite:
                sprite_rect = sprite.get_rect(center=(int(screen_x), int(screen_y)))
                screen.blit(sprite, sprite_rect)
                return
        
        # Fallback sur la forme géométrique
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)


class Chest:
    def __init__(self, x, y, sprite_manager=None):
        self.x = x
        self.y = y
        self.width = 30
        self.height = 20
        self.color = BROWN
        self.opened = False
        self.contents = self.generate_contents()
        
        # ⭐ NOUVEAU
        self.sprite_manager = sprite_manager
        # Charger le son d'ouverture du coffre
        try:
            self.open_sound = pygame.mixer.Sound("sounds/sound_effect/wooden-trunk-latch-1-183944.mp3")  # Remplace par le chemin de ton fichier son
            self.open_sound.set_volume(chest_open_sound)  # Ajuste le volume si nécessaire
        except Exception as e:
            print(f"⚠ Impossible de charger le son du coffre: {e}")
            self.open_sound = None
        
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if self.sprite_manager:
            # Utiliser les sprites pour le coffre
            if not self.opened:
                sprite = self.sprite_manager.get_sprite('chest_closed')
            else:
                sprite = self.sprite_manager.get_sprite('chest_open')
            
            if sprite:
                sprite_rect = sprite.get_rect(center=(int(screen_x), int(screen_y)))
                screen.blit(sprite, sprite_rect)
                return
        
        # Fallback sur les formes géométriques
        if not self.opened:
            pygame.draw.rect(screen, self.color, (screen_x - self.width//2, screen_y - self.height//2, self.width, self.height))
            pygame.draw.rect(screen, (100, 50, 0), (screen_x - self.width//2, screen_y - self.height//2, self.width, self.height//3))
        else:
            pygame.draw.rect(screen, (150, 75, 0), (screen_x - self.width//2, screen_y - self.height//2, self.width, self.height))
        
    def generate_contents(self):
        contents = {
            "money": random.randint(20, 50),
            "experience": random.randint(50, 100)
        }
        
        """if random.random() < 0.3:
            contents["item"] = random.choice(["Fire Spirit", "Water Spirit", "Earth Spirit", "Air Spirit"])"""
            
        return contents
        
    def open(self, player):
        if not self.opened:
            self.opened = True
            if self.open_sound:
                self.open_sound.play()
            player.money += self.contents["money"]
            player.gain_experience(self.contents["experience"])
            
            if "item" in self.contents:
                return self.contents["item"]
        return None
        
    
class Weapon:
    def __init__(self, name, element, damage, cooldown, projectile_speed=8):
        self.name = name
        self.element = element
        self.damage = damage
        self.cooldown = cooldown
        self.cooldown_timer = 0
        self.projectile_speed = projectile_speed
        self.level = 1
        self.max_level = 5
        
    def update(self, player_x, player_y, enemies):
        projectiles = []
        
        if self.cooldown_timer <= 0:
            nearest_enemy = None
            min_dist = float('inf')
            
            for enemy in enemies:
                dx = enemy.x - player_x
                dy = enemy.y - player_y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist < min_dist:
                    min_dist = dist
                    nearest_enemy = enemy
                    
            if nearest_enemy and min_dist < 500:
                dx = nearest_enemy.x - player_x
                dy = nearest_enemy.y - player_y
                dist = max(0.1, math.sqrt(dx*dx + dy*dy))
                
                dx /= dist
                dy /= dist
                
                projectiles.append(Projectile(
                    player_x, player_y, dx, dy, 
                    self.damage, self.element, 
                    self.projectile_speed
                ))
                
                self.cooldown_timer = self.cooldown
        else:
            self.cooldown_timer -= 1
            
        return projectiles
        
    def level_up(self):
        if self.level < self.max_level:
            self.level += 1
            self.damage = int(self.damage * 1.5)
            self.cooldown = max(5, self.cooldown - 2)
            return True
        return False

# ==================== CLASSE SPRITE MANAGER ====================
class SpriteManager:
    def __init__(self, current_theme='forest'):
        self.sprites = {}
        self.animated_sprites = {}
        self.altar_sprites = {}
        self.player_sprites = {}
        self.current_theme = current_theme
        self.environment_sprites = {}
        self.tiles = {}  # Nouveau: stocker les tiles
        
        self.load_sprites()
        self.load_animated_sprites()
        self.load_altar_sprites()
        self.load_player_sprites()
        self.load_environment_sprites()
        self.load_tiles(current_theme)

    def set_theme(self, new_theme):
        """Change le thème et recharge les sprites"""
        if new_theme != self.current_theme:
            self.current_theme = new_theme
            self.animated_sprites = {}  # Vider les sprites animés
            self.environment_sprites = {}
            self.tiles = {}

            self.load_animated_sprites()
            self.load_environment_sprites()
            self.load_tiles(new_theme)  # Charger les tiles du nouveau thème
            print(f"🎨 Thème changé: {new_theme}")

    def load_animated_sprites(self):
        """Charge les sprites animés pour les ennemis du thème actuel"""
        base_path = MAP_THEMES[self.current_theme]['enemy_path']
        
        # Configuration pour chaque type d'ennemi - adaptable par thème
        enemy_config = {
            "basic": {"type": self.get_enemy_type('basic'), "scale": (60, 60), "frame_count": 3, "animation_speed": 40},
            "fast": {"type": self.get_enemy_type('fast'), "scale": (50, 50), "frame_count": 3, "animation_speed": 30},
            "tank": {"type": self.get_enemy_type('tank'), "scale": (70, 70), "frame_count": 3, "animation_speed": 50}
        }
        
        for enemy_key, config in enemy_config.items():
            try:
                animated_sprite = AnimatedSprite(
                    base_path=base_path,
                    enemy_type=config["type"],
                    frame_count=config["frame_count"],
                    animation_speed=config["animation_speed"],
                    scale=config["scale"]
                )
                if any(animated_sprite.animations[direction] for direction in ['down', 'up', 'left', 'right']):
                    self.animated_sprites[enemy_key] = animated_sprite
                    print(f"✓ Sprite animé chargé pour {enemy_key} ({self.current_theme})")
                else:
                    print(f"⚠ Aucune animation chargée pour {enemy_key}")
            except Exception as e:
                print(f"✗ Erreur chargement sprite animé {enemy_key}: {e}")

    def get_enemy_type(self, enemy_class):
        """Retourne le type d'ennemi selon le thème"""
        # Vous pouvez adapter les types d'ennemis par thème
        theme_enemies = {
            'forest': {'basic': 'wolf', 'fast': 'spider', 'tank': 'treant'},
            'water': {'basic': 'shark', 'fast': 'fish_6', 'tank': 'kraken'},
            'ground': {'basic': 'scorpion', 'fast': 'snake', 'tank': 'golem'},
            'lava': {'basic': 'lava_worm', 'fast': 'fire_spirit', 'tank': 'lava_worm'},
            'boss': {'basic': 'minion', 'fast': 'elite', 'tank': 'boss'}
        }
        return theme_enemies.get(self.current_theme, {}).get(enemy_class, enemy_class)
    
    def load_sprites(self):
        """Charge tous les sprites du jeu"""
        try:
            # Sprites des objets (commun à tous les thèmes)
            self.sprites['money'] = pygame.image.load("images/items/money.png").convert_alpha()
            self.sprites['money'] = pygame.transform.scale(self.sprites['money'], (12, 12))

            self.sprites['experience_orb'] = pygame.image.load("images/items/xp.png").convert_alpha()
            self.sprites['experience_orb'] = pygame.transform.scale(self.sprites['experience_orb'], (16, 16))
            
            self.sprites['chest_closed'] = pygame.image.load("images/chest/chest_closed.png").convert_alpha()
            self.sprites['chest_closed'] = pygame.transform.scale(self.sprites['chest_closed'], (50, 40))
            
            self.sprites['chest_open'] = pygame.image.load("images/chest/chest_open.png").convert_alpha()
            self.sprites['chest_open'] = pygame.transform.scale(self.sprites['chest_open'], (50, 40))
            
            print("✓ Tous les sprites statiques chargés avec succès!")
            
        except pygame.error as e:
            print(f"✗ Erreur lors du chargement des sprites: {e}")
            print("✓ Utilisation des formes géométriques par défaut")
    
    def get_sprite(self, sprite_name):
        """Retourne un sprite par son nom"""
        return self.sprites.get(sprite_name)
    
    def get_animated_sprite(self, enemy_type):
        """Retourne un sprite animé pour un type d'ennemi"""
        return self.animated_sprites.get(enemy_type)

    def load_altar_sprites(self):
        """Charge les sprites pour les autels"""
        try:
            # Autels boutique
            self.altar_sprites['heal'] = pygame.image.load("images/altars/shop/altar_heal.png").convert_alpha()
            self.altar_sprites['upgrade'] = pygame.image.load("images/altars/shop/altar_upgrade.png").convert_alpha()
            self.altar_sprites['elemental'] = pygame.image.load("images/altars/shop/altar_elemental.png").convert_alpha()
            
            # Autel boss
            self.altar_sprites['boss'] = pygame.image.load("images/altars/boss/altar_boss.png").convert_alpha()
            
            # Redimensionner les autels
            for key in self.altar_sprites:
                self.altar_sprites[key] = pygame.transform.scale(self.altar_sprites[key], (100, 100))
            
            print("✓ Sprites d'autels chargés avec succès!")
            
        except pygame.error as e:
            print(f"✗ Erreur chargement sprites autels: {e}")

    def load_player_sprites(self):
        """Charge les sprites du personnage principal"""
        try:
            # Charger les sprites pour chaque direction
            directions = ['down', 'up', 'left', 'right']
            self.player_sprites = {direction: [] for direction in directions}
            
            for direction in directions:
                # Charger 3 frames d'animation pour chaque direction
                for i in range(4):
                    path = f"images/character/main_char/main/{direction}/{direction}_{i}.png"
                    sprite = pygame.image.load(path).convert_alpha()
                    sprite = pygame.transform.scale(sprite, (60, 60))  # Taille du joueur
                    self.player_sprites[direction].append(sprite)
            
            print("✓ Sprites du joueur chargés avec succès!")
            
        except pygame.error as e:
            print(f"✗ Erreur chargement sprites joueur: {e}")
            # Fallback : créer des sprites de secours
            self.create_fallback_player_sprites()

    def create_fallback_player_sprites(self):
        """Crée des sprites de secours pour le joueur"""
        directions = ['down', 'up', 'left', 'right']
        self.player_sprites = {direction: [] for direction in directions}
        
        for direction in directions:
            for i in range(3):
                # Créer une surface colorée avec une flèche indiquant la direction
                surface = pygame.Surface((60, 60), pygame.SRCALPHA)
                color = PURPLE
                
                # Dessiner un cercle de base
                pygame.draw.circle(surface, color, (30, 30), 20)
                
                # Ajouter une flèche selon la direction
                if direction == 'down':
                    pygame.draw.polygon(surface, WHITE, [(25, 35), (30, 45), (35, 35)])
                elif direction == 'up':
                    pygame.draw.polygon(surface, WHITE, [(25, 25), (30, 15), (35, 25)])
                elif direction == 'left':
                    pygame.draw.polygon(surface, WHITE, [(20, 25), (30, 30), (20, 35)])
                elif direction == 'right':
                    pygame.draw.polygon(surface, WHITE, [(40, 25), (30, 30), (40, 35)])
                
                self.player_sprites[direction].append(surface)

    def get_altar_sprite(self, altar_type):
        """Retourne le sprite pour un type d'autel"""
        return self.altar_sprites.get(altar_type)

    def get_player_sprite(self, direction, frame):
        """Retourne le sprite du joueur pour une direction et frame donnée"""
        if direction in self.player_sprites and frame < len(self.player_sprites[direction]):
            return self.player_sprites[direction][frame]
        return None

    def load_environment_sprites(self):
        """Charge les sprites d'environnement selon le thème"""
        try:
            theme_config = MAP_THEMES[self.current_theme]
            environment_path = theme_config.get('environment_path', 'images/environment')
            
            print(f"🌳 Chargement de l'environnement pour le thème: {self.current_theme}")
            print(f"📁 Chemin: {environment_path}")

            # Types d'environnement selon le thème
            theme_environments = {
                'forest': ['tree', 'round_tree', 'rock', 'stump', 'bush', 'flower'],
                'water': ['coral', 'seaweed', 'rock', 'shell'],
                'ground': ['cactus', 'dead_tree', 'rock', 'bone'],
                'lava': ['volcanic_rock', 'lava_geyser', 'obsidian', 'crystal'],
                'boss': ['pillar', 'rune_stone', 'crystal_fire', 'crystal_water', 'crystal_ground', 'crystal_wind', 'skull']
            }
            
            # Charger différents types d'éléments d'environnement
            environment_types = theme_environments.get(self.current_theme, ['tree', 'rock'])
            for env_type in environment_types:
                path = f"{environment_path}/{env_type}.png"
                try:
                    self.environment_sprites[env_type] = pygame.image.load(path).convert_alpha()
                    # Redimensionner selon le type
                    if env_type == 'tree' or env_type == 'cactus' or env_type == 'dead_tree' or env_type == 'round_tree' or env_type == 'lava_geyser' or env_type == 'seaweed' or env_type == 'coral':
                        self.environment_sprites[env_type] = pygame.transform.scale(
                            self.environment_sprites[env_type], (120, 120))
                    elif env_type == 'flower' or env_type == 'bone' or env_type == 'crystal' or env_type == 'shell' or env_type == 'skull':
                        self.environment_sprites[env_type] = pygame.transform.scale(
                            self.environment_sprites[env_type], (30, 30))
                    elif env_type == 'pillar' or env_type == 'rune_stone':
                        self.environment_sprites[env_type] = pygame.transform.scale(
                            self.environment_sprites[env_type], (32, 125))
                    else:
                        self.environment_sprites[env_type] = pygame.transform.scale(
                            self.environment_sprites[env_type], (80, 80))
                    print(f"✓ Sprite environnement chargé: {env_type}")
                except pygame.error:
                    print(f"⚠ Impossible de charger le sprite: {env_type} - {e}")
                    # Créer un sprite de secours
                    self.create_fallback_environment_sprite(env_type)
            
            print("✓ Sprites d'environnement chargés avec succès!")
            
        except Exception as e:
            print(f"✗ Erreur chargement sprites environnement: {e}")
            # Créer des sprites de secours pour tous les types
            fallback_types = ['tree', 'rock', 'stump', 'bush', 'flower']
            for env_type in fallback_types:
                self.create_fallback_environment_sprite(env_type)

    def create_fallback_environment_sprite(self, env_type):
        """Crée un sprite de secours pour l'environnement"""
        if env_type == 'tree':
            size = (120, 120)
            color = (0, 100, 0)  # Vert foncé
        else:
            size = (80, 80)
            color = (139, 69, 19)  # Marron
        
        surface = pygame.Surface(size, pygame.SRCALPHA)
        
        if env_type == 'tree':
            # Tronc
            pygame.draw.rect(surface, (101, 67, 33), (50, 70, 20, 50))
            # Feuillage
            pygame.draw.circle(surface, color, (60, 50), 40)
        elif env_type == 'rock':
            pygame.draw.circle(surface, (100, 100, 100), (40, 40), 30)
        elif env_type == 'stump':
            pygame.draw.circle(surface, (101, 67, 33), (40, 40), 25)
            pygame.draw.circle(surface, (80, 50, 20), (40, 40), 20)
        else:
            pygame.draw.circle(surface, color, (40, 40), 25)
        
        self.environment_sprites[env_type] = surface

    def get_environment_sprite(self, env_type):
        """Retourne un sprite d'environnement par type"""
        return self.environment_sprites.get(env_type)
    
    def create_fallback_sprite(self, env_type):
        """Crée un sprite de secours"""
        if env_type == 'tree' or env_type == 'dead_tree' or env_type == 'cactus':
            size = (120, 120)
        else:
            size = (80, 80)
            
        surface = pygame.Surface(size, pygame.SRCALPHA)
        
        # Couleurs par thème
        if env_type == 'tree':
            # Arbre vert
            pygame.draw.rect(surface, (101, 67, 33), (50, 70, 20, 50))  # Tronc
            pygame.draw.circle(surface, (0, 100, 0), (60, 50), 40)      # Feuillage
        elif env_type == 'dead_tree':
            # Arbre mort marron
            pygame.draw.rect(surface, (101, 67, 33), (50, 40, 20, 80))  # Tronc
            pygame.draw.line(surface, (80, 50, 20), (40, 50), (80, 50), 3)  # Branche
            pygame.draw.line(surface, (80, 50, 20), (45, 70), (75, 70), 3)  # Branche
        elif env_type == 'cactus':
            # Cactus vert
            pygame.draw.rect(surface, (0, 150, 0), (45, 30, 30, 90))    # Tige principale
            pygame.draw.rect(surface, (0, 130, 0), (30, 50, 15, 40))    # Bras gauche
            pygame.draw.rect(surface, (0, 130, 0), (75, 70, 15, 30))    # Bras droit
        elif env_type == 'rock':
            pygame.draw.circle(surface, (100, 100, 100), (40, 40), 30)
        elif env_type == 'bone':
            # Os blanc
            pygame.draw.ellipse(surface, (240, 240, 240), (25, 35, 30, 20))
            pygame.draw.ellipse(surface, (240, 240, 240), (35, 25, 20, 30))
        elif env_type == 'coral':
            # Corail rose
            pygame.draw.circle(surface, (255, 100, 100), (40, 40), 25)
        elif env_type == 'seaweed':
            # Algue verte
            pygame.draw.rect(surface, (0, 200, 0), (35, 20, 10, 60))
        elif env_type == 'shell':
            # Coquillage beige
            pygame.draw.ellipse(surface, (240, 220, 180), (25, 30, 30, 20))
        elif env_type == 'volcanic_rock':
            pygame.draw.circle(surface, (80, 80, 80), (40, 40), 30)
        elif env_type == 'lava_geyser':
            pygame.draw.circle(surface, (255, 100, 0), (40, 40), 25)
        elif env_type == 'obsidian':
            pygame.draw.circle(surface, (20, 20, 40), (40, 40), 25)
        elif env_type == 'pillar':
            pygame.draw.rect(surface, (150, 150, 150), (35, 20, 10, 80))
        elif env_type == 'rune_stone':
            pygame.draw.circle(surface, (100, 100, 150), (40, 40), 25)
        elif env_type == 'skull':
            pygame.draw.circle(surface, (220, 220, 220), (40, 40), 25)
        else:
            # Fallback générique
            pygame.draw.circle(surface, (150, 150, 150), (40, 40), 25)
        
        self.sprite = surface

    def load_tiles(self, theme):
        """Charge les images de tiles pour le thème actuel"""
        try:
            theme_config = MAP_THEMES.get(theme, {})
            tile_path = theme_config.get('tile_path', f'images/{theme}/tiles')
            
            # Charger les tiles dark et light
            dark_tile = pygame.image.load(f"{tile_path}/tile_dark.png").convert_alpha()
            light_tile = pygame.image.load(f"{tile_path}/tile_light.png").convert_alpha()
            
            # Redimensionner si nécessaire
            if dark_tile.get_size() != (TILE_SIZE, TILE_SIZE):
                dark_tile = pygame.transform.scale(dark_tile, (TILE_SIZE, TILE_SIZE))
            if light_tile.get_size() != (TILE_SIZE, TILE_SIZE):
                light_tile = pygame.transform.scale(light_tile, (TILE_SIZE, TILE_SIZE))
            
            self.tiles['dark'] = dark_tile
            self.tiles['light'] = light_tile
            print(f"✓ Tiles chargées pour le thème {theme}")
            
        except pygame.error as e:
            print(f"✗ Erreur chargement tiles pour {theme}: {e}")
            print("✓ Utilisation des couleurs de secours")
            self.tiles = {}  # Vide = utiliser les couleurs

    def get_tile(self, tile_type):
        """Retourne une tile (dark ou light)"""
        return self.tiles.get(tile_type)

    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if self.sprite:
            sprite_rect = self.sprite.get_rect(center=(int(screen_x), int(screen_y)))
            screen.blit(self.sprite, sprite_rect)
# ==================== CLASSE ANIMATED SPRITE ====================
class AnimatedSprite:
    def __init__(self, base_path, enemy_type, frame_count=4, animation_speed=40, scale=(30, 30)):
        self.animations = {
            'down': [], 'up': [], 'left': [], 'right': []
        }
        self.current_direction = 'down'
        self.current_frame = 0
        self.animation_timer = 0
        self.animation_speed = animation_speed  # Plus petit = plus rapide
        self.frame_count = frame_count
        self.load_animations(base_path, enemy_type, scale)
        
    def load_animations(self, base_path, enemy_type, scale):
        """Charge toutes les animations pour les 4 directions"""
        loaded_frames = 0
        for direction in ['down', 'up', 'left', 'right']:
            self.animations[direction] = []
            for frame in range(self.frame_count):
                try:
                    # Construit le chemin : images/forest/mob/spider/down/down_0.png
                    path = f"{base_path}/{enemy_type}/{direction}/{direction}_{frame}.png"
                    sprite = pygame.image.load(path).convert_alpha()
                    sprite = pygame.transform.scale(sprite, scale)
                    self.animations[direction].append(sprite)
                    loaded_frames += 1
                except pygame.error as e:
                    print(f"✗ Erreur chargement {path}: {e}")
                    # Créer une surface de secours si l'image est manquante
                    fallback_surface = pygame.Surface(scale, pygame.SRCALPHA)
                    # Dessiner un cercle coloré comme fallback
                    color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))
                    pygame.draw.circle(fallback_surface, color, (scale[0]//2, scale[1]//2), min(scale)//2)
                    
                    # Ajouter une flèche directionnelle
                    if direction == 'down':
                        pygame.draw.polygon(fallback_surface, (255, 255, 255), 
                                          [(scale[0]//2-5, scale[1]//2+5), 
                                           (scale[0]//2, scale[1]//2+15), 
                                           (scale[0]//2+5, scale[1]//2+5)])
                    elif direction == 'up':
                        pygame.draw.polygon(fallback_surface, (255, 255, 255), 
                                          [(scale[0]//2-5, scale[1]//2-5), 
                                           (scale[0]//2, scale[1]//2-15), 
                                           (scale[0]//2+5, scale[1]//2-5)])
                    elif direction == 'left':
                        pygame.draw.polygon(fallback_surface, (255, 255, 255), 
                                          [(scale[0]//2-5, scale[1]//2-5), 
                                           (scale[0]//2-15, scale[1]//2), 
                                           (scale[0]//2-5, scale[1]//2+5)])
                    elif direction == 'right':
                        pygame.draw.polygon(fallback_surface, (255, 255, 255), 
                                          [(scale[0]//2+5, scale[1]//2-5), 
                                           (scale[0]//2+15, scale[1]//2), 
                                           (scale[0]//2+5, scale[1]//2+5)])
                    
                    self.animations[direction].append(fallback_surface)
        
        if loaded_frames > 0:
            print(f"✓ {loaded_frames} frames chargées pour {enemy_type}")
        else:
            print(f"✗ Aucune frame chargée pour {enemy_type}")
    
    def update(self, dx, dy):
        """Met à jour la direction et l'animation basée sur le mouvement"""
        # Détermine la direction basée sur le vecteur de mouvement
        if abs(dx) > abs(dy):
            self.current_direction = 'right' if dx > 0 else 'left'
        else:
            self.current_direction = 'down' if dy > 0 else 'up'
        
        # Anime seulement si l'ennemi bouge
        if dx != 0 or dy != 0:
            self.animation_timer += 1
            if self.animation_timer >= self.animation_speed:
                self.animation_timer = 0
                self.current_frame = (self.current_frame + 1) % self.frame_count
    
    def get_current_sprite(self):
        """Retourne le sprite actuel pour la direction et frame courante"""
        if self.animations[self.current_direction]:
            return self.animations[self.current_direction][self.current_frame]
        return None
    
# ==================== CLASSE LEVEL MANAGER ====================
class LevelManager:
    def __init__(self):
        self.current_level_index = 0
        self.current_theme = GAME_LEVELS[0]['theme']
        self.level_start_time = 0
        self.level_elapsed_time = 0
        self.level_completed = False
        
    def get_current_level(self):
        return GAME_LEVELS[self.current_level_index]
    
    def get_current_theme_config(self):
        return MAP_THEMES[self.current_theme]
    
    def start_level(self, start_time):
        self.level_start_time = start_time
        self.level_elapsed_time = 0
        self.level_completed = False
        self.current_theme = self.get_current_level()['theme']
        print(f"🚀 Début du niveau: {self.get_current_level()['name']}")
    
    def update(self, current_time):
        """Met à jour le timer du niveau - NE PAS passer automatiquement au niveau suivant"""
        if not self.level_completed:
            self.level_elapsed_time = current_time - self.level_start_time
        return False  # Ne jamais passer automatiquement
    
    def next_level(self):
        if self.current_level_index < len(GAME_LEVELS) - 1:
            self.current_level_index += 1
            return True
        else:
            # Tous les niveaux sont terminés - victoire !
            return False
    
    def get_level_progress(self):
        current_level = self.get_current_level()
        progress = min(1.0, self.level_elapsed_time / current_level['duration'])
        return progress
    
    def get_level_time_remaining(self):
        current_level = self.get_current_level()
        remaining = max(0, current_level['duration'] - self.level_elapsed_time)
        return remaining
    
    def is_last_level(self):
        return self.current_level_index == len(GAME_LEVELS) - 1
    
    def is_boss_level(self):
        return self.current_theme == 'boss'

class Environment:
    def __init__(self, x, y, env_type="tree", sprite_manager=None):
        self.x = x
        self.y = y
        self.env_type = env_type
        self.sprite_manager = sprite_manager
        self.sprite = None
        
        # Charger le sprite depuis le SpriteManager
        if sprite_manager:
            self.sprite = sprite_manager.get_environment_sprite(env_type)
        
        # Si pas de sprite manager, charger directement
        if not self.sprite:
            # ⭐ CORRECTION : Ne pas essayer de charger depuis le disque, créer un fallback immédiatement
            self.create_fallback_sprite(env_type)
        
        self.rect = self.sprite.get_rect(center=(self.x, self.y))
        
        # Define which objects are solid
        collidable_types = ['tree', 'round_tree',  'rock', 'stump', 'cactus', 'dead_tree', 'volcanic_rock', 'obsidian', 'pillar']
        self.collidable = env_type in collidable_types
        
        # Define which objects deal damage
        self.damage = 0
        if env_type == 'lava_geyser':
            self.damage = 5
    
    def draw(self, screen, camera_x, camera_y):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if self.sprite:
            sprite_rect = self.sprite.get_rect(center=(int(screen_x), int(screen_y)))
            screen.blit(self.sprite, sprite_rect)
        else:
            # Fallback avec formes géométriques colorées selon le type
            if self.env_type == 'tree':
                # Tronc marron
                pygame.draw.rect(screen, (101, 67, 33), 
                               (screen_x-10, screen_y-20, 20, 40))
                # Feuillage vert
                pygame.draw.circle(screen, (0, 100, 0), (int(screen_x), int(screen_y-30)), 30)
            elif self.env_type == 'rock':
                pygame.draw.circle(screen, (100, 100, 100), (int(screen_x), int(screen_y)), 25)
            elif self.env_type == 'stump':
                pygame.draw.circle(screen, (101, 67, 33), (int(screen_x), int(screen_y)), 20)
                pygame.draw.circle(screen, (80, 50, 20), (int(screen_x), int(screen_y)), 15)
            else:
                # Bush, flower, etc.
                pygame.draw.circle(screen, (0, 150, 0), (int(screen_x), int(screen_y)), 20)

    def create_fallback_sprite(self, env_type):
        """Crée un sprite de secours"""
        if env_type == 'tree' or env_type == 'dead_tree' or env_type == 'cactus':
            size = (120, 120)
        else:
            size = (80, 80)
            
        surface = pygame.Surface(size, pygame.SRCALPHA)
        
        if env_type == 'tree':
            # Tronc
            pygame.draw.rect(surface, (101, 67, 33), (50, 70, 20, 50))
            # Feuillage
            pygame.draw.circle(surface, (0, 100, 0), (60, 50), 40)
        elif env_type == 'dead_tree':
            # Arbre mort
            pygame.draw.rect(surface, (101, 67, 33), (50, 40, 20, 80))
            pygame.draw.line(surface, (80, 50, 20), (40, 50), (80, 50), 3)
            pygame.draw.line(surface, (80, 50, 20), (45, 70), (75, 70), 3)
        elif env_type == 'cactus':
            # Cactus
            pygame.draw.rect(surface, (0, 150, 0), (45, 30, 30, 90))
            pygame.draw.rect(surface, (0, 130, 0), (30, 50, 15, 40))
            pygame.draw.rect(surface, (0, 130, 0), (75, 70, 15, 30))
        elif env_type == 'rock':
            pygame.draw.circle(surface, (100, 100, 100), (40, 40), 30)
        elif env_type == 'coral':
            # Corail coloré
            pygame.draw.circle(surface, (255, 100, 100), (40, 40), 25)
            pygame.draw.circle(surface, (255, 150, 150), (30, 30), 10)
            pygame.draw.circle(surface, (255, 150, 150), (50, 30), 10)
        elif env_type == 'seaweed':
            # Algues
            pygame.draw.rect(surface, (0, 200, 0), (35, 20, 10, 60))
            pygame.draw.arc(surface, (0, 180, 0), (20, 30, 30, 20), 0, math.pi, 3)
            pygame.draw.arc(surface, (0, 180, 0), (30, 50, 30, 20), math.pi, 2*math.pi, 3)
        elif env_type == 'volcanic_rock':
            pygame.draw.circle(surface, (80, 80, 80), (40, 40), 30)
            pygame.draw.circle(surface, (200, 100, 0), (40, 40), 10)
        elif env_type == 'lava_geyser':
            pygame.draw.circle(surface, (255, 100, 0), (40, 40), 25)
            pygame.draw.circle(surface, (255, 200, 0), (40, 30), 15)
        elif env_type == 'pillar':
            pygame.draw.rect(surface, (150, 150, 150), (35, 20, 10, 80))
            pygame.draw.circle(surface, (200, 200, 200), (40, 20), 15)
        elif env_type == 'rune_stone':
            pygame.draw.circle(surface, (100, 100, 150), (40, 40), 25)
            # Runes
            pygame.draw.line(surface, (255, 255, 255), (35, 35), (45, 45), 2)
            pygame.draw.line(surface, (255, 255, 255), (45, 35), (35, 45), 2)
        else:
            # Fallback générique
            pygame.draw.circle(surface, (150, 150, 150), (40, 40), 25)
        
        self.sprite = surface

# ==================== CLASSE GAME MODIFIÉE ====================
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Warriors Awakening Violent Elemental Spirits")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)
        self.big_font = pygame.font.SysFont(None, 36)
        
        # Gestionnaires
        self.level_manager = LevelManager()
        self.sprite_manager = SpriteManager(self.level_manager.current_theme)
        self.dialogue_manager = DialogueManager(DIALOGUE_CONFIG['csv_path'], 
                                      DIALOGUE_CONFIG['default_language'])
        
        # Système d'autels
        self.altars = []
        self.altar_spawn_timer = 0
        self.last_altar_check = 0

        self.pending_boss_spawn = False 
        
        self.selected_option = 0
        self.show_elemental_shop = False
        self.elemental_options = []
        self.selected_elemental_option = 0

        self.environment_objects = []

        self.random_dialogue_timer = 0
        self.random_dialogue_interval = 900  # 5 secondes à 60 FPS
        self.available_random_dialogues = []
        
        self.reset_game()
        try:
            self.menu_navigate_sound = pygame.mixer.Sound("sounds/menu/nav.mp3")
            self.menu_navigate_sound.set_volume(nav_sound)
        except Exception as e:
            print(f"⚠ Impossible de charger le son de navigation: {e}")
            self.menu_navigate_sound = None

        try:
            self.menu_select_sound = pygame.mixer.Sound("sounds/menu/validate.mp3")
            self.menu_select_sound.set_volume(menu_select_sound)
        except Exception as e:
            print(f"⚠ Impossible de charger le son de sélection: {e}")
            self.menu_select_sound = None

    
    def trigger_level_intro(self):
        """Déclenche le dialogue d'introduction du niveau"""
        level_name = self.level_manager.get_current_level()['name']
        
        level_intro_mapping = {
            "Forêt Élémentaire": "forest_intro",
            "Océan Profond": "water_intro",
            "Terres Arides": "ground_intro",
            "Volcan Enflammé": "lava_intro",
            "Antre du Boss Final": "final_boss_intro"
        }
        
        intro_id = level_intro_mapping.get(level_name, "forest_intro")
        
        if self.dialogue_manager.start_dialogue(intro_id):
            self.paused = True
            self.game_timer.pause()
            print(f"🎬 Dialogue d'intro lancé: {intro_id}")
        else:
            print(f"⚠ Pas de dialogue d'intro pour {level_name}")

    def trigger_boss_dialogue(self):
        """Déclenche le dialogue d'introduction du boss selon le niveau"""
        level_name = self.level_manager.get_current_level()['name']
        
        # Mapping des niveaux vers les boss
        boss_mapping = {
            "Forêt Élémentaire": "sylphara",
            "Océan Profond": "nerezzar",
            "Terres Arides": "zephyrix",
            "Volcan Enflammé": "ignarion",
            "Antre du Boss Final": "boss"
        }
        
        boss_name = boss_mapping.get(level_name, "boss")
        
        print(f"🎭 Déclenchement dialogue boss: {boss_name}")
        
        # Démarrer avec l'intro du boss
        if not self.dialogue_manager.start_dialogue(f"{boss_name}_intro"):
            # Si pas d'intro, essayer un dialogue aléatoire
            print(f"⚠ Pas d'intro pour {boss_name}, dialogue aléatoire...")
            if hasattr(self.dialogue_manager, 'start_random_boss_dialogue'):
                self.dialogue_manager.start_random_boss_dialogue(boss_name)
            else:
                # Fallback sur dialogue générique
                self.dialogue_manager.start_dialogue('boss_intro')
        
        self.paused = True
        self.game_timer.pause()

    def trigger_random_boss_taunt(self):
        """Déclenche un dialogue aléatoire du boss pendant le combat"""
        if self.dialogue_manager.active:
            return  # Ne pas interrompre un dialogue en cours
        
        level_name = self.level_manager.get_current_level()['name']
        
        boss_mapping = {
            "Forêt Élémentaire": "sylphara",
            "Océan Profond": "nerezzar",
            "Terres Arides": "zephyrix",
            "Volcan Enflammé": "ignarion",
            "Antre du Boss Final": "boss"
        }
        
        boss_name = boss_mapping.get(level_name, "boss")
        
        print(f"💬 Dialogue aléatoire du boss: {boss_name}")
        
        # Vérifier si la méthode existe
        if hasattr(self.dialogue_manager, 'start_random_boss_dialogue'):
            self.dialogue_manager.start_random_boss_dialogue(boss_name)
        else:
            # Fallback : choisir un dialogue aléatoire manuellement
            import random
            random_dialogues = [f"{boss_name}_random1", f"{boss_name}_random2", f"{boss_name}_random3"]
            chosen = random.choice(random_dialogues)
            if not self.dialogue_manager.start_dialogue(chosen):
                return  # Pas de dialogue trouvé, ignorer
        
        self.paused = True
        self.game_timer.pause()

    def handle_controller_menu_input(self):
        """Gère la navigation dans les menus avec le contrôleur"""
        if not controller.connected:
            return
        
        controller.update()
        
        button_A = controller.get_button('A')
        button_B = controller.get_button('B')
        button_START = controller.get_button('START')
        dpad = controller.get_dpad()
        
        # Anti-rebond pour la navigation
        if hasattr(self, 'dpad_cooldown'):
            if self.dpad_cooldown > 0:
                self.dpad_cooldown -= 1
        else:
            self.dpad_cooldown = 0

        if self.dialogue_manager.active:
            if button_A:  # Croix pour continuer le dialogue
                if not self.dialogue_manager.next_line():
                    # Dialogue terminé
                    self.paused = False
                    self.dialogue_manager.active = False  # ⭐ Force la fermeture
                    
                    # ⭐ Spawn boss APRÈS le dialogue
                    if self.pending_boss_spawn:
                        print("🐉 Dialogue terminé, spawn du boss...")
                        self.spawn_boss()
                        self.pending_boss_spawn = False
            return
        
        # Menu de loot
        if self.show_loot_menu:
            if button_A or button_B:
                self.show_loot_menu = False
                self.paused = False
                self.game_timer.resume()
                self.current_loot = None
        
        # Menu de level up
        elif self.show_level_up_menu:
            # Navigation avec le D-Pad (avec anti-rebond)
            if self.dpad_cooldown == 0:
                if dpad[1] == 1:  # D-Pad haut
                    self.selected_option = (self.selected_option - 1) % len(self.level_up_options)
                    self.dpad_cooldown = 15
                elif dpad[1] == -1:  # D-Pad bas
                    self.selected_option = (self.selected_option + 1) % len(self.level_up_options)
                    self.dpad_cooldown = 15
            
            if button_A:
                self.apply_level_up_choice(self.level_up_options[self.selected_option])
                self.show_level_up_menu = False
                self.paused = False
                self.game_timer.resume()
                self.selected_option = 0
            
            elif button_B or button_START:
                self.show_level_up_menu = False
                self.paused = False
                self.game_timer.resume()
                self.selected_option = 0
        
        # Gérer les dialogues
        if self.dialogue_manager.active:
        #if button_A or (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE):
            if not self.dialogue_manager.next_line():
                # Dialogue terminé
                self.paused = False
                # Vérifier si c'était le dialogue du boss
                if (hasattr(self, 'pending_boss_altar') and 
                    self.dialogue_manager.current_dialogue and
                    'boss' in self.dialogue_manager.current_dialogue):
                    self.spawn_boss()
                    self.pending_boss_altar = False
            return

        # Menu game over
        elif self.game_over:
            if button_A:
                self.reset_game()

    def handle_menu_clicks(self, mouse_pos):
        """Gère les clics souris dans les menus"""
        # Menu loot
        if self.show_loot_menu:
            self.show_loot_menu = False
            self.paused = False
            self.game_timer.resume()
            self.current_loot = None
            
        # Menu level up
        elif self.show_level_up_menu:
            option_rects = []
            for i, option in enumerate(self.level_up_options):
                rect = pygame.Rect(0, 0, 400, 50)
                rect.centerx = SCREEN_WIDTH // 2
                rect.y = 200 + i * 70
                option_rects.append(rect)
            
            for i, rect in enumerate(option_rects):
                if rect.collidepoint(mouse_pos):
                    self.apply_level_up_choice(self.level_up_options[i])
                    self.show_level_up_menu = False
                    self.paused = False
                    self.game_timer.resume()
                    break

    def handle_environment_collisions(self):
        # ⭐ NEW: Method to check for damage and other interactions
        for env_obj in self.environment_objects:
            if self.player.rect.colliderect(env_obj.rect):
                # Apply damage if the object is hazardous
                if env_obj.damage > 0:
                    self.player.take_damage(env_obj.damage)

    def reset_game(self):
        #self.player = Player(MAP_WIDTH * TILE_SIZE // 2, MAP_HEIGHT * TILE_SIZE // 2)

        self.player = Player(MAP_WIDTH * TILE_SIZE // 2, MAP_HEIGHT * TILE_SIZE // 2, self.sprite_manager)

        self.enemies = []
        self.projectiles = []
        self.experience_orbs = []
        self.money_items = []
        self.chests = []
        self.altars = []
        
        # ⭐ AJOUT IMPORTANT : Initialiser les timers de spawn
        self.camera_x = 0
        self.camera_y = 0
        self.enemy_spawn_timer = 0
        self.chest_spawn_timer = 0
        self.altar_spawn_timer = 0
        self.last_altar_check = 0
        
        # Reset boss
        self.boss_altar = None
        self.boss_altar_spawned = False
        self.current_boss = None
        self.pending_boss_spawn = False
        
        # UI
        self.show_level_up_menu = False
        self.show_upgrade_shop = False
        self.show_loot_menu = False
        self.level_up_options = []
        self.upgrade_options = []
        self.current_loot = None
        self.selected_option = 0
        self.selected_upgrade_option = 0
        self.game_over = False
        self.victory = False
        
        # Timer et Level
        self.game_timer = GameTimer()
        self.level_manager.start_level(self.game_timer.get_elapsed_time())
        self.sprite_manager.set_theme(self.level_manager.current_theme)
        self.paused = False
        
        # Setup initial
        self.setup_level_altars()  # Autels boutique
        #self.generate_environment()
        
        # Coffres initiaux
        for _ in range(5):
            self.spawn_chest()
            
        # Arme de départ
        self.player.weapons.append(Weapon("Basic Spirit", "FIRE", 10, 30))
        self.show_elemental_shop = False
        self.elemental_options = []
        self.selected_elemental_option = 0

        self.environment_objects = []  # ⭐ Réinitialiser l'environnement
        self.generate_environment() 
        
        self.trigger_level_intro()

        self.random_dialogue_timer = 0
        self.update_available_random_dialogues()
        
        print("🔄 Jeu réinitialisé!")

    def update_available_random_dialogues(self):
        """Met à jour la liste des dialogues aléatoires disponibles selon le niveau"""
        level_name = self.level_manager.get_current_level()['name']
        
        # Dialogues disponibles pour tous les niveaux
        self.available_random_dialogues = [
            'player_intro', 'player_warning', 'player_resolve',
            'player_attack', 'player_struggle', 'player_weak'
        ]
        
        # Ajouter des dialogues spécifiques au niveau
        level_dialogues = {
            "Forêt Élémentaire": ['forest_ambient1', 'forest_ambient2'],
            "Océan Profond": ['water_ambient1', 'water_ambient2'],
            "Terres Arides": ['ground_ambient1', 'ground_ambient2'],
            "Volcan Enflammé": ['lava_ambient1', 'lava_ambient2'],
            "Antre du Boss Final": ['final_ambient1', 'final_ambient2']
        }
        
        if level_name in level_dialogues:
            self.available_random_dialogues.extend(level_dialogues[level_name])

    def trigger_random_dialogue(self):
        """Déclenche un dialogue aléatoire"""
        if (self.dialogue_manager.active or 
            self.show_level_up_menu or 
            self.show_upgrade_shop or 
            self.show_elemental_shop or
            self.paused):
            return
        
        if self.available_random_dialogues:
            dialogue_id = random.choice(self.available_random_dialogues)
            if self.dialogue_manager.start_dialogue(dialogue_id):
                self.paused = True
                self.game_timer.pause()
                print(f"🎲 Dialogue aléatoire: {dialogue_id}")
            else:
                # Si le dialogue n'existe pas, le retirer de la liste
                if dialogue_id in self.available_random_dialogues:
                    self.available_random_dialogues.remove(dialogue_id)

    def update_random_dialogues(self):
        """Met à jour le système de dialogues aléatoires"""
        self.random_dialogue_timer += 1
        
        # Déclencher un dialogue aléatoire à intervalle régulier
        if self.random_dialogue_timer >= self.random_dialogue_interval:
            self.random_dialogue_timer = 0
            
            # 30% de chance de déclencher un dialogue à chaque intervalle
            if random.random() < 0.3:
                self.trigger_random_dialogue()
            
            # Réduire l'intervalle progressivement pour plus de dialogues
            self.random_dialogue_interval = max(180, self.random_dialogue_interval - 5)  # Minimum 3 secondes

    def trigger_environment_dialogue(self, env_type):
        """Déclenche un dialogue basé sur l'environnement"""
        environment_dialogues = {
            'tree': 'forest_ambient1',
            'coral': 'water_ambient1', 
            'cactus': 'ground_ambient1',
            'lava_geyser': 'lava_ambient1',
            'pillar': 'final_ambient1'
        }
        
        if env_type in environment_dialogues and random.random() < 0.1:  # 10% de chance
            dialogue_id = environment_dialogues[env_type]
            if self.dialogue_manager.start_dialogue(dialogue_id):
                self.paused = True
                self.game_timer.pause()

    def generate_environment(self):
        """Génère les objets d'environnement pour le niveau actuel"""
        self.environment_objects = []
        
        # Obtenir la configuration du thème
        theme_config = self.level_manager.get_current_theme_config()
        environment_density = theme_config.get('environment_density', 0.1)
    
        print(f"🎯 Génération environnement - Thème: {self.level_manager.current_theme}")
        print(f"📊 Densité: {environment_density}")
        
        # Types d'environnement selon le thème
        theme_environments = {
            'forest': ['tree', 'round_tree', 'rock', 'stump', 'bush', 'flower'],
            'water': ['coral', 'seaweed', 'rock', 'shell'],
            'ground': ['cactus', 'dead_tree', 'rock', 'bone'],  # ⭐ CORRIGÉ
            'lava': ['volcanic_rock', 'lava_geyser', 'obsidian', 'crystal'],
            'boss': ['pillar', 'rune_stone', 'crystal_fire', 'crystal_water', 'crystal_ground', 'crystal_wind', 'skull']
            
        }
        
        env_types = theme_environments.get(self.level_manager.current_theme, ['tree', 'rock'])
        
        # Générer des objets d'environnement aléatoirement
        num_objects = int(MAP_WIDTH * MAP_HEIGHT * environment_density)
        
        for _ in range(num_objects):
            x = random.randint(100, MAP_WIDTH * TILE_SIZE - 100)
            y = random.randint(100, MAP_HEIGHT * TILE_SIZE - 100)
            env_type = random.choice(env_types)
            
            environment_obj = Environment(x, y, env_type, self.sprite_manager)
            self.environment_objects.append(environment_obj)
        
        print(f"🌳 {len(self.environment_objects)} objets d'environnement générés pour le thème {self.level_manager.current_theme}")

    def draw_environment(self):
        """Dessine tous les objets d'environnement"""
        for env_obj in self.environment_objects:
            env_obj.draw(self.screen, self.camera_x, self.camera_y)

    def change_level(self):
        """Change le niveau et régénère l'environnement"""
        if self.level_manager.next_level():
            # 1. D'abord, démarrer le nouveau niveau dans le manager. Cela met à jour son thème interne.
            self.level_manager.start_level(self.game_timer.get_elapsed_time())
            
            # 2. Mettre à jour le thème dans le sprite_manager en utilisant le NOUVEAU thème.
            self.sprite_manager.set_theme(self.level_manager.current_theme)
            
            # 3. Réinitialiser tous les objets du jeu.
            self.enemies = []
            self.projectiles = []
            self.experience_orbs = []
            self.money_items = []
            self.chests = []
            self.altars = []
            self.environment_objects = []
            
            # 4. Maintenant, générer tout pour le nouveau niveau.
            self.setup_level_altars()
            self.generate_environment()

            # FORCER le respawn immédiat de quelques ennemis
            for _ in range(3):
                self.spawn_enemy()
            
            # Réinitialiser les flags
            self.boss_altar_spawned = False
            self.current_boss = None
            
            # 5. Déclencher le dialogue d'introduction pour le nouveau niveau.
            self.trigger_level_intro()
            
            print(f"🎯 Niveau changé: {self.level_manager.get_current_level()['name']}")
            print(f"🎨 Thème actuel: {self.level_manager.current_theme}")
            print(f"🌳 Environnement: {len(self.environment_objects)} objets")
            print(f"👹 Ennemis: {len(self.enemies)} ennemis avec sprites du nouveau thème")
        else:
            # Victoire finale
            self.victory = True
            print("🏆 VICTOIRE FINALE !")

    def spawn_altar(self):
        """Fait apparaître un autel à une position aléatoire"""
        # Éviter le centre où se trouve le joueur
        margin = 200
        x = random.randint(margin, MAP_WIDTH * TILE_SIZE - margin)
        y = random.randint(margin, MAP_HEIGHT * TILE_SIZE - margin)
        
        # Types d'autels possibles
        altar_types = ['boss', 'heal', 'upgrade', 'elemental']
        weights = [0.1, 0.3, 0.3, 0.3]  # Boss plus rare
        
        altar_type = random.choices(altar_types, weights=weights)[0]
        
        altar = Altar(x, y, altar_type, self.sprite_manager)
        self.altars.append(altar)
        
        # Dialogue d'information
        self.dialogue_manager.start_dialogue('altar_found')
        self.paused = True
        
        print(f"⚡ Autel {altar_type} apparu à ({x}, {y})")
    
    def setup_level_altars(self):
        """Place les autels boutique dans les coins et l'autel boss au centre"""
        self.altars = []  # Reset des autels

        # Si c'est un niveau de boss, placez UNIQUEMENT l'autel du boss au centre.
        if self.level_manager.is_boss_level():
            boss_x = MAP_WIDTH * TILE_SIZE // 2
            boss_y = MAP_HEIGHT * TILE_SIZE // 2
            self.boss_altar = Altar(boss_x, boss_y, "boss", self.sprite_manager)
            self.altars.append(self.boss_altar)
            self.boss_altar_spawned = True
            print("🐉 L'autel du Boss Final a été placé au centre !")
            return # On sort pour ne pas créer d'autels de boutique.

        # Autels boutique dans les coins (pour les niveaux normaux)
        margin = 200
        corners = [
            (margin, margin),  # Coin supérieur gauche
            (MAP_WIDTH * TILE_SIZE - margin, margin),  # Coin supérieur droit
            (margin, MAP_HEIGHT * TILE_SIZE - margin),  # Coin inférieur gauche
            (MAP_WIDTH * TILE_SIZE - margin, MAP_HEIGHT * TILE_SIZE - margin)  # Coin inférieur droit
        ]
        
        # Types de boutiques
        shop_types = ['heal', 'upgrade', 'elemental', 'upgrade']
        
        for i, (x, y) in enumerate(corners):
            altar_type = shop_types[i] if i < len(shop_types) else 'upgrade'
            altar = Altar(x, y, altar_type, self.sprite_manager)
            self.altars.append(altar)
            print(f"🛒 Autel {altar_type} placé à ({x}, {y})")
        
        # L'autel boss sera ajouté plus tard pour les niveaux normaux
        self.boss_altar = None
        self.boss_altar_spawned = False

    def check_altar_interactions(self):
        """Vérifie les interactions avec les autels"""
        for altar in self.altars[:]:
            if not altar.activated:  # ⭐ CORRECTION : Vérifier si l'autel n'est pas déjà activé
                dx = altar.x - self.player.x
                dy = altar.y - self.player.y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist < self.player.radius + altar.radius:
                    # ⭐ CORRECTION : Les autels boutique peuvent être réutilisés
                    if altar.altar_type == "boss" and not altar.activated:
                        result = altar.activate(self.player)
                        '''if result:
                            self.pending_boss_altar = True  # Flag pour spawn après dialogue
                            self.trigger_boss_dialogue()
                            # NE PAS appeler self.spawn_boss() ici !
                            if altar in self.altars:
                                self.altars.remove(altar)
                            self.boss_altar = None'''
                        if result:
                            print("⚡ Autel du Boss activé ! Démarrage du dialogue...")
                            self.pending_boss_spawn = True  # ⭐ Marquer pour spawn après
                            self.trigger_boss_dialogue()
                            # NE PAS spawn le boss ici !
                            
                            # Retirer l'autel
                            if altar in self.altars:
                                self.altars.remove(altar)
                            self.boss_altar = None
                    
                    elif altar.altar_type == "elemental":
                        # Ouvrir boutique élémentaire
                        self.open_elemental_shop(altar)
                        altar.activated = False

                    # ⭐ CORRECTION : Les autels boutique s'activent toujours
                    elif altar.altar_type in ["heal", "upgrade", "elemental"]:
                        result = altar.activate(self.player)
                        if result:
                            if result["type"] == "heal":
                                print("💚 Santé restaurée!")
                            
                            elif result["type"] == "upgrade":
                                # Ouvrir boutique
                                self.open_upgrade_shop(altar)
                            
                            elif result["type"] == "element":
                                print(f"🌀 {result['message']}")
                            
                            # NE PAS retirer les autels boutique (sauf boss)
                            if altar.altar_type == "boss":
                                if altar in self.altars:
                                    self.altars.remove(altar)

    def draw_elemental_shop(self):
        """Dessine le menu d'achat d'armes élémentaires"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        title = self.big_font.render("BOUTIQUE ÉLÉMENTAIRE", True, (100, 200, 255))
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 100))
        
        money_text = self.font.render(f"Votre argent: {self.player.money} pièces", True, YELLOW)
        self.screen.blit(money_text, (SCREEN_WIDTH//2 - money_text.get_width()//2, 150))
        
        option_rects = []
        for i, option in enumerate(self.elemental_options):
            text = self.font.render(f"{option['name']} - {option['cost']} pièces", True, WHITE)
            rect = pygame.Rect(0, 0, 500, 50)
            rect.centerx = SCREEN_WIDTH // 2
            rect.y = 220 + i * 70
            
            # Couleur selon l'argent disponible
            if self.player.money >= option['cost']:
                color = (50, 50, 50) if i != self.selected_elemental_option else (100, 100, 100)
            else:
                color = (80, 0, 0) if i != self.selected_elemental_option else (120, 0, 0)
                
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, WHITE, rect, 2)
            self.screen.blit(text, (rect.centerx - text.get_width()//2, rect.centery - text.get_height()//2))
            
            option_rects.append(rect)
        
        # Instructions
        if controller.connected:
            instructions = self.font.render("D-Pad: Naviguer  |  Croix: Acheter  |  Rond: Retour", True, WHITE)
            self.screen.blit(instructions, (SCREEN_WIDTH//2 - instructions.get_width()//2, 500))
        else:
            instructions = self.font.render("Flèches: Naviguer  |  Espace: Acheter  |  Échap: Retour", True, WHITE)
            self.screen.blit(instructions, (SCREEN_WIDTH//2 - instructions.get_width()//2, 500))
        
        return option_rects

    def open_upgrade_shop(self, altar):
        """Ouvre le menu d'upgrade contre or - version silencieuse"""
        self.current_altar = altar
        self.show_upgrade_shop = True
        self.paused = True
        self.game_timer.pause()
        self.generate_upgrade_options()
        print("🛒 Boutique ouverte!")

    def open_elemental_shop(self, altar):
        """Ouvre le menu d'achat d'armes élémentaires"""
        self.current_altar = altar
        self.show_elemental_shop = True
        self.paused = True
        self.game_timer.pause()
        self.generate_elemental_options()
        print("🌀 Boutique élémentaire ouverte!")

    def generate_elemental_options(self):
        """Génère les options d'armes élémentaires disponibles"""
        self.elemental_options = []
        self.elemental_costs = []
        
        elements = [
            {"name": "Fire Spirit", "element": "FIRE", "cost": 100},
            {"name": "Water Spirit", "element": "WATER", "cost": 100},
            {"name": "Earth Spirit", "element": "EARTH", "cost": 100},
            {"name": "Air Spirit", "element": "AIR", "cost": 100}
        ]
        
        # Filtrer les éléments que le joueur n'a pas déjà
        available_elements = [e for e in elements if e["name"] not in [w.name for w in self.player.weapons]]
        
        # Limiter à 4 options maximum
        self.elemental_options = available_elements[:4]
        self.selected_elemental_option = 0

    def apply_elemental_choice(self, choice_index):
        """Applique l'achat d'arme élémentaire sélectionnée"""
        if choice_index < len(self.elemental_options):
            element_choice = self.elemental_options[choice_index]
            
            if self.player.money >= element_choice["cost"]:
                self.player.money -= element_choice["cost"]
                self.player.weapons.append(Weapon(element_choice["name"], element_choice["element"], 15, 40))
                print(f"🌀 {element_choice['name']} obtenu!")
                if self.current_altar:
                    dx = self.player.x - self.current_altar.x
                    dy = self.player.y - self.current_altar.y
                    dist = math.sqrt(dx*dx + dy*dy)
                    if dist > 0:
                        self.player.x += (dx / dist) * 30  # Push back 30 pixels
                        self.player.y += (dy / dist) * 30
            else:
                # Pas assez d'argent
                self.dialogue_manager.start_dialogue('not_enough_money')
                self.paused = True
        
        self.show_elemental_shop = False
        self.paused = False
        self.game_timer.resume()

    def generate_upgrade_options(self):
        """Génère les options d'upgrade disponibles"""
        self.upgrade_options = []
        self.upgrade_costs = []
        
        # Options d'upgrade de base
        upgrades = [
            {"name": "Augmenter Santé Max +20", "cost": 50, "type": "health"},
            {"name": "Augmenter Vitesse +0.5", "cost": 75, "type": "speed"},
            {"name": "Augmenter Dégâts +5", "cost": 100, "type": "damage"},
            {"name": "Soin Complet", "cost": 30, "type": "full_heal"}
        ]
        
        # Ajouter les améliorations d'armes
        for weapon in self.player.weapons:
            if weapon.level < weapon.max_level:
                cost = weapon.level * 80
                upgrades.append({
                    "name": f"Améliorer {weapon.name} → Niv.{weapon.level + 1}",
                    "cost": cost,
                    "type": "weapon_upgrade",
                    "weapon": weapon
                })
        
        # Limiter à 4 options maximum
        self.upgrade_options = random.sample(upgrades, min(4, len(upgrades)))
        self.selected_upgrade_option = 0

    def apply_upgrade_choice(self, choice_index):
        """Applique l'upgrade sélectionnée"""
        if choice_index < len(self.upgrade_options):
            upgrade = self.upgrade_options[choice_index]
            
            if self.player.money >= upgrade["cost"]:
                self.player.money -= upgrade["cost"]
                
                if upgrade["type"] == "health":
                    self.player.max_health += 20
                    self.player.health += 20
                    message = "Santé maximale augmentée!"
                elif upgrade["type"] == "speed":
                    self.player.speed += 0.5
                    message = "Vitesse augmentée!"
                elif upgrade["type"] == "damage":
                    for weapon in self.player.weapons:
                        weapon.damage += 5
                    message = "Dégâts augmentés!"
                elif upgrade["type"] == "full_heal":
                    self.player.health = self.player.max_health
                    message = "Santé restaurée!"
                elif upgrade["type"] == "weapon_upgrade":
                    weapon = upgrade["weapon"]
                    weapon.level_up()
                    message = f"{weapon.name} amélioré niveau {weapon.level}!"
                
                
                
            else:
                # Pas assez d'argent
                self.dialogue_manager.start_dialogue('not_enough_money')
                self.paused = True
        
        self.show_upgrade_shop = False
        self.paused = False
        self.game_timer.resume()

    def draw_upgrade_shop(self):
        """Dessine le menu d'upgrade"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        title = self.big_font.render("BOUTIQUE D'AMÉLIORATIONS", True, GOLD)
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 100))
        
        money_text = self.font.render(f"Votre argent: {self.player.money} pièces", True, YELLOW)
        self.screen.blit(money_text, (SCREEN_WIDTH//2 - money_text.get_width()//2, 150))
        
        option_rects = []
        for i, option in enumerate(self.upgrade_options):
            text = self.font.render(f"{option['name']} - {option['cost']} pièces", True, WHITE)
            rect = pygame.Rect(0, 0, 500, 50)
            rect.centerx = SCREEN_WIDTH // 2
            rect.y = 220 + i * 70
            
            # Couleur selon l'argent disponible
            if self.player.money >= option['cost']:
                color = (50, 50, 50) if i != self.selected_upgrade_option else (100, 100, 100)
            else:
                color = (80, 0, 0) if i != self.selected_upgrade_option else (120, 0, 0)
                
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, WHITE, rect, 2)
            self.screen.blit(text, (rect.centerx - text.get_width()//2, rect.centery - text.get_height()//2))
            
            option_rects.append(rect)
        
        # Instructions
        if controller.connected:
            instructions = self.font.render("D-Pad: Naviguer  |  Croix: Acheter  |  Rond: Retour", True, WHITE)
            self.screen.blit(instructions, (SCREEN_WIDTH//2 - instructions.get_width()//2, 500))
        else:
            instructions = self.font.render("Flèches: Naviguer  |  Espace: Acheter  |  Échap: Retour", True, WHITE)
            self.screen.blit(instructions, (SCREEN_WIDTH//2 - instructions.get_width()//2, 500))
        
        return option_rects

    def check_altar_spawn(self):
        """Fait apparaître l'autel du boss à la fin du timer du niveau"""
        if self.boss_altar_spawned or self.level_manager.is_boss_level():
            return
        
        current_level = self.level_manager.get_current_level()
        time_remaining = self.level_manager.get_level_time_remaining()
        
        # Faire apparaître l'autel boss quand il reste 5 secondes
        if time_remaining <= 5 and not self.boss_altar_spawned:
            # Autel boss au centre
            boss_x = MAP_WIDTH * TILE_SIZE // 2
            boss_y = MAP_HEIGHT * TILE_SIZE // 2
            self.boss_altar = Altar(boss_x, boss_y, "boss", self.sprite_manager)
            self.altars.append(self.boss_altar)
            self.boss_altar_spawned = True
            
            print(f"🐉 Autel du Boss apparu au centre! Temps restant: {time_remaining:.1f}s")

    def spawn_boss(self):
        """Fait apparaître le boss silencieusement"""
        print("🐉 LE BOSS APPARAÎT !")
        
        # Position près de l'autel boss
        if self.boss_altar:
            boss_x = self.boss_altar.x
            boss_y = self.boss_altar.y
        else:
            boss_x = MAP_WIDTH * TILE_SIZE // 2
            boss_y = MAP_HEIGHT * TILE_SIZE // 2
        
        boss = Enemy(boss_x, boss_y, "tank", self.sprite_manager)
        
        # Stats de boss selon le niveau
        level_bonus = self.level_manager.current_level_index * 50
        boss.health = 400 + level_bonus
        boss.max_health = boss.health
        boss.damage = 20 + (self.level_manager.current_level_index * 5)
        boss.speed = 1.8
        boss.experience_value = 200
        boss.money_value = 100
        boss.radius = 35
        boss.is_boss = True  # Marquer comme boss
        
        self.enemies.append(boss)
        self.current_boss = boss

    def update_altars(self):
        """Met à jour tous les autels"""
        for altar in self.altars:
            altar.update()

    def draw_altars(self):
        """Dessine tous les autels"""
        for altar in self.altars:
            altar.draw(self.screen, self.camera_x, self.camera_y)

    def spawn_enemy(self):
        side = random.randint(0, 3)
        
        if side == 0:
            x = random.randint(0, MAP_WIDTH * TILE_SIZE)
            y = -50
        elif side == 1:
            x = MAP_WIDTH * TILE_SIZE + 50
            y = random.randint(0, MAP_HEIGHT * TILE_SIZE)
        elif side == 2:
            x = random.randint(0, MAP_WIDTH * TILE_SIZE)
            y = MAP_HEIGHT * TILE_SIZE + 50
        else:
            x = -50
            y = random.randint(0, MAP_HEIGHT * TILE_SIZE)
            
        enemy_type = random.choices(["basic", "fast", "tank"], weights=[0.7, 0.2, 0.1])[0]
        print(f"👹 Spawn ennemi {enemy_type} pour le thème {self.level_manager.current_theme}")
        self.enemies.append(Enemy(x, y, enemy_type, self.sprite_manager))
        
    def spawn_chest(self):
        x = random.randint(100, MAP_WIDTH * TILE_SIZE - 100)
        y = random.randint(100, MAP_HEIGHT * TILE_SIZE - 100)
        # ⭐ MODIFIÉ : Passer le sprite_manager aux coffres
        chest = Chest(x, y, self.sprite_manager)
        self.chests.append(chest)
        
    def update_camera(self):
        self.camera_x = self.player.x - SCREEN_WIDTH // 2
        self.camera_y = self.player.y - SCREEN_HEIGHT // 2
        
        self.camera_x = max(0, min(self.camera_x, MAP_WIDTH * TILE_SIZE - SCREEN_WIDTH))
        self.camera_y = max(0, min(self.camera_y, MAP_HEIGHT * TILE_SIZE - SCREEN_HEIGHT))
        
    def check_collisions(self):
        level_up_occurred = False
        
        for orb in self.experience_orbs[:]:
            dx = orb.x - self.player.x
            dy = orb.y - self.player.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < self.player.radius + orb.radius:
                if orb.collect_sound:
                    orb.collect_sound.play()
                if self.player.gain_experience(orb.value):
                    level_up_occurred = True
                self.experience_orbs.remove(orb)
                
        for money in self.money_items[:]:
            dx = money.x - self.player.x
            dy = money.y - self.player.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < self.player.radius + money.radius:
                if money.collect_sound:
                    money.collect_sound.play()
                self.player.money += money.value
                self.money_items.remove(money)
                
        for chest in self.chests:
            if not chest.opened:
                dx = chest.x - self.player.x
                dy = chest.y - self.player.y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist < self.player.radius + max(chest.width, chest.height) // 2:
                    item = chest.open(self.player)
                    if self.player.needs_level_up:
                        level_up_occurred = True
                    if item:
                        self.current_loot = item
                        self.show_loot_menu = True
                        self.paused = True
                        self.game_timer.pause()
                        
        for projectile in self.projectiles[:]:
            for enemy in self.enemies[:]:  # Utiliser une copie de la liste
                dx = projectile.x - enemy.x
                dy = projectile.y - enemy.y
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist < projectile.radius + enemy.radius:
                    if projectile in self.projectiles:
                        self.projectiles.remove(projectile)
                    
                    enemy_died = enemy.take_damage(projectile.damage)
                    
                    if enemy_died:
                        # ⭐ CORRECTION : Vérifier si l'ennemi est toujours dans la liste avant de le supprimer
                        if enemy in self.enemies:
                            self.enemies.remove(enemy)
                        
                        self.player.add_kill()
                        
                        # ⭐ VÉRIFIER SI C'EST UN BOSS
                        is_boss = hasattr(enemy, 'is_boss') and enemy.is_boss
                        
                        if is_boss:
                            print("🎉 BOSS VAINCU !")
                            # ⭐ CORRECTION : Reset des ennemis et projectiles avant de changer de niveau
                            self.enemies = []
                            self.projectiles = []
                            
                            # Passer au niveau suivant
                            self.change_level()
                        else:
                            # Récompenses pour ennemis normaux
                            for _ in range(3):
                                self.experience_orbs.append(ExperienceOrb(
                                    enemy.x + random.uniform(-20, 20),
                                    enemy.y + random.uniform(-20, 20),
                                    enemy.experience_value // 3,
                                    self.sprite_manager
                                ))
                            for _ in range(2):
                                self.money_items.append(Money(
                                    enemy.x + random.uniform(-20, 20),
                                    enemy.y + random.uniform(-20, 20),
                                    enemy.money_value // 2,
                                    self.sprite_manager 
                                ))
                    break  # ⭐ IMPORTANT : Sortir de la boucle après avoir traité la collision
                    
        for enemy in self.enemies:
            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            dist = math.sqrt(dx*dx + dy*dy)
            
            if dist < self.player.radius + enemy.radius:
                if enemy.attack_cooldown <= 0:
                    self.player.take_damage(enemy.damage)
                    enemy.attack_cooldown = 60
                    
        return level_up_occurred
        
    def generate_level_up_options(self):
        self.level_up_options = []
        
        for weapon in self.player.weapons:
            if weapon.level < weapon.max_level:
                self.level_up_options.append(f"Level up {weapon.name}")
                
        available_weapons = ["Fire Spirit", "Water Spirit", "Earth Spirit", "Air Spirit"]
        for weapon in available_weapons:
            if weapon not in [w.name for w in self.player.weapons]:
                self.level_up_options.append(f"Unlock {weapon}")
                
        self.level_up_options.extend([
            "Increase Health",
            "Increase Speed"
        ])
        
        if len(self.level_up_options) > 3:
            self.level_up_options = random.sample(self.level_up_options, 3)
            
    def apply_level_up_choice(self, choice):
        if choice.startswith("Level up"):
            weapon_name = choice.replace("Level up ", "")
            for weapon in self.player.weapons:
                if weapon.name == weapon_name:
                    weapon.level_up()
                    break
        elif choice.startswith("Unlock"):
            weapon_name = choice.replace("Unlock ", "")
            element = weapon_name.split(" ")[0].upper()
            self.player.weapons.append(Weapon(weapon_name, element, 15, 40))
        elif choice == "Increase Health":
            self.player.max_health += 20
            self.player.health = self.player.max_health
        elif choice == "Increase Speed":
            self.player.speed += 0.5

    def draw_map(self):
        start_x = (self.camera_x // TILE_SIZE) * TILE_SIZE
        start_y = (self.camera_y // TILE_SIZE) * TILE_SIZE
        
        theme_config = self.level_manager.get_current_theme_config()
        color1, color2 = theme_config['colors']
        border_color = theme_config['tile_border']
        
        # Vérifier si des tiles sont disponibles
        use_tiles = bool(self.sprite_manager.tiles)
        
        for x in range(int(start_x), int(start_x) + SCREEN_WIDTH + TILE_SIZE, TILE_SIZE):
            for y in range(int(start_y), int(start_y) + SCREEN_HEIGHT + TILE_SIZE, TILE_SIZE):
                screen_x = x - self.camera_x
                screen_y = y - self.camera_y
                
                # Déterminer le type de tile (damier)
                is_dark_tile = (x // TILE_SIZE + y // TILE_SIZE) % 2 == 0
                
                if use_tiles:
                    # Utiliser les images de tiles
                    tile_type = 'dark' if is_dark_tile else 'light'
                    tile_surface = self.sprite_manager.get_tile(tile_type)
                    
                    if tile_surface:
                        self.screen.blit(tile_surface, (screen_x, screen_y))
                    else:
                        # Fallback sur les couleurs si la tile n'est pas trouvée
                        color = color1 if is_dark_tile else color2
                        pygame.draw.rect(self.screen, color, (screen_x, screen_y, TILE_SIZE, TILE_SIZE))
                else:
                    # Utiliser les couleurs de secours
                    color = color1 if is_dark_tile else color2
                    pygame.draw.rect(self.screen, color, (screen_x, screen_y, TILE_SIZE, TILE_SIZE))
                
    def draw_ui(self):
        # ==================== BARRE DE SANTÉ ====================
        bar_width = 200
        bar_height = 20
        health_ratio = self.player.health / self.player.max_health
        pygame.draw.rect(self.screen, RED, (20, 20, bar_width, bar_height))
        pygame.draw.rect(self.screen, GREEN, (20, 20, bar_width * health_ratio, bar_height))
        pygame.draw.rect(self.screen, WHITE, (20, 20, bar_width, bar_height), 2)
        
        # ==================== BARRE D'EXPÉRIENCE ====================
        exp_ratio = self.player.experience / self.player.experience_to_level
        pygame.draw.rect(self.screen, DARK_BLUE, (20, 50, bar_width, bar_height))
        pygame.draw.rect(self.screen, TURQUOISE, (20, 50, bar_width * exp_ratio, bar_height))
        pygame.draw.rect(self.screen, WHITE, (20, 50, bar_width, bar_height), 2)
        
        # ==================== TIMER PRINCIPAL ====================
        timer_text = self.big_font.render(self.game_timer.get_formatted_time(), True, GOLD)
        timer_rect = timer_text.get_rect(center=(SCREEN_WIDTH // 2, 30))
        
        # Fond semi-transparent pour le timer
        timer_bg = pygame.Surface((timer_rect.width + 20, timer_rect.height + 10), pygame.SRCALPHA)
        timer_bg.fill((0, 0, 0, 150))
        self.screen.blit(timer_bg, (timer_rect.x - 10, timer_rect.y - 5))
        self.screen.blit(timer_text, timer_rect)
        
        # ==================== COMPTEUR DE KILLS ====================
        kill_text = self.big_font.render(f"💀 {self.player.kills}", True, RED)
        kill_rect = kill_text.get_rect(topright=(SCREEN_WIDTH - 20, 20))
        
        kill_bg = pygame.Surface((kill_rect.width + 20, kill_rect.height + 10), pygame.SRCALPHA)
        kill_bg.fill((0, 0, 0, 150))
        self.screen.blit(kill_bg, (kill_rect.x - 10, kill_rect.y - 5))
        self.screen.blit(kill_text, kill_rect)
        
        # ==================== STATS DU JOUEUR ====================
        stats = [
            f"Level: {self.player.level}",
            f"Health: {int(self.player.health)}/{self.player.max_health}",
            f"Money: {self.player.money}",
            f"XP: {self.player.experience}/{self.player.experience_to_level}"
        ]
        
        for i, stat in enumerate(stats):
            text = self.font.render(stat, True, WHITE)
            self.screen.blit(text, (250, 20 + i * 25))
            
        # ==================== ARMES ====================
        for i, weapon in enumerate(self.player.weapons):
            text = self.font.render(f"{weapon.name} Lv.{weapon.level}", True, WHITE)
            self.screen.blit(text, (20, 80 + i * 25))
        
        # ==================== BARRE DE PROGRESSION DU NIVEAU (EN BAS) ====================
        level_progress = self.level_manager.get_level_progress()
        level_bar_width = 300
        level_bar_height = 8
        level_bar_x = SCREEN_WIDTH // 2 - level_bar_width // 2
        level_bar_y = SCREEN_HEIGHT - 30
        
        # Fond de la barre
        pygame.draw.rect(self.screen, (50, 50, 50), (level_bar_x, level_bar_y, level_bar_width, level_bar_height))
        # Progression
        pygame.draw.rect(self.screen, BLUE, (level_bar_x, level_bar_y, level_bar_width * level_progress, level_bar_height))
        # Bordure
        pygame.draw.rect(self.screen, WHITE, (level_bar_x, level_bar_y, level_bar_width, level_bar_height), 1)
        
        # Nom du niveau
        level_name = self.level_manager.get_current_level()['name']
        level_text = self.font.render(level_name, True, WHITE)
        self.screen.blit(level_text, (SCREEN_WIDTH // 2 - level_text.get_width() // 2, level_bar_y - 25))
        
        # Temps restant
        time_remaining = self.level_manager.get_level_time_remaining()
        minutes = int(time_remaining) // 60
        seconds = int(time_remaining) % 60
        time_text = self.font.render(f"{minutes:02d}:{seconds:02d}", True, WHITE)
        self.screen.blit(time_text, (level_bar_x + level_bar_width + 10, level_bar_y - 3))
            
    def draw_loot_menu(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        title = self.big_font.render("LOOT TROUVÉ!", True, GOLD)
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 150))
        
        loot_text = self.big_font.render(self.current_loot, True, WHITE)
        self.screen.blit(loot_text, (SCREEN_WIDTH//2 - loot_text.get_width()//2, 250))
        
        accept_text = self.font.render("Cliquez pour continuer", True, WHITE)
        self.screen.blit(accept_text, (SCREEN_WIDTH//2 - accept_text.get_width()//2, 350))
            
    def draw_level_up_menu(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        self.screen.blit(overlay, (0, 0))
        
        title = self.big_font.render("LEVEL UP! Choose an upgrade:", True, WHITE)
        self.screen.blit(title, (SCREEN_WIDTH//2 - title.get_width()//2, 100))
        
        option_rects = []
        for i, option in enumerate(self.level_up_options):
            text = self.font.render(option, True, WHITE)
            rect = pygame.Rect(0, 0, 400, 50)
            rect.centerx = SCREEN_WIDTH // 2
            rect.y = 200 + i * 70
            
            # Changer la couleur si c'est l'option sélectionnée
            if i == self.selected_option:
                pygame.draw.rect(self.screen, (100, 100, 100), rect)  # Fond gris pour la sélection
            else:
                pygame.draw.rect(self.screen, (50, 50, 50), rect)
                
            pygame.draw.rect(self.screen, WHITE, rect, 2)
            self.screen.blit(text, (rect.centerx - text.get_width()//2, rect.centery - text.get_height()//2))
            
            option_rects.append(rect)
        
        # Instructions pour le contrôleur
        if controller.connected:
            instructions = self.font.render("D-Pad: Naviguer  |  Croix: Valider  |  Rond: Retour", True, WHITE)
            self.screen.blit(instructions, (SCREEN_WIDTH//2 - instructions.get_width()//2, 500))
        
        return option_rects

    def draw_end_screen(self):
        """Affiche l'écran de fin (game over ou victoire)"""
        self.screen.fill(BLACK)
        
        if self.victory:
            title_text = self.big_font.render("VICTOIRE !", True, GOLD)
            message = "Vous avez vaincu tous les niveaux !"
        else:
            title_text = self.big_font.render("GAME OVER", True, RED)
            message = "Vous avez été vaincu..."
        
        self.screen.blit(title_text, (SCREEN_WIDTH//2 - title_text.get_width()//2, SCREEN_HEIGHT//2 - 100))
        
        # Stats finales
        stats = [
            f"Temps total: {self.game_timer.get_formatted_time()}",
            f"Ennemis tués: {self.player.kills}",
            f"Niveau atteint: {self.player.level}",
            f"Niveaux complétés: {self.level_manager.current_level_index + 1}/{len(GAME_LEVELS)}",
            message
        ]
        
        for i, stat in enumerate(stats):
            text = self.font.render(stat, True, WHITE)
            self.screen.blit(text, (SCREEN_WIDTH//2 - text.get_width()//2, SCREEN_HEIGHT//2 - 20 + i * 30))
        
        restart_text = self.font.render("Press R to restart", True, WHITE)
        self.screen.blit(restart_text, (SCREEN_WIDTH//2 - restart_text.get_width()//2, SCREEN_HEIGHT//2 + 120))

    def run(self):
        running = True
        
        while running:
            # Gestion du contrôleur pour les menus
            if controller.connected:
                self.handle_controller_menu_input()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # Échap pour quitter les menus
                        if self.show_upgrade_shop:
                            self.show_upgrade_shop = False
                            self.paused = False
                            self.game_timer.resume()
                        elif self.show_elemental_shop:
                            self.show_elemental_shop = False
                            self.paused = False
                            self.game_timer.resume()
                        elif self.show_level_up_menu:
                            self.show_level_up_menu = False
                            self.paused = False
                            self.game_timer.resume()
                        elif self.dialogue_manager.active:
                            # Forcer la fermeture du dialogue
                            self.dialogue_manager.active = False
                            self.paused = False
                            if self.pending_boss_spawn:
                                self.spawn_boss()
                                self.pending_boss_spawn = False
                        else:
                            running = False
                            
                    elif event.key == pygame.K_r and (self.game_over or self.victory):
                        self.reset_game()

                    elif self.dialogue_manager.active:
                        if event.key == pygame.K_SPACE:
                            if not self.dialogue_manager.next_line():
                                self.paused = False
                                self.dialogue_manager.active = False  # ⭐ Force la fermeture
                                
                                # ⭐ Spawn boss APRÈS le dialogue
                                if self.pending_boss_spawn:
                                    print("🐉 Dialogue terminé, spawn du boss...")
                                    self.spawn_boss()
                                    self.pending_boss_spawn = False

                    # Navigation boutique upgrade
                    elif self.show_upgrade_shop:
                        if event.key == pygame.K_UP:
                            self.selected_upgrade_option = (self.selected_upgrade_option - 1) % len(self.upgrade_options)
                        elif event.key == pygame.K_DOWN:
                            self.selected_upgrade_option = (self.selected_upgrade_option + 1) % len(self.upgrade_options)
                        elif event.key == pygame.K_SPACE:
                            self.apply_upgrade_choice(self.selected_upgrade_option)

                    # Navigation boutique élémentaire
                    elif self.show_elemental_shop:
                        if event.key == pygame.K_UP:
                            self.selected_elemental_option = (self.selected_elemental_option - 1) % len(self.elemental_options)
                        elif event.key == pygame.K_DOWN:
                            self.selected_elemental_option = (self.selected_elemental_option + 1) % len(self.elemental_options)
                        elif event.key == pygame.K_SPACE:
                            self.apply_elemental_choice(self.selected_elemental_option)

                    # Navigation level up menu
                    elif self.show_level_up_menu:
                        if event.key == pygame.K_UP:
                            self.selected_option = (self.selected_option - 1) % len(self.level_up_options)
                            if self.menu_navigate_sound:
                                self.menu_navigate_sound.play()
                        elif event.key == pygame.K_DOWN:
                            self.selected_option = (self.selected_option + 1) % len(self.level_up_options)
                            if self.menu_navigate_sound:
                                self.menu_navigate_sound.play()
                        elif event.key == pygame.K_SPACE:
                            self.apply_level_up_choice(self.level_up_options[self.selected_option])
                            if self.menu_select_sound:
                                self.menu_select_sound.play() 
                            self.show_level_up_menu = False
                            self.paused = False
                            self.game_timer.resume()

                    # Espace pour passer les dialogues
                    elif event.key == pygame.K_SPACE and self.dialogue_manager.active:
                        if not self.dialogue_manager.next_line():
                            self.paused = False

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = pygame.mouse.get_pos()
                    
                    # Clic pour passer les dialogues
                    if self.dialogue_manager.active:
                        if not self.dialogue_manager.next_line():
                            self.paused = False
                    
                    # Boutique upgrade
                    elif self.show_upgrade_shop:
                        option_rects = self.draw_upgrade_shop()
                        for i, rect in enumerate(option_rects):
                            if rect.collidepoint(mouse_pos):
                                self.apply_upgrade_choice(i)
                                break
                    
                    # Boutique élémentaire
                    elif self.show_elemental_shop:
                        option_rects = self.draw_elemental_shop()
                        for i, rect in enumerate(option_rects):
                            if rect.collidepoint(mouse_pos):
                                self.apply_elemental_choice(i)
                                break
                    
                    # Level up menu
                    elif self.show_level_up_menu:
                        option_rects = []
                        for i, option in enumerate(self.level_up_options):
                            rect = pygame.Rect(0, 0, 400, 50)
                            rect.centerx = SCREEN_WIDTH // 2
                            rect.y = 200 + i * 70
                            option_rects.append(rect)
                        
                        for i, rect in enumerate(option_rects):
                            if rect.collidepoint(mouse_pos):
                                self.apply_level_up_choice(self.level_up_options[i])
                                self.show_level_up_menu = False
                                self.paused = False
                                self.game_timer.resume()
                                break
                    
                    # Loot menu
                    elif self.show_loot_menu:
                        self.show_loot_menu = False
                        self.paused = False
                        self.game_timer.resume()
                        self.current_loot = None

            # Game over ou victoire
            if self.game_over or self.victory:
                self.draw_end_screen()
                pygame.display.flip()
                self.clock.tick(FPS)
                continue
            
            # Update game state uniquement si pas en pause
            if not self.paused:
                dx, dy = 0, 0
                
                # Keyboard input
                keys = pygame.key.get_pressed()
                if keys[pygame.K_w] or keys[pygame.K_UP]:
                    dy -= 1
                if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                    dy += 1
                if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                    dx -= 1
                if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                    dx += 1
                
                # Controller input
                if controller.connected:
                    movement = controller.get_left_stick()
                    dead_zone = 0.2
                    magnitude = math.sqrt(movement[0]**2 + movement[1]**2)
                    
                    if magnitude > dead_zone:
                        dx = movement[0] * abs(movement[0])
                        dy = movement[1] * abs(movement[1])
                
                # Update player
                collidable_sprites = [obj for obj in self.environment_objects if obj.collidable]
                self.player.move(dx, dy, collidable_sprites)
                
                # Add this call every frame
                self.handle_environment_collisions()
                self.player.update()
                
                # Update camera
                self.update_camera()
                
                # Update timer
                self.game_timer.get_elapsed_time()
                
                # Spawn enemies
                self.enemy_spawn_timer += 1
                if self.enemy_spawn_timer >= 60:
                    self.enemy_spawn_timer = 0
                    num_enemies = min(5, 1 + self.player.level // 3)
                    for _ in range(num_enemies):
                        self.spawn_enemy()
                        
                # Spawn chests
                self.chest_spawn_timer += 1
                if self.chest_spawn_timer >= 600:
                    self.chest_spawn_timer = 0
                    self.spawn_chest()
                    
                    
                # Update weapons and projectiles
                for weapon in self.player.weapons:
                    new_projectiles = weapon.update(self.player.x, self.player.y, self.enemies)
                    self.projectiles.extend(new_projectiles)
                    
                # Update projectiles
                for projectile in self.projectiles[:]:
                    if projectile.update():
                        self.projectiles.remove(projectile)
                        
                # Update experience orbs
                for orb in self.experience_orbs:
                    orb.update(self.player.x, self.player.y)
                    
                # Update money items
                for money in self.money_items:
                    money.update(self.player.x, self.player.y)
                    
                # Check collisions
                level_up_occurred = self.check_collisions()
                
                # Check for level up
                if self.player.needs_level_up:
                    self.player.level_up()
                    self.show_level_up_menu = True
                    self.generate_level_up_options()
                    self.paused = True
                    self.game_timer.pause()
                    
                # Check for game over
                if self.player.health <= 0:
                    self.game_over = True

                # Update level manager
                current_time = self.game_timer.get_elapsed_time()
                self.level_manager.update(current_time)
                self.check_altar_spawn()
                self.update_altars()
                self.check_altar_interactions()

                self.update_random_dialogues()

                for enemy in self.enemies:
                    enemy.update(self.player.x, self.player.y)
                    
                    # ⭐ Si c'est le boss, chance de déclencher un dialogue aléatoire
                    if hasattr(enemy, 'is_boss') and enemy.is_boss:
                        # 0.05% de chance par frame = environ tous les 2-3 secondes
                        if random.random() < 0.0005:
                            self.trigger_random_boss_taunt()
            
            # Draw everything (même en pause)
            self.draw_map()
            self.draw_environment()
            
            # Draw chests
            for chest in self.chests:
                chest.draw(self.screen, self.camera_x, self.camera_y)
                
            # Draw experience orbs
            for orb in self.experience_orbs:
                orb.draw(self.screen, self.camera_x, self.camera_y)
                
            # Draw money items
            for money in self.money_items:
                money.draw(self.screen, self.camera_x, self.camera_y)
                
            # Draw enemies
            for enemy in self.enemies:
                enemy.draw(self.screen, self.camera_x, self.camera_y)
                
            # Draw projectiles
            for projectile in self.projectiles:
                projectile.draw(self.screen, self.camera_x, self.camera_y)
                
            # Draw player
            self.player.draw(self.screen, self.camera_x, self.camera_y)
            
            # Draw altars
            self.draw_altars()
            
            # Draw UI
            self.draw_ui()

            # Draw dialogues
            self.dialogue_manager.draw(self.screen)
            
            # Draw menus
            if self.show_loot_menu:
                self.draw_loot_menu()
                
            if self.show_level_up_menu:
                self.draw_level_up_menu()
            
            if self.show_upgrade_shop:
                self.draw_upgrade_shop()
            
            if self.show_elemental_shop:
                self.draw_elemental_shop()

            if controller.connected:
                controller.update()
                
            if self.dialogue_manager.active and not self.paused:
                self.dialogue_manager.update()
            
            self.dialogue_manager.draw(self.screen)
            
            pygame.display.flip()
            self.clock.tick(FPS)
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = Game()
    game.run()





# dialogue.csv
