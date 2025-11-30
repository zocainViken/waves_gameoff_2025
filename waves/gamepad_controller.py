# game_controller.py

import pygame

class Controller:
    """
    Gestionnaire de manette pour Warriors Awakening
    Compatible avec Xbox, PlayStation, et manettes génériques
    """
    
    def __init__(self):
        pygame.joystick.init()
        self.joystick = None
        self.deadzone = 0.15  # Zone morte pour les joysticks
        
        # Mapping des boutons (Xbox/PlayStation)
        self.button_map = {
            'A': 0,          # A (Xbox) / Croix (PS)
            'B': 1,          # B (Xbox) / Rond (PS)
            'X': 2,          # X (Xbox) / Carré (PS)
            'Y': 3,          # Y (Xbox) / Triangle (PS)
            'LB': 4,         # Bumper gauche
            'RB': 5,         # Bumper droit
            'BACK': 6,       # Back/Select
            'START': 7,      # Start
            'LS': 8,         # Stick gauche (clic)
            'RS': 9,         # Stick droit (clic)
        }
        
        # Axes des joysticks
        self.axis_map = {
            'LEFT_X': 0,     # Stick gauche horizontal
            'LEFT_Y': 1,     # Stick gauche vertical
            'RIGHT_X': 2,    # Stick droit horizontal
            'RIGHT_Y': 3,    # Stick droit vertical
            'LT': 4,         # Gâchette gauche (trigger)
            'RT': 5,         # Gâchette droite (trigger)
        }
        
        # D-pad (croix directionnelle) - peut varier selon la manette
        self.hat = (0, 0)  # (x, y) où -1, 0, 1
        
        self.connected = False
        self.detect_controller()
    
    def detect_controller(self):
        """Détecte et initialise la première manette connectée"""
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.connected = True
            print(f"✓ Manette connectée: {self.joystick.get_name()}")
            print(f"  - Boutons: {self.joystick.get_numbuttons()}")
            print(f"  - Axes: {self.joystick.get_numaxes()}")
            print(f"  - Chapeaux (D-pad): {self.joystick.get_numhats()}")
            return True
        else:
            print("✗ Aucune manette détectée")
            self.connected = False
            return False
    
    def reconnect(self):
        """Tente de reconnecter une manette"""
        pygame.joystick.quit()
        pygame.joystick.init()
        return self.detect_controller()

    def get_buttons(self):
        """Retourne l'état de tous les boutons"""
        if self.connected:
            return [self.joystick.get_button(i) for i in range(self.joystick.get_numbuttons())]
        return []

    def get_dpad(self):
        """Retourne l'état du D-Pad : (gauche, droite, haut, bas)"""
        if self.connected:
            hat = self.joystick.get_hat(0)  # Le premier chapeau (D-Pad)
            return [
                hat[0] == -1,  # Gauche
                hat[0] == 1,   # Droite  
                hat[1] == 1,   # Haut
                hat[1] == -1   # Bas
        ]
        return [False, False, False, False]

    def get_button(self, button_name):
        """
        Retourne True si le bouton est pressé
        button_name: 'A', 'B', 'X', 'Y', 'LB', 'RB', 'START', etc.
        """
        if not self.connected or self.joystick is None:
            return False
        
        button_id = self.button_map.get(button_name)
        if button_id is not None and button_id < self.joystick.get_numbuttons():
            return self.joystick.get_button(button_id)
        return False
    
    def get_axis(self, axis_name):
        """
        Retourne la valeur de l'axe (-1.0 à 1.0)
        axis_name: 'LEFT_X', 'LEFT_Y', 'RIGHT_X', 'RIGHT_Y', 'LT', 'RT'
        """
        if not self.connected or self.joystick is None:
            return 0.0
        
        axis_id = self.axis_map.get(axis_name)
        if axis_id is not None and axis_id < self.joystick.get_numaxes():
            value = self.joystick.get_axis(axis_id)
            # Appliquer la zone morte
            if abs(value) < self.deadzone:
                return 0.0
            return value
        return 0.0
    
    def get_dpad(self):
        """
        Retourne la direction du D-pad (croix directionnelle)
        Returns: (x, y) où x et y sont -1, 0, ou 1
        """
        if not self.connected or self.joystick is None:
            return (0, 0)
        
        if self.joystick.get_numhats() > 0:
            return self.joystick.get_hat(0)
        return (0, 0)
    
    def get_left_stick(self):
        """Retourne les valeurs du stick gauche (x, y)"""
        return (self.get_axis('LEFT_X'), self.get_axis('LEFT_Y'))
    
    def get_right_stick(self):
        """Retourne les valeurs du stick droit (x, y)"""
        return (self.get_axis('RIGHT_X'), self.get_axis('RIGHT_Y'))
    
    def get_triggers(self):
        """Retourne les valeurs des gâchettes (left, right)"""
        return (self.get_axis('LT'), self.get_axis('RT'))
    
    def get_movement_vector(self):
        """
        Retourne un vecteur de mouvement normalisé pour le jeu
        Utilise le stick gauche ou le D-pad
        Returns: (x, y) normalisé
        """
        # Essayer d'abord le stick gauche
        x, y = self.get_left_stick()
        
        # Si pas de mouvement sur le stick, utiliser le D-pad
        if x == 0 and y == 0:
            dpad = self.get_dpad()
            x, y = dpad[0], -dpad[1]  # Inverser Y pour correspondre aux coordonnées d'écran
        
        return (x, y)
    
    def is_any_button_pressed(self):
        """Vérifie si n'importe quel bouton est pressé"""
        if not self.connected or self.joystick is None:
            return False
        
        for i in range(self.joystick.get_numbuttons()):
            if self.joystick.get_button(i):
                return True
        return False
    
    def rumble(self, low_frequency=0.5, high_frequency=0.5, duration=500):
        """
        Fait vibrer la manette (si supporté)
        low_frequency: intensité basse fréquence (0.0 à 1.0)
        high_frequency: intensité haute fréquence (0.0 à 1.0)
        duration: durée en millisecondes
        """
        if self.connected and self.joystick is not None:
            try:
                self.joystick.rumble(low_frequency, high_frequency, duration)
            except AttributeError:
                # La manette ne supporte pas la vibration
                pass
    
    def stop_rumble(self):
        """Arrête la vibration"""
        if self.connected and self.joystick is not None:
            try:
                self.joystick.stop_rumble()
            except AttributeError:
                pass
    
    def update(self):
        """
        Met à jour l'état de la manette
        À appeler une fois par frame
        """
        # Vérifier si la manette est toujours connectée
        if self.connected and self.joystick is not None:
            try:
                # Tester si la manette est toujours active
                _ = self.joystick.get_button(0)
            except:
                print("✗ Manette déconnectée")
                self.connected = False
                self.joystick = None
    
    def get_info(self):
        """Retourne les informations sur la manette"""
        if not self.connected or self.joystick is None:
            return "Aucune manette connectée"
        
        info = f"Manette: {self.joystick.get_name()}\n"
        info += f"GUID: {self.joystick.get_guid()}\n"
        info += f"Nombre de boutons: {self.joystick.get_numbuttons()}\n"
        info += f"Nombre d'axes: {self.joystick.get_numaxes()}\n"
        info += f"Nombre de chapeaux: {self.joystick.get_numhats()}\n"
        return info


# Exemple d'utilisation et test
if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Test Manette")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 24)
    
    controller = Controller()
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.JOYBUTTONDOWN:
                print(f"Bouton {event.button} pressé")
            elif event.type == pygame.JOYAXISMOTION:
                print(f"Axe {event.axis}: {event.value:.2f}")
        
        controller.update()
        
        # Affichage des infos
        screen.fill((0, 0, 0))
        y_pos = 20
        
        if controller.connected:
            # Afficher l'état de la manette
            texts = [
                f"Manette: {controller.joystick.get_name()}",
                "",
                f"Stick Gauche: {controller.get_left_stick()}",
                f"Stick Droit: {controller.get_right_stick()}",
                f"D-pad: {controller.get_dpad()}",
                f"Gâchettes: {controller.get_triggers()}",
                "",
                "Boutons:",
                f"A: {controller.get_button('A')}  B: {controller.get_button('B')}",
                f"X: {controller.get_button('X')}  Y: {controller.get_button('Y')}",
                f"LB: {controller.get_button('LB')}  RB: {controller.get_button('RB')}",
                f"Start: {controller.get_button('START')}  Back: {controller.get_button('BACK')}",
                "",
                "Appuyez sur A pour vibrer",
                "Appuyez sur Échap pour quitter"
            ]
            
            for text in texts:
                surf = font.render(text, True, (255, 255, 255))
                screen.blit(surf, (20, y_pos))
                y_pos += 30
            
            # Test de vibration
            if controller.get_button('A'):
                controller.rumble(0.7, 0.7, 200)
        else:
            text = font.render("Aucune manette connectée", True, (255, 0, 0))
            screen.blit(text, (20, y_pos))
            y_pos += 40
            text = font.render("Appuyez sur R pour reconnecter", True, (255, 255, 255))
            screen.blit(text, (20, y_pos))
            
            # Tenter de reconnecter
            keys = pygame.key.get_pressed()
            if keys[pygame.K_r]:
                controller.reconnect()
        
        # Quitter avec Échap
        keys = pygame.key.get_pressed()
        if keys[pygame.K_ESCAPE]:
            running = False
        
        pygame.display.flip()
        clock.tick(60)
    
    pygame.quit()







