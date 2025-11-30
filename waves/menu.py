# menu.py

import pygame
import sys
import os
from gif_loader import GifLoader
from Warriors_Awakening_Violent_Elemental_Spirits import Game
from config import *
from gamepad_controller import Controller

# Initialisation
pygame.init()
controller = Controller()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Warriors Awakening: Violent Elemental Spirits")

# Charger toutes les frames d'animation
def load_animation_frames(folder_path):
    """Charge toutes les images d'un dossier et les redimensionne"""
    frames = []
    # Obtenir tous les fichiers .png dans le dossier (triés par nom)
    files = sorted([f for f in os.listdir(folder_path) if f.endswith(('.png', '.jpg', '.jpeg'))])
    
    print(f"Chargement de {len(files)} frames...")
    for filename in files:
        img_path = os.path.join(folder_path, filename)
        img = pygame.image.load(img_path).convert()
        img = pygame.transform.scale(img, (SCREEN_WIDTH, SCREEN_HEIGHT))
        frames.append(img)
    
    return frames

# ⭐ CHARGER ET JOUER LA MUSIQUE
try:
    # Change le chemin vers ton fichier audio
    pygame.mixer.music.load("sounds/menu/Eternal_Dawn_0.mp3")  # Supporte: .mp3, .ogg, .wav
    pygame.mixer.music.set_volume(main_music)  # Volume de 0.0 à 1.0
    pygame.mixer.music.play(-1)  # -1 = boucle infinie
    print("Musique chargée avec succès!")
except pygame.error as e:
    print(f"Erreur lors du chargement de la musique: {e}")

# Charger les frames (change le chemin selon ton dossier)
try:
    background_frames = load_animation_frames("images/menu/menu_2")
    #background_frames = GifLoader("images/menu/menu_2.gif", scale=(200, 200))
except:
    # Fallback sur une image fixe si le dossier n'existe pas
    print("Dossier frames non trouvé, utilisation d'une image fixe")
    background_frames = [pygame.image.load("images/menu/00043-2650751858.png").convert()]
    background_frames[0] = pygame.transform.scale(background_frames[0], (SCREEN_WIDTH, SCREEN_HEIGHT))

# Polices
font_title = pygame.font.Font("fonts/Cinzel-Bold.ttf", 80)
font_subtitle = pygame.font.Font("fonts/Cinzel-Regular.ttf", 30)
font_btn = pygame.font.Font("fonts/Cinzel-Regular.ttf", 24)
font_instructions = pygame.font.Font("fonts/Cinzel-Regular.ttf", 18)

# Fonction pour dessiner un rectangle transparent
def draw_transparent_rect(surface, color, rect, alpha):
    """Dessine un rectangle avec transparence"""
    shape_surf = pygame.Surface(pygame.Rect(rect).size, pygame.SRCALPHA)
    pygame.draw.rect(shape_surf, (*color, alpha), shape_surf.get_rect())
    surface.blit(shape_surf, rect)

# Fonction pour dessiner un bouton avec transparence
def draw_button(screen, text, x, y, width, height, inactive_color, active_color, is_hovered=False, is_selected=False):
    """Dessine un bouton avec différents états"""
    
    # Couleur en fonction de l'état
    if is_selected:
        # Bouton sélectionné (contrôleur)
        draw_transparent_rect(screen, active_color, (x, y, width, height), 220)
        pygame.draw.rect(screen, WHITE, (x, y, width, height), 4)
    elif is_hovered:
        # Souris survolée
        draw_transparent_rect(screen, active_color, (x, y, width, height), 200)
        pygame.draw.rect(screen, active_color, (x, y, width, height), 3)
    else:
        # État normal
        draw_transparent_rect(screen, inactive_color, (x, y, width, height), 150)
        pygame.draw.rect(screen, inactive_color, (x, y, width, height), 2)
    
    # Texte du bouton
    text_surf = font_btn.render(text, True, WHITE)
    text_rect = text_surf.get_rect(center=(x + width/2, y + height/2))
    screen.blit(text_surf, text_rect)

# ⭐ CORRIGÉ : Gestion du contrôleur pour le menu
class MenuController:
    def __init__(self):
        self.selected_index = 0
        self.button_cooldown = 0
        self.cooldown_duration = 20  # Empêche la navigation trop rapide
        self.buttons = [
            {"text": "Jouer", "action": "play", "rect": pygame.Rect(SCREEN_WIDTH/2 - 100, 400, 200, 50)},
            {"text": "Options", "action": "options", "rect": pygame.Rect(SCREEN_WIDTH/2 - 100, 470, 200, 50)},
            {"text": "Controles", "action": "controls", "rect": pygame.Rect(SCREEN_WIDTH/2 - 100, 540, 200, 50)},
            {"text": "Quitter", "action": "quit", "rect": pygame.Rect(SCREEN_WIDTH/2 - 100, 610, 200, 50)}
        ]
    
    def update(self):
        """Met à jour l'état du contrôleur"""
        if self.button_cooldown > 0:
            self.button_cooldown -= 1
            
        if not controller.connected:
            return None
            
        controller.update()
        dpad = controller.get_dpad()  # Retourne (x, y) où x=-1,0,1 et y=-1,0,1
        
        # ⭐ CORRECTION : Utiliser get_button() avec les noms de boutons spécifiques
        button_A = controller.get_button('A')
        button_B = controller.get_button('B')
        button_START = controller.get_button('START')
        
        # Navigation avec D-Pad
        if self.button_cooldown == 0:
            # ⭐ CORRECTION : dpad[1] est l'axe Y: -1 = bas, 1 = haut
            if dpad[1] == 1:  # D-Pad haut
                self.selected_index = (self.selected_index - 1) % len(self.buttons)
                self.button_cooldown = self.cooldown_duration
            elif dpad[1] == -1:  # D-Pad bas
                self.selected_index = (self.selected_index + 1) % len(self.buttons)
                self.button_cooldown = self.cooldown_duration
        
        # Validation avec Croix (bouton A)
        if button_A:
            self.button_cooldown = self.cooldown_duration
            return self.buttons[self.selected_index]["action"]
        
        # Retour/Quitter avec Rond (bouton B) ou Start (bouton START)
        if button_B or button_START:
            return "quit"
            
        return None
    
    def get_mouse_selection(self, mouse_pos):
        """Retourne l'index du bouton survolé par la souris"""
        for i, button in enumerate(self.buttons):
            if button["rect"].collidepoint(mouse_pos):
                self.selected_index = i
                return i
        return self.selected_index
    
    def draw_instructions(self, screen):
        """Affiche les instructions pour le contrôleur"""
        if controller.connected:
            instructions = [
                "D-Pad: Naviguer",
                "Croix: Valider", 
                "Rond/Start: Quitter"
            ]
            
            y_pos = 700
            for instruction in instructions:
                text = font_instructions.render(instruction, True, WHITE)
                screen.blit(text, (SCREEN_WIDTH - text.get_width() - 20, y_pos))
                y_pos += 25

# Boucle principale du menu
def main_menu():
    clock = pygame.time.Clock()
    frame_index = 0
    frame_counter = 0
    FRAMES_PER_IMAGE = 2  # Change cette valeur pour ajuster la vitesse (plus = plus lent)
    
    # ⭐ NOUVEAU : Initialiser le contrôleur de menu
    menu_controller = MenuController()
    
    while True:
        clicked = False
        mouse_pos = pygame.mouse.get_pos()
        delta_time = clock.tick(60)
        
        # ⭐ NOUVEAU : Mettre à jour le contrôleur et récupérer les actions
        controller_action = menu_controller.update()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    clicked = True
            # ⭐ NOUVEAU : Permettre aussi la navigation clavier
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    menu_controller.selected_index = (menu_controller.selected_index - 1) % len(menu_controller.buttons)
                elif event.key == pygame.K_DOWN:
                    menu_controller.selected_index = (menu_controller.selected_index + 1) % len(menu_controller.buttons)
                elif event.key == pygame.K_RETURN:
                    controller_action = menu_controller.buttons[menu_controller.selected_index]["action"]
                elif event.key == pygame.K_ESCAPE:
                    controller_action = "quit"
        
        # ⭐ NOUVEAU : Mettre à jour la sélection souris
        menu_controller.get_mouse_selection(mouse_pos)
        
        # Afficher la frame actuelle
        screen.blit(background_frames[frame_index], (0, 0))
        
        # Avancer l'animation
        frame_counter += 1
        if frame_counter >= FRAMES_PER_IMAGE:
            frame_counter = 0
            frame_index = (frame_index + 1) % len(background_frames)
        
        # Rectangle semi-transparent derrière le titre
        title_bg_rect = (SCREEN_WIDTH/2 - 465, 100, 930, 150)
        draw_transparent_rect(screen, BLACK, title_bg_rect, 180)
        pygame.draw.rect(screen, GOLD, title_bg_rect, 3)
        
        # Titre
        title_text = font_title.render("Warriors Awakening:", True, GOLD)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH/2, 150))
        screen.blit(title_text, title_rect)
        
        # Sous-titre
        subtitle_text = font_subtitle.render("Violent Elemental Spirits", True, PURPLE)
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH/2, 220))
        screen.blit(subtitle_text, subtitle_rect)
        
        # Rectangle semi-transparent derrière les boutons
        buttons_bg_rect = (SCREEN_WIDTH/2 - 150, 370, 300, 315)
        draw_transparent_rect(screen, BLACK, buttons_bg_rect, 180)
        pygame.draw.rect(screen, PURPLE, buttons_bg_rect, 3)
        
        # ⭐ MODIFIÉ : Dessiner les boutons avec gestion contrôleur/souris
        for i, button_data in enumerate(menu_controller.buttons):
            is_hovered = button_data["rect"].collidepoint(mouse_pos)
            is_selected = (i == menu_controller.selected_index)
            
            draw_button(
                screen, 
                button_data["text"], 
                button_data["rect"].x, 
                button_data["rect"].y, 
                button_data["rect"].width, 
                button_data["rect"].height, 
                GOLD, 
                PURPLE, 
                is_hovered, 
                is_selected
            )
        
        # ⭐ NOUVEAU : Afficher les instructions contrôleur
        menu_controller.draw_instructions(screen)
        
        # ⭐ MODIFIÉ : Gestion des actions (souris + contrôleur)
        action_to_execute = None
        
        # Action souris
        if clicked:
            for i, button_data in enumerate(menu_controller.buttons):
                if button_data["rect"].collidepoint(mouse_pos):
                    action_to_execute = button_data["action"]
                    break
        
        # Action contrôleur/clavier
        if controller_action:
            action_to_execute = controller_action
        
        # Exécuter l'action
        if action_to_execute == "play":
            print("Lancer le jeu")
            game = Game()
            game.run()
        elif action_to_execute == "options":
            print("Afficher les options")
            # Ici vous pouvez appeler un menu d'options
        elif action_to_execute == "controls":
            print("Afficher les commandes")
            # Ici vous pouvez appeler un menu de contrôles
        elif action_to_execute == "quit":
            pygame.quit()
            sys.exit()
        
        pygame.display.flip()
        clock.tick(60)

if __name__ == '__main__':
    main_menu()