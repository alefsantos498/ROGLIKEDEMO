import pytest
from unittest.mock import MagicMock, patch
from pygame import Rect

# Adiciona o diretório do jogo ao sys.path para importação
import sys
from os.path import abspath, dirname
sys.path.insert(0, abspath(dirname(__file__)))

# Importa o módulo do jogo
with patch('pgzrun.go', MagicMock()):
    from gamepy import game

# Configuração inicial do Pygame Zero (simulada)
WIDTH = game.WIDTH
HEIGHT = game.HEIGHT

@pytest.fixture
def mock_screen():
    """Fixture para simular o objeto screen do Pygame Zero."""
    screen = MagicMock()
    screen.draw = MagicMock()
    screen.draw.filled_circle = MagicMock()
    screen.draw.filled_polygon = MagicMock()
    screen.blit = MagicMock()
    return screen

def test_heart_drawing_logic(mock_screen):
    """Verifica se a lógica de desenho do coração usa um polígono."""
    # Configura o estado do jogo para o teste
    game.state = game.STATE_PLAYING
    game.lives = 3
    game.score = 0
    game.coins = []
    game.hero = game.Hero(5, 4, game.HERO_IDLE, game.HERO_WALK)
    game.enemies = []

    # Associa o mock ao screen do jogo
    game.screen = mock_screen

    # Executa a função de desenho
    game.draw_game()

    # Verifica se filled_polygon foi chamado para desenhar o coração
    assert mock_screen.draw.filled_polygon.call_count == game.lives
    # Verifica se os círculos superiores do coração também foram desenhados
    assert mock_screen.draw.filled_circle.call_count == game.lives * 2

@pytest.fixture
def mock_keyboard():
    """Fixture to mock the keyboard object."""
    keyboard = MagicMock()
    keyboard.left = False
    keyboard.right = False
    keyboard.up = False
    keyboard.down = False
    return keyboard
