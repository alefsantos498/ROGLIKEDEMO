import math
# Biblioteca padrão
import random
# Dependências do pygame/pgzero
import time  # Para temporização sem depender do pygame
from pygame import Rect  # Permitido conforme requisitos  # type: ignore
from typing import Any

# Actor para sprites (fornecido pelo PgZero)
try:
    from pgzero.actor import Actor  # type: ignore
except ImportError:  # fallback caso pgzero não esteja disponível em análise estática
    Actor = None  # type: ignore

# Variáveis fornecidas pelo pgzrun (tipagem apenas para satisfazer o linter)
screen: Any  # type: ignore
keyboard: Any  # type: ignore
sounds: Any  # type: ignore
music: Any  # type: ignore

# As variáveis 'screen', 'keyboard', 'sounds' e 'music' são fornecidas automaticamente pelo pgzrun em tempo de execução.

# Dimensões gerais do jogo (grid roguelike)
TILE_SIZE = 64
GRID_WIDTH = 10
GRID_HEIGHT = 8
WIDTH = TILE_SIZE * GRID_WIDTH
HEIGHT = TILE_SIZE * GRID_HEIGHT

# Estados globais do jogo
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_GAME_OVER = "game_over"
STATE_VICTORY = "victory"  # novo estado quando todas as moedas são coletadas

# Configurações de jogo
MAX_LIVES = 3  # vidas iniciais do herói
COINS_TARGET = 30  # moedas necessárias para vencer
HIT_COOLDOWN_MS = 1000  # intervalo mínimo entre danos (em ms)

# Níveis de dificuldade
DIFFICULTY_NAMES = ["Easy", "Medium", "Hard"]
difficulty_level = 0  # índice em DIFFICULTY_NAMES

state = STATE_MENU

# Configurações de áudio
sound_enabled = True

# ---- Funções utilitárias de áudio ---- #


def play_sound(name: str):
    """Reproduz um efeito sonoro se houver arquivo disponível e áudio ligado."""
    if not sound_enabled:
        return
    try:
        snd = getattr(sounds, name)
        # Evita sobrepor o mesmo efeito se ele já está em execução
        if snd.get_num_channels() == 0:
            snd.play()
    except Exception:
        pass  # Arquivo ausente ou erro


def start_music():
    """Liga/desliga a música de fundo somente quando o jogo está em execução."""
    try:
        if sound_enabled and state == STATE_PLAYING:
            music.play("bgm")
        else:
            music.stop()
    except Exception:
        pass


# ----------------- Utilitários de tempo -----------------

def get_ticks() -> int:
    """Retorna o tempo atual em milissegundos (substitui pygame.time.get_ticks)."""
    return int(time.time() * 1000)


class Button:
    """Botão simples para o menu principal."""

    def __init__(self, text, center):
        self.text = text
        self.width = 220
        self.height = 60
        self.rect = Rect(0, 0, self.width, self.height)
        self.rect.center = center

    def draw(self):
        screen.draw.filled_rect(self.rect, "darkslateblue")
        screen.draw.rect(self.rect, "white")
        screen.draw.text(
            self.text,
            center=self.rect.center,
            fontsize=32,
            color="white",
        )

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)


class Character:
    """Personagem base com animação simples de sprites (via cores)."""

    def __init__(self, grid_x, grid_y, idle_frames, walk_frames):
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.x = grid_x * TILE_SIZE
        self.y = grid_y * TILE_SIZE
        self.dest_x = self.x
        self.dest_y = self.y
        self.speed = 4  # pixels por frame
        self.idle_frames = idle_frames
        self.walk_frames = walk_frames
        self.current_frames = idle_frames
        self.frame_index = 0
        self.frame_counter = 0

        # Tenta carregar sprites como Actor
        self.use_actor = False
        self.actor = None
        if Actor is not None and isinstance(idle_frames[0], str):
            try:
                self.actor = Actor(idle_frames[0])
                self.actor.pos = (
                    self.x + TILE_SIZE / 2,
                    self.y + TILE_SIZE / 2,
                )
                self.use_actor = True
            except Exception:
                # Imagem não encontrada, permanece fallback de cores
                self.use_actor = False

        # Se sprites não foram carregados, converte frames para cores válidas
        if not self.use_actor:
            if isinstance(idle_frames[0], str) and "hero" in idle_frames[0]:
                self.idle_frames = ["blue", "royalblue"]
                self.walk_frames = ["dodgerblue", "lightskyblue"]
            else:
                self.idle_frames = ["red", "firebrick"]
                self.walk_frames = ["orangered", "salmon"]
            self.current_frames = self.idle_frames

    @property
    def moving(self):
        return (self.x, self.y) != (self.dest_x, self.dest_y)

    def update_animation(self):
        self.frame_counter += 1
        if self.frame_counter >= 10:  # troca de quadro a cada 10 frames
            self.frame_counter = 0
            self.frame_index = (self.frame_index + 1) % len(self.current_frames)

    def update_position(self):
        if not self.moving:
            self.current_frames = self.idle_frames
            return

        self.current_frames = self.walk_frames
        if self.x < self.dest_x:
            self.x += self.speed
        if self.x > self.dest_x:
            self.x -= self.speed
        if self.y < self.dest_y:
            self.y += self.speed
        if self.y > self.dest_y:
            self.y -= self.speed

        # Corrige pequenas diferenças
        if abs(self.x - self.dest_x) < self.speed:
            self.x = self.dest_x
        if abs(self.y - self.dest_y) < self.speed:
            self.y = self.dest_y

    def draw(self):
        if self.use_actor and self.actor is not None:
            self.actor.image = self.current_frames[self.frame_index]
            self.actor.pos = (
                self.x + TILE_SIZE / 2,
                self.y + TILE_SIZE / 2,
            )
            self.actor.draw()
        else:
            color = self.current_frames[self.frame_index]
            rect = Rect(self.x + 8, self.y + 8, TILE_SIZE - 16, TILE_SIZE - 16)
            screen.draw.filled_rect(rect, color)
            screen.draw.rect(rect, "white")

    def update(self):
        self.update_position()
        self.update_animation()


class Hero(Character):
    """Herói controlado pelo jogador."""

    def __init__(self, grid_x, grid_y, idle_frames, walk_frames):
        super().__init__(grid_x, grid_y, idle_frames, walk_frames)
        # Controle de som de passo (cool-down em milissegundos)
        self.last_step_time = 0  # último instante em ms
        self.step_cooldown = 250  # espera mínima de 0,25 s entre passos

    def handle_input(self):
        if self.moving:
            return

        dx = dy = 0
        if keyboard.left:
            dx = -1
        elif keyboard.right:
            dx = 1
        elif keyboard.up:
            dy = -1
        elif keyboard.down:
            dy = 1

        new_x = self.grid_x + dx
        new_y = self.grid_y + dy

        # Limites do mapa
        if 0 <= new_x < GRID_WIDTH and 0 <= new_y < GRID_HEIGHT:
            self.grid_x = new_x
            self.grid_y = new_y
            self.dest_x = self.grid_x * TILE_SIZE
            self.dest_y = self.grid_y * TILE_SIZE
            # Reproduz som de passo somente se passou o intervalo definido
            current_time = get_ticks()
            if (current_time - self.last_step_time) >= self.step_cooldown:
                play_sound("step")
                self.last_step_time = current_time


class Enemy(Character):
    """Inimigo que patrulha um território definido."""

    def __init__(self, grid_x, grid_y, idle_frames, walk_frames, territory):
        super().__init__(grid_x, grid_y, idle_frames, walk_frames)
        self.territory = territory  # Rect em coordenadas de grid
        self.move_timer = 0

    def choose_destination(self):
        options = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        random.shuffle(options)
        for dx, dy in options:
            tx = self.grid_x + dx
            ty = self.grid_y + dy
            if (
                self.territory.left <= tx <= self.territory.right
                and self.territory.top <= ty <= self.territory.bottom
            ):
                self.grid_x = tx
                self.grid_y = ty
                self.dest_x = self.grid_x * TILE_SIZE
                self.dest_y = self.grid_y * TILE_SIZE
                break

    def update(self):
        super().update()
        if not self.moving:
            self.move_timer += 1
            if self.move_timer > 30:  # espera meio segundo (~60fps)
                self.move_timer = 0
                self.choose_destination()


# Frames de animação (nomes de arquivos PNG colocados em images/)
# Se as imagens não forem encontradas, o jogo usará rects coloridos como fallback.
HERO_IDLE = ["hero_idle1", "hero_idle2"]
HERO_WALK = ["hero_walk1", "hero_walk2"]
ENEMY_IDLE = ["enemy_idle1", "enemy_idle2"]
ENEMY_WALK = ["enemy_walk1", "enemy_walk2"]

# Instâncias de jogo (criadas ao iniciar)
hero = None
enemies = []
coins = []  # lista de tuplas (x, y) em coordenadas de grid
lives = MAX_LIVES
score = 0
last_hit_time = 0  # instante em ms do último dano recebido

_BTN_CENTER_Y = HEIGHT // 2 - 30  # posição central inicial dos botões
_BTN_SPACING = 70  # espaço vertical entre botões

buttons = [
    Button("Start Game", (WIDTH // 2, _BTN_CENTER_Y - _BTN_SPACING)),
    Button("Audio ON", (WIDTH // 2, _BTN_CENTER_Y)),
    Button(f"Difficulty: {DIFFICULTY_NAMES[difficulty_level]}", (WIDTH // 2, _BTN_CENTER_Y + _BTN_SPACING)),
    Button("Quit", (WIDTH // 2, _BTN_CENTER_Y + 2 * _BTN_SPACING)),
]


def init_game():
    global hero, enemies, state, coins, lives, score, difficulty_level

    # Reinicia vidas e pontuação
    lives = MAX_LIVES
    score = 0

    hero = Hero(5, 4, HERO_IDLE, HERO_WALK)

    enemies.clear()
    # Pré-define pontos de spawn e territórios para até 6 inimigos
    spawn_points = [
        (3, 3), (7, 3), (2, 6), (6, 6), (1, 1), (7, 5)
    ]
    territories = [
        Rect(2, 2, 3, 3),
        Rect(6, 1, 2, 4),
        Rect(1, 5, 3, 2),
        Rect(5, 5, 3, 2),
        Rect(0, 0, 4, 3),
        Rect(6, 4, 3, 3),
    ]

    # Número de inimigos baseado na dificuldade: 2, 4 ou 6
    n_enemies = 2 + difficulty_level * 2
    for i in range(n_enemies):
        gx, gy = spawn_points[i]
        territory = territories[i]
        enemies.append(Enemy(gx, gy, ENEMY_IDLE, ENEMY_WALK, territory))

    # Gera moedas aleatórias (30 posições únicas que não colidem com o herói nem inimigos)
    coins = []
    attempts = 0
    while len(coins) < COINS_TARGET and attempts < 500:
        attempts += 1
        gx = random.randint(0, GRID_WIDTH - 1)
        gy = random.randint(0, GRID_HEIGHT - 1)
        # Evita colocar moeda em cima de herói ou inimigos
        if (gx, gy) == (hero.grid_x, hero.grid_y):
            continue
        if any((e.grid_x, e.grid_y) == (gx, gy) for e in enemies):
            continue
        if (gx, gy) in coins:
            continue
        coins.append((gx, gy))

    state = STATE_PLAYING

    # Música de fundo
    start_music()


def draw_menu():
    screen.clear()
    screen.draw.text(
        "Roguelike Demo", center=(WIDTH // 2, HEIGHT // 2 - 160), fontsize=64, color="white"
    )
    # Crédito de autoria
    screen.draw.text(
        "Autor: Alef Santos Viana", center=(WIDTH // 2, HEIGHT - 25), fontsize=24, color="lightgray"
    )
    for btn in buttons:
        btn.draw()

BACKGROUND = 'village_bg'   # nome do arquivo sem .png

def draw_game():
    screen.clear()
    screen.blit(BACKGROUND, (0, 0))   # desenha o fundo

    # Desenha grid (opcional para visualização)
    for x in range(GRID_WIDTH):
        for y in range(GRID_HEIGHT):
            rect = Rect(x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE)
            screen.draw.rect(rect, "dimgray")

    # Desenha moedas
    for gx, gy in coins:
        cx = gx * TILE_SIZE + TILE_SIZE // 2
        cy = gy * TILE_SIZE + TILE_SIZE // 2
        # Desenha moeda (círculo cheio + contorno)
        screen.draw.filled_circle((cx, cy), 10, (255, 215, 0))  # ouro
        screen.draw.circle((cx, cy), 10, (255, 255, 255))  # contorno branco

    # Entidades
    if hero is None:
        return
    hero.draw()
    for enemy in enemies:
        enemy.draw()

    # HUD: vidas e pontuação
    # Desenha corações
    HEART_SIZE = 24
    for i in range(lives):
        x = 10 + i * (HEART_SIZE + 6)
        y = 10
        # Dois círculos superiores
        radius = HEART_SIZE // 3
        screen.draw.filled_circle((x + radius, y + radius), radius, (220, 0, 0))
        screen.draw.filled_circle((x + 2 * radius, y + radius), radius, (220, 0, 0))
        # Parte inferior (polígono) para completar o coração
        heart_poly = [
            (x, y + radius),
            (x + 3 * radius, y + radius),
            (x + radius + radius // 2, y + 2 * radius + radius // 2),
        ]
        screen.draw.filled_polygon(heart_poly, (220, 0, 0))
    screen.draw.text(f"Moedas: {score}/{COINS_TARGET}", topleft=(10, 50), fontsize=32, color="yellow")


def draw_game_over():
    screen.clear()
    screen.draw.text(
        "Game Over!", center=(WIDTH // 2, HEIGHT // 2), fontsize=72, color="red"
    )
    screen.draw.text(
        "Clique para voltar ao menu", center=(WIDTH // 2, HEIGHT // 2 + 90), fontsize=36, color="white"
    )


def draw_victory():
    screen.clear()
    screen.draw.text(
        "Você venceu!", center=(WIDTH // 2, HEIGHT // 2), fontsize=72, color="lawngreen"
    )
    screen.draw.text(
        "Clique para voltar ao menu", center=(WIDTH // 2, HEIGHT // 2 + 90), fontsize=36, color="white"
    )


def draw():
    if state == STATE_MENU:
        draw_menu()
    elif state == STATE_PLAYING:
        draw_game()
    elif state == STATE_GAME_OVER:
        draw_game_over()
    elif state == STATE_VICTORY:
        draw_victory()


def update():
    global score, state, lives, last_hit_time
    if state == STATE_PLAYING:
        if hero is None:
            return
        hero.handle_input()
        hero.update()
        # Verifica coleta de moedas
        for coin in coins[:]:
            if coin == (hero.grid_x, hero.grid_y):
                coins.remove(coin)
                score += 1
                play_sound("coin")
                break
        # Verifica vitória
        if score >= COINS_TARGET:
            play_sound("victory")
            state = STATE_VICTORY
            music.stop()
            return
        # Atualiza inimigos e verifica colisão
        for enemy in enemies:
            enemy.update()
            if Rect(enemy.x, enemy.y, TILE_SIZE, TILE_SIZE).colliderect(
                Rect(hero.x, hero.y, TILE_SIZE, TILE_SIZE)
            ):
                current_time = get_ticks()
                if (current_time - last_hit_time) >= HIT_COOLDOWN_MS:
                    last_hit_time = current_time
                    lives -= 1
                    play_sound("hit")
                    if lives <= 0:
                        game_over()
                    else:
                        # Reinicia posição do herói no centro do mapa
                        hero.grid_x, hero.grid_y = 5, 4
                        hero.dest_x = hero.grid_x * TILE_SIZE
                        hero.dest_y = hero.grid_y * TILE_SIZE
                break


def game_over():
    global state
    state = STATE_GAME_OVER
    play_sound("fail")
    music.stop()


def on_mouse_down(pos):
    global state, sound_enabled

    if state == STATE_MENU:
        if buttons[0].is_clicked(pos):
            play_sound("click")
            init_game()
        elif buttons[1].is_clicked(pos):
            play_sound("click")
            sound_enabled = not sound_enabled
            buttons[1].text = "Audio ON" if sound_enabled else "Audio OFF"
            start_music()
        elif buttons[2].is_clicked(pos):
            global difficulty_level
            # Cicla dificuldade
            play_sound("click")
            difficulty_level = (difficulty_level + 1) % len(DIFFICULTY_NAMES)
            buttons[2].text = f"Difficulty: {DIFFICULTY_NAMES[difficulty_level]}"
        elif buttons[3].is_clicked(pos):
            play_sound("click")
            quit()

    elif state in (STATE_GAME_OVER, STATE_VICTORY):
        # Qualquer clique volta ao menu
        state = STATE_MENU
        play_sound("click")


# Inicia Pgzrun
autoreload = False  # ajuda a prevenir falhas em alguns ambientes

# Este import é necessário apenas no final
import pgzrun  # type: ignore  # noqa: E402, I001
pgzrun.go()

# Removido bloco duplicado de utilitários de áudio (já definido no topo) 