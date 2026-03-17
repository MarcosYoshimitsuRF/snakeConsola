import os
import time
import random

# Protección Multiplataforma
if os.name != 'nt':
    print("Error: Este juego de terminal usa librerías nativas de Windows.")
    exit()

import msvcrt

# --- CONSTANTES Y CONFIGURACIÓN ---
os.system("") # Habilita secuencias ANSI

WIDTH = 70  
HEIGHT = 35 

# Paleta de Colores ANSI
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
RESET = "\033[0m"
C_P1 = "\033[92m"       # Verde
C_P2 = "\033[96m"       # Cyan
C_FEVER = "\033[95m"    # Magenta Brillante
C_DEAD = "\033[1;31m"   # Rojo Sangre
C_F_SHARED = "\033[91m" # Rojo (Comida compartida P1)
C_F_P2 = "\033[93m"     # Amarillo (Comida exclusiva P2)
C_STAR = "\033[1;33m"   # Dorado
C_BORDER = "\033[38;5;239m" 
C_OBS = "\033[37m"      # Gris Claro
C_TEXT = "\033[1;37m"   

# Ruta segura para el archivo de guardado
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCORE_FILE = os.path.join(BASE_DIR, "snake_score.txt")

# --- FUNCIONES AUXILIARES GLOBALES ---
def move_cursor(x, y):
    return f"\033[{y+1};{(x*2)+1}H"

def draw(x, y, text, color=""):
    print(f"{move_cursor(x, y)}{color}{text}{RESET}", end="", flush=True)

def clear_keyboard():
    while msvcrt.kbhit(): msvcrt.getch()

def load_high_score():
    if os.path.exists(SCORE_FILE):
        try:
            with open(SCORE_FILE, "r") as f:
                return int(f.read().strip())
        except (ValueError, IOError):
            return 0
    return 0

def save_high_score(score):
    try:
        with open(SCORE_FILE, "w") as f:
            f.write(str(score))
    except IOError:
        pass # Fallo silencioso preventivo

# --- CLASES DEL JUEGO (ARQUITECTURA POO) ---
class Snake:
    def __init__(self, start_x, start_y, dx, dy, color, food_type):
        self.body = [(start_x, start_y), (start_x - dx, start_y - dy), (start_x - dx*2, start_y - dy*2)]
        self.dx = dx
        self.dy = dy
        self.move_queue = []  # COLA DE MOVIMIENTOS (Soluciona el Lag de Input)
        self.color = color
        self.food_type = food_type
        self.score = 0
        self.is_dead = False
        self.fever_end_time = 0

    def has_fever(self, current_time):
        return current_time < self.fever_end_time

    def get_render_color(self, current_time):
        return C_FEVER if self.has_fever(current_time) else self.color

    def set_direction(self, new_dx, new_dy):
        # Determina la dirección "efectiva" basándose en el último movimiento de la cola
        if self.move_queue:
            eff_dx, eff_dy = self.move_queue[-1]
        else:
            eff_dx, eff_dy = self.dx, self.dy

        # Bloquea giros de 180 grados Y evita encolar la misma dirección varias veces
        if (eff_dx != -new_dx or eff_dy != -new_dy) and (eff_dx != new_dx or eff_dy != new_dy):
            # Limita la cola a 3 movimientos para evitar un buffer overflow humano
            if len(self.move_queue) < 3:
                self.move_queue.append((new_dx, new_dy))

    def get_new_head(self, mode):
        # Procesa un movimiento de la cola por fotograma
        if self.move_queue:
            self.dx, self.dy = self.move_queue.pop(0)

        head_x, head_y = self.body[0]
        nx, ny = head_x + self.dx, head_y + self.dy

        # Lógica de Portales vs Muros Letales
        if mode == "survivor":
            if nx <= 0: nx = WIDTH
            elif nx > WIDTH: nx = 1
            if ny <= 0: ny = HEIGHT
            elif ny > HEIGHT: ny = 1
            
        return (nx, ny)

class GameEngine:
    def __init__(self, mode, high_score):
        # El constructor SÓLO guarda el estado global que persiste entre rondas
        self.mode = mode
        self.high_score = high_score
        self.wins_p1 = 0
        self.wins_p2 = 0
        self.snakes = []

    def get_free_pos(self):
        occupied = set(self.obstacles)
        for s in self.snakes: occupied.update(s.body)
        occupied.update(self.foods)
        if hasattr(self, 'star') and self.star: occupied.add(self.star)

        for _ in range(50):
            pos = (random.randint(1, WIDTH), random.randint(1, HEIGHT))
            if pos not in occupied: return pos
            
        all_pos = {(x,y) for x in range(1, WIDTH+1) for y in range(1, HEIGHT+1)}
        available = list(all_pos - occupied)
        return random.choice(available) if available else None

    def generate_obstacles(self, target_count):
        obs = set()
        attempts = 0
        shapes_placed = 0 # Contador matemático preciso
        
        while shapes_placed < target_count and attempts < 100:
            tx = random.randint(4, WIDTH - 6)
            ty = random.randint(4, HEIGHT - 6)
            shape = random.choice(["HORIZONTAL", "VERTICAL", "L_SHAPE", "SQUARE"])
            
            pts = []
            if shape == "HORIZONTAL": pts = [(tx+i, ty) for i in range(5)]
            elif shape == "VERTICAL": pts = [(tx, ty+i) for i in range(4)]
            elif shape == "L_SHAPE": pts = [(tx, ty+i) for i in range(4)] + [(tx+i, ty+3) for i in range(1, 4)]
            elif shape == "SQUARE": pts = [(tx,ty), (tx+1,ty), (tx,ty+1), (tx+1,ty+1)]

            if not any(p in obs for p in pts):
                # Validar zona de spawn
                if not any(10 < p[0] < WIDTH-10 and HEIGHT//2 - 3 < p[1] < HEIGHT//2 + 3 for p in pts):
                    obs.update(pts)
                    shapes_placed += 1
            attempts += 1
        return obs

    def draw_borders(self):
        print("\033[2J", end="") 
        char = "▒▒" if self.mode == "survivor" else "██"
        for x in range(WIDTH + 2):
            draw(x, 0, char, C_BORDER)
            draw(x, HEIGHT + 1, char, C_BORDER)
        for y in range(HEIGHT + 2):
            draw(0, y, char, C_BORDER)
            draw(WIDTH + 1, y, char, C_BORDER)

    def draw_scoreboard(self):
        # Programación defensiva: Verificar existencia antes de pintar
        if not self.snakes: return 
        
        if self.mode == "single":
            draw(2, 0, f" PUNTOS: {self.snakes[0].score:03d} ", C_P1)
        else:
            if len(self.snakes) > 1:
                draw(2, 0, f" [V: {self.wins_p1}] P1: {self.snakes[0].score:03d} ", C_P1)
                draw(WIDTH - 13, 0, f" P2: {self.snakes[1].score:03d} [V: {self.wins_p2}] ", C_P2)
            if self.mode == "survivor":
                draw(WIDTH//2 - 5, 0, " SURVIVOR ", "\033[1;37;41m")

    def process_input(self):
        while msvcrt.kbhit():
            key = msvcrt.getch()
            if key == b'\xe0': 
                key = msvcrt.getch()
                if len(self.snakes) > 1 and not self.snakes[1].is_dead:
                    p2 = self.snakes[1]
                    if key == b'H': p2.set_direction(0, -1)
                    elif key == b'P': p2.set_direction(0, 1)
                    elif key == b'K': p2.set_direction(-1, 0)
                    elif key == b'M': p2.set_direction(1, 0)
            else: 
                key = key.lower()
                if not self.snakes[0].is_dead:
                    p1 = self.snakes[0]
                    if key == b'w': p1.set_direction(0, -1)
                    elif key == b's': p1.set_direction(0, 1)
                    elif key == b'a': p1.set_direction(-1, 0)
                    elif key == b'd': p1.set_direction(1, 0)

    def run_round(self):
        # REINICIO ESTRICTO DE ESTADO POR RONDA
        self.delay = 0.08      
        self.min_delay = 0.035 
        
        self.draw_borders()
        self.obstacles = self.generate_obstacles(8) if self.mode == "survivor" else set()
        for obs in self.obstacles: draw(obs[0], obs[1], "██", C_OBS)

        self.snakes = [Snake(WIDTH//4, HEIGHT//2, 1, 0, C_P1, "p1")]
        if self.mode != "single":
            self.snakes.append(Snake(WIDTH - WIDTH//4, HEIGHT//2, -1, 0, C_P2, "p2"))

        self.foods = {} 
        self.star = None

        if self.mode in ["single", "multi"]:
            for _ in range(6): self.foods[self.get_free_pos()] = "shared"
        else:
            for _ in range(5):
                self.foods[self.get_free_pos()] = "p1_exclusive"
                self.foods[self.get_free_pos()] = "p2_exclusive"

        for pos, f_type in self.foods.items():
            color = C_F_SHARED if f_type in ["shared", "p1_exclusive"] else C_F_P2
            draw(pos[0], pos[1], "██", color)

        for s in self.snakes:
            for pos in s.body: draw(pos[0], pos[1], "██", s.color)
        
        self.draw_scoreboard()
        clear_keyboard()
        playing = True

        while playing:
            now = time.time()
            self.process_input()
            
            new_heads = [s.get_new_head(self.mode) for s in self.snakes]

            # Comprobar Colisiones
            for i, s in enumerate(self.snakes):
                nh = new_heads[i]
                
                if self.mode != "survivor" and (nh[0] <= 0 or nh[0] > WIDTH or nh[1] <= 0 or nh[1] > HEIGHT):
                    s.is_dead = True
                
                if nh in self.obstacles and not s.has_fever(now):
                    s.is_dead = True
                
                for other_s in self.snakes:
                    if nh in other_s.body: s.is_dead = True
                
                if len(self.snakes) > 1 and new_heads[0] == new_heads[1]:
                    self.snakes[0].is_dead = self.snakes[1].is_dead = True
                
                if self.mode == "survivor" and nh in self.foods:
                    if s.food_type == "p1" and self.foods[nh] == "p2_exclusive": s.is_dead = True
                    if s.food_type == "p2" and self.foods[nh] == "p1_exclusive": s.is_dead = True

            if any(s.is_dead for s in self.snakes):
                break 

            # Mover y Comer
            for i, s in enumerate(self.snakes):
                nh = new_heads[i]
                s.body.insert(0, nh) 
                ate_food = False

                if self.star and nh == self.star:
                    s.score += 50
                    s.fever_end_time = now + 5.0
                    self.star = None
                    ate_food = True

                if nh in self.foods and not s.is_dead:
                    f_type = self.foods.pop(nh) 
                    ate_food = True
                    new_pos = self.get_free_pos()
                    if new_pos:
                        self.foods[new_pos] = f_type
                        color = C_F_SHARED if f_type in ["shared", "p1_exclusive"] else C_F_P2
                        draw(new_pos[0], new_pos[1], "██", color)

                if ate_food:
                    s.score += 10
                    if not self.star and random.random() < 0.15:
                        self.star = self.get_free_pos()
                        if self.star: draw(self.star[0], self.star[1], "★★", C_STAR)
                else:
                    tail = s.body.pop()
                    if self.mode == "survivor" and tail in self.obstacles: draw(tail[0], tail[1], "██", C_OBS)
                    else: draw(tail[0], tail[1], "  ")

                draw(nh[0], nh[1], "██", s.get_render_color(now))

            self.draw_scoreboard()
            self.delay = max(self.min_delay, self.delay - 0.0002)
            time.sleep(self.delay)

        # --- GESTIÓN DEL GAME OVER ---
        for s in self.snakes:
            if s.is_dead:
                for b in s.body: draw(b[0], b[1], "▒▒", C_DEAD)
        
        time.sleep(1.5) 
        
        winner_msg = ""
        if self.mode == "single":
            winner_msg = " GAME OVER "
            if self.snakes[0].score > self.high_score:
                self.high_score = self.snakes[0].score
                save_high_score(self.high_score)
        else:
            if self.snakes[0].is_dead and self.snakes[1].is_dead: winner_msg = " ¡EMPATE MÚTUO! "
            elif self.snakes[0].is_dead: 
                winner_msg = " ¡JUGADOR 2 GANA LA RONDA! "
                self.wins_p2 += 1
            elif self.snakes[1].is_dead: 
                winner_msg = " ¡JUGADOR 1 GANA LA RONDA! "
                self.wins_p1 += 1
        
        self.draw_scoreboard()
        draw(WIDTH//2 - len(winner_msg)//2, HEIGHT//2, f"{winner_msg}", "\033[1;37;41m")
        msg2 = " [ENTER] Revancha | [ESC] Menú "
        draw(WIDTH//2 - len(msg2)//2, HEIGHT//2 + 2, msg2, C_TEXT)
        
        clear_keyboard()
        while True:
            if msvcrt.kbhit():
                k = msvcrt.getch()
                if k == b'\r': return True  
                if k == b'\x1b': return False 
            time.sleep(0.05)

# --- MENÚS ---
def show_menu(high_score):
    print("\033[2J", end="") 
    cx, cy = WIDTH // 2, HEIGHT // 2
    draw(cx - 9, cy - 5, "╔════════════════════════════════╗", C_P1)
    draw(cx - 9, cy - 4, "║    S N A K E   A R C A D E     ║", C_P1)
    draw(cx - 9, cy - 3, "╚════════════════════════════════╝", C_P1)
    
    draw(cx - 7, cy,     "[ 1 ] Un Jugador")
    draw(cx - 7, cy + 1, "[ 2 ] Multi: Clásico (Muros letales)")
    draw(cx - 7, cy + 2, "[ 3 ] Multi: Survivor (Portales)")
    draw(cx - 7, cy + 4, "[ESC] Salir")

    draw(cx - 9, cy + 8, f" ★ RÉCORD UN JUGADOR: {high_score:04d} ★ ", C_STAR)

    clear_keyboard()
    while True:
        if msvcrt.kbhit():
            k = msvcrt.getch()
            if k == b'1': return "single"
            if k == b'2': return "multi"
            if k == b'3': return "survivor"
            if k == b'\x1b': return "exit"
        time.sleep(0.05)

def show_versus_screen(mode):
    print("\033[2J", end="") 
    cx, cy = WIDTH // 2, HEIGHT // 2
    draw(cx - 6, cy - 7, " P R E P A R A C I Ó N ", "\033[1;30;47m")
    
    draw(cx - 15, cy - 3, "JUGADOR 1 (VERDE)", C_P1)
    draw(cx - 15, cy - 2, "Controles: W A S D")
    if mode == "survivor": draw(cx - 15, cy - 1, "Dieta: Come ROJO ", C_F_SHARED)
    else: draw(cx - 15, cy - 1, "Dieta: Come TODO ", C_TEXT)

    draw(cx - 1, cy - 2, " VS ", "\033[1;37;41m")

    draw(cx + 6, cy - 3, "JUGADOR 2 (CYAN)", C_P2)
    draw(cx + 6, cy - 2, "Controles: Flechas")
    if mode == "survivor": draw(cx + 6, cy - 1, "Dieta: Come AMARILLO ", C_F_P2)
    else: draw(cx + 6, cy - 1, "Dieta: Come TODO ", C_TEXT)

    if mode == "survivor":
        draw(cx - 17, cy + 2, "¡CUIDADO! Comer el color del rival es MUERTE INSTANTÁNEA.", "\033[1;31m")
        draw(cx - 18, cy + 3, "Los bordes son PORTALES. Los muros grises te MATAN.", C_TEXT)
    else:
        draw(cx - 18, cy + 2, "Los bordes son MUROS LETALES. ¡Evita chocar!", C_TEXT)

    draw(cx - 18, cy + 5, "★ ESTRELLA DORADA: +50 pts y Atraviesas muros por 5 segs ★", C_STAR)
    draw(cx - 12, cy + 7, "[ PRESIONA ENTER PARA EMPEZAR LA MASACRE ]", C_TEXT)
    
    clear_keyboard()
    while True:
        if msvcrt.kbhit():
            k = msvcrt.getch()
            if k == b'\r': return True
            if k == b'\x1b': return False
        time.sleep(0.05)

# --- PUNTO DE ENTRADA PRINCIPAL ---
def main():
    print(HIDE_CURSOR, end="")
    high_score = load_high_score()
    
    try:
        while True:
            mode = show_menu(high_score)
            if mode == "exit": break
            
            if mode != "single" and not show_versus_screen(mode):
                continue 
                
            engine = GameEngine(mode, high_score)
            while engine.run_round(): 
                pass
            
            high_score = engine.high_score 
            
    except Exception: 
        pass 
    finally:
        print(SHOW_CURSOR, end="")
        print("\033[2J", end="")
        move_cursor(0, 0)
        print("¡Gracias por jugar Arcade Snake!\n")

if __name__ == "__main__":
    main()