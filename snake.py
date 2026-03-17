import os
import sys
import time
import random
import msvcrt

# --- CONFIGURACIÓN Y CONSTANTES ---
os.system("") # Habilita ANSI en Windows

WIDTH = 70  
HEIGHT = 35 

# Códigos ANSI (Colores)
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
RESET = "\033[0m"
C_P1 = "\033[92m"       # Verde
C_P2 = "\033[96m"       # Cyan
C_FEVER = "\033[95m"    # Magenta Brillante (Modo Fiebre)
C_DEAD = "\033[1;31m"   # Rojo Sangre (Muerte)
C_F_P1 = "\033[91m"     # Rojo (Comida P1)
C_F_P2 = "\033[93m"     # Amarillo (Comida P2)
C_STAR = "\033[1;33m"   # Estrella Dorada
C_BORDER = "\033[38;5;239m" 
C_OBS = "\033[37m"      # Blanco/Gris (Muros)
C_TEXT = "\033[1;37m"   

SCORE_FILE = "snake_score.txt"

def load_high_score():
    if os.path.exists(SCORE_FILE):
        with open(SCORE_FILE, "r") as f:
            try: return int(f.read())
            except: return 0
    return 0

def save_high_score(score):
    with open(SCORE_FILE, "w") as f:
        f.write(str(score))

def move_cursor(x, y):
    return f"\033[{y+1};{(x*2)+1}H"

def draw(x, y, text, color=""):
    print(f"{move_cursor(x, y)}{color}{text}{RESET}", end="", flush=True)

def draw_borders(mode):
    print("\033[2J", end="") 
    # El modo survivor usa portales (▒▒), los demás muros sólidos (██)
    char = "▒▒" if mode == "survivor" else "██"
    for x in range(WIDTH + 2):
        draw(x, 0, char, C_BORDER)
        draw(x, HEIGHT + 1, char, C_BORDER)
    for y in range(HEIGHT + 2):
        draw(0, y, char, C_BORDER)
        draw(WIDTH + 1, y, char, C_BORDER)

def draw_scoreboard(mode, score1, score2=0, wins1=0, wins2=0):
    if mode == "single":
        draw(2, 0, f" PUNTOS: {score1:03d} ", C_P1)
    else:
        draw(2, 0, f" [V: {wins1}] P1: {score1:03d} ", C_P1)
        draw(WIDTH - 13, 0, f" P2: {score2:03d} [V: {wins2}] ", C_P2)
        if mode == "survivor":
            draw(WIDTH//2 - 5, 0, " SURVIVOR ", "\033[1;37;41m")

def clear_keyboard():
    while msvcrt.kbhit(): msvcrt.getch()

def wait_for_enter_or_esc():
    clear_keyboard()
    while True:
        if msvcrt.kbhit():
            key = msvcrt.getch()
            if key == b'\r': return "enter"
            if key == b'\x1b': return "esc"
        time.sleep(0.05)

# --- GENERADORES DE MAPA ---
def get_random_pos(occupied_spaces):
    while True:
        fx = random.randint(1, WIDTH)
        fy = random.randint(1, HEIGHT)
        if (fx, fy) not in occupied_spaces:
            return (fx, fy)

def generate_complex_obstacles(count, occupied):
    obs = set()
    for _ in range(count):
        tx = random.randint(4, WIDTH - 6)
        ty = random.randint(4, HEIGHT - 6)
        shape_type = random.choice(["HORIZONTAL", "VERTICAL", "L_SHAPE", "SQUARE"])
        points = []
        
        if shape_type == "HORIZONTAL": points = [(tx+i, ty) for i in range(5)]
        elif shape_type == "VERTICAL": points = [(tx, ty+i) for i in range(4)]
        elif shape_type == "L_SHAPE": points = [(tx, ty+i) for i in range(4)] + [(tx+i, ty+3) for i in range(1, 4)]
        elif shape_type == "SQUARE": points = [(tx,ty), (tx+1,ty), (tx,ty+1), (tx+1,ty+1)]

        valid = True
        for p in points:
            if p in occupied or p in obs:
                valid = False
                break
        if valid:
            for p in points: obs.add(p)
    return list(obs)

# --- PANTALLAS ---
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
            key = msvcrt.getch()
            if key == b'1': return "single"
            if key == b'2': return "multi"
            if key == b'3': return "survivor"
            if key == b'\x1b': return "exit"
        time.sleep(0.05)

def show_versus_screen(mode):
    print("\033[2J", end="") 
    cx, cy = WIDTH // 2, HEIGHT // 2
    
    draw(cx - 6, cy - 7, " P R E P A R A C I Ó N ", "\033[1;30;47m")
    
    draw(cx - 15, cy - 3, "JUGADOR 1 (VERDE)", C_P1)
    draw(cx - 15, cy - 2, "Controles: W A S D")
    if mode == "survivor": draw(cx - 15, cy - 1, "Dieta: Come ROJO ", C_F_P1)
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
    
    if wait_for_enter_or_esc() == "esc": return False
    return True

# --- MOTOR DE JUEGO PRINCIPAL ---
def play_tournament(mode, high_score):
    wins1, wins2 = 0, 0
    # BUG FIX 1: Saltar sala versus si es de 1 jugador, pero sin salir del juego.
    if mode != "single":
        if not show_versus_screen(mode): return high_score
    
    while True: # Bucle de Rondas
        draw_borders(mode)
        
        snake1 = [(WIDTH//4, HEIGHT//2), (WIDTH//4 - 1, HEIGHT//2), (WIDTH//4 - 2, HEIGHT//2)]
        dx1, dy1 = 1, 0 
        score1 = 0
        p1_dead = False
        fever_end1 = 0

        snake2 = []
        dx2, dy2 = -1, 0
        score2 = 0
        p2_dead = False
        fever_end2 = 0

        if mode in ["multi", "survivor"]:
            snake2 = [(WIDTH - WIDTH//4, HEIGHT//2), (WIDTH - WIDTH//4 + 1, HEIGHT//2), (WIDTH - WIDTH//4 + 2, HEIGHT//2)]

        obstacles = []
        if mode == "survivor":
            obstacles = generate_complex_obstacles(8, snake1 + snake2) 
            for obs in obstacles: draw(obs[0], obs[1], "██", C_OBS)

        f_shared, f_p1, f_p2 = [], [], []
        star = None

        if mode in ["single", "multi"]:
            for _ in range(6): f_shared.append(get_random_pos(snake1 + snake2 + obstacles + f_shared))
            for f in f_shared: draw(f[0], f[1], "██", C_F_P1)
        elif mode == "survivor":
            for _ in range(5):
                f_p1.append(get_random_pos(snake1 + snake2 + obstacles + f_p1 + f_p2))
                f_p2.append(get_random_pos(snake1 + snake2 + obstacles + f_p1 + f_p2))
            for f in f_p1: draw(f[0], f[1], "██", C_F_P1) 
            for f in f_p2: draw(f[0], f[1], "██", C_F_P2) 

        draw_scoreboard(mode, score1, score2, wins1, wins2)

        delay = 0.08 
        min_delay = 0.035
        playing = True
        winner_msg = ""
        clear_keyboard()

        # BUCLE FOTOGRAMA A FOTOGRAMA
        while playing:
            t_now = time.time()
            while msvcrt.kbhit():
                key = msvcrt.getch()
                if key == b'\xe0': 
                    key = msvcrt.getch()
                    if mode in ["multi", "survivor"]:
                        if key == b'H' and dy2 != 1:    dx2, dy2 = 0, -1
                        elif key == b'P' and dy2 != -1: dx2, dy2 = 0, 1
                        elif key == b'K' and dx2 != 1:  dx2, dy2 = -1, 0
                        elif key == b'M' and dx2 != -1: dx2, dy2 = 1, 0
                else:
                    key = key.lower()
                    if key == b'w' and dy1 != 1:    dx1, dy1 = 0, -1
                    elif key == b's' and dy1 != -1: dx1, dy1 = 0, 1
                    elif key == b'a' and dx1 != 1:  dx1, dy1 = -1, 0
                    elif key == b'd' and dx1 != -1: dx1, dy1 = 1, 0

            nh1 = (snake1[0][0] + dx1, snake1[0][1] + dy1)
            nh2 = (snake2[0][0] + dx2, snake2[0][1] + dy2) if mode in ["multi", "survivor"] else None

            # --- BUG FIX 2: PORTALES SOLO PARA SURVIVOR ---
            if mode == "survivor":
                if nh1[0] <= 0: nh1 = (WIDTH, nh1[1])
                elif nh1[0] > WIDTH: nh1 = (1, nh1[1])
                if nh1[1] <= 0: nh1 = (nh1[0], HEIGHT)
                elif nh1[1] > HEIGHT: nh1 = (nh1[0], 1)

                if nh2:
                    if nh2[0] <= 0: nh2 = (WIDTH, nh2[1])
                    elif nh2[0] > WIDTH: nh2 = (1, nh2[1])
                    if nh2[1] <= 0: nh2 = (nh2[0], HEIGHT)
                    elif nh2[1] > HEIGHT: nh2 = (nh2[0], 1)
            else:
                # Modos 1 y 2: Choque con la pared mata
                if nh1[0] <= 0 or nh1[0] > WIDTH or nh1[1] <= 0 or nh1[1] > HEIGHT: p1_dead = True
                if nh2 and (nh2[0] <= 0 or nh2[0] > WIDTH or nh2[1] <= 0 or nh2[1] > HEIGHT): p2_dead = True

            # --- COLISIONES ---
            if nh1 in snake1 or nh1 in snake2: p1_dead = True
            if nh1 in obstacles and t_now > fever_end1: p1_dead = True # Ignora muros si hay fiebre
            if mode == "survivor" and nh1 in f_p2: p1_dead = True # Veneno

            if mode in ["multi", "survivor"]:
                if nh2 in snake2 or nh2 in snake1: p2_dead = True
                if nh2 in obstacles and t_now > fever_end2: p2_dead = True
                if mode == "survivor" and nh2 in f_p1: p2_dead = True 
                if nh1 == nh2: p1_dead = p2_dead = True 

            # --- IDEA 2: ANIMACIÓN DE MUERTE DRAMÁTICA ---
            if p1_dead or p2_dead:
                if p1_dead:
                    for s in snake1: draw(s[0], s[1], "▒▒", C_DEAD)
                if p2_dead:
                    for s in snake2: draw(s[0], s[1], "▒▒", C_DEAD)
                time.sleep(1.5) # Pausa dramática para ver quién perdió
                
                playing = False
                if mode == "single": 
                    winner_msg = " GAME OVER "
                    if score1 > high_score:
                        high_score = score1
                        save_high_score(high_score)
                elif p1_dead and p2_dead: winner_msg = " ¡EMPATE MÚTUO! "
                elif p1_dead: 
                    winner_msg = " ¡JUGADOR 2 GANA LA RONDA! "
                    wins2 += 1
                elif p2_dead: 
                    winner_msg = " ¡JUGADOR 1 GANA LA RONDA! "
                    wins1 += 1
                draw_scoreboard(mode, score1, score2, wins1, wins2)
                continue

            # --- MOVIMIENTO, COMIDA Y ESTRELLAS (P1) ---
            snake1.insert(0, nh1)
            comio_p1 = False
            
            # Chequear si comió estrella
            if star and nh1 == star:
                score1 += 50
                fever_end1 = t_now + 5.0 # 5 Segundos de Inmunidad
                star = None
                comio_p1 = True

            if mode in ["single", "multi"] and nh1 in f_shared:
                f_shared.remove(nh1)
                new_f = get_random_pos(snake1 + snake2 + obstacles + f_shared + ([star] if star else []))
                f_shared.append(new_f)
                draw(new_f[0], new_f[1], "██", C_F_P1)
                comio_p1 = True
            elif mode == "survivor" and nh1 in f_p1:
                f_p1.remove(nh1)
                new_f = get_random_pos(snake1 + snake2 + obstacles + f_p1 + f_p2 + ([star] if star else []))
                f_p1.append(new_f)
                draw(new_f[0], new_f[1], "██", C_F_P1)
                comio_p1 = True

            if comio_p1:
                score1 += 10
                # Posibilidad de spawnear estrella
                if not star and random.random() < 0.15: 
                    star = get_random_pos(snake1 + snake2 + obstacles + f_shared + f_p1 + f_p2)
                    draw(star[0], star[1], "★★", C_STAR)
            else:
                tail = snake1.pop()
                # Si el modo fiebre está activo, podría estar atravesando un muro. ¡Debemos redibujar el muro si sale de él!
                if mode == "survivor" and tail in obstacles: draw(tail[0], tail[1], "██", C_OBS)
                else: draw(tail[0], tail[1], "  ")

            # --- MOVIMIENTO Y COMIDA (P2) ---
            if mode in ["multi", "survivor"]:
                snake2.insert(0, nh2)
                comio_p2 = False
                
                if star and nh2 == star:
                    score2 += 50
                    fever_end2 = t_now + 5.0
                    star = None
                    comio_p2 = True

                if mode == "multi" and nh2 in f_shared:
                    f_shared.remove(nh2)
                    new_f = get_random_pos(snake1 + snake2 + obstacles + f_shared + ([star] if star else []))
                    f_shared.append(new_f)
                    draw(new_f[0], new_f[1], "██", C_F_P1)
                    comio_p2 = True
                elif mode == "survivor" and nh2 in f_p2:
                    f_p2.remove(nh2)
                    new_f = get_random_pos(snake1 + snake2 + obstacles + f_p1 + f_p2 + ([star] if star else []))
                    f_p2.append(new_f)
                    draw(new_f[0], new_f[1], "██", C_F_P2)
                    comio_p2 = True

                if comio_p2:
                    score2 += 10
                    if not star and random.random() < 0.15: 
                        star = get_random_pos(snake1 + snake2 + obstacles + f_shared + f_p1 + f_p2)
                        draw(star[0], star[1], "★★", C_STAR)
                else:
                    tail = snake2.pop()
                    if mode == "survivor" and tail in obstacles: draw(tail[0], tail[1], "██", C_OBS)
                    else: draw(tail[0], tail[1], "  ")

            # --- RENDER DELTA CON ESTADOS DE FIEBRE ---
            c_render1 = C_FEVER if t_now < fever_end1 else C_P1
            draw(nh1[0], nh1[1], "██", c_render1)
            
            if mode in ["multi", "survivor"]:
                c_render2 = C_FEVER if t_now < fever_end2 else C_P2
                draw(nh2[0], nh2[1], "██", c_render2)
                
            draw_scoreboard(mode, score1, score2, wins1, wins2)

            delay = max(min_delay, delay - 0.0002) 
            time.sleep(delay)

        # --- PANTALLA FIN DE RONDA ---
        draw(WIDTH//2 - len(winner_msg)//2, HEIGHT//2, f"{winner_msg}", "\033[1;37;41m")
        msg2 = " [ENTER] para Revancha | [ESC] para Menú "
        draw(WIDTH//2 - len(msg2)//2, HEIGHT//2 + 2, msg2, C_TEXT)
        
        if wait_for_enter_or_esc() == "esc":
            return high_score

def main():
    print(HIDE_CURSOR, end="")
    high_score = load_high_score()
    try:
        while True:
            mode = show_menu(high_score)
            if mode == "exit": break
            high_score = play_tournament(mode, high_score) 
    except KeyboardInterrupt:
        pass 
    finally:
        print(SHOW_CURSOR, end="")
        print("\033[2J", end="")
        move_cursor(0, 0)
        print("¡Gracias por jugar Arcade Snake!\n")

if __name__ == "__main__":
    main()