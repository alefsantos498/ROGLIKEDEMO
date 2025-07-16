# GamePy – Mini Roguelike em Pygame Zero

Este projeto demonstra um pequeno roguelike em grade (10×8), com herói controlável, inimigos patrulhando e um menu simples.

## Como executar

```bash
pip install -r requirements.txt
pgzrun gamepy/game.py   # ou python main.py
```

Ou, no Windows, use `install_and_run.bat`.

## Estrutura

```
├── gamepy/
│   ├── game.py        # lógica principal do jogo
│   ├── images/        # sprites PNG
│   ├── sounds/        # efeitos OGG/WAV
│   └── music/         # trilhas OGG + arquivos *_loop.txt
├── requirements.txt   # dependências
└── README.md
```

## Mecânicas do jogo

* 3 vidas – colidir com um inimigo reduz 1 vida; perder todas leva ao **Game Over**.
* **Objetivo:** coletar 30 moedas espalhadas pelo mapa.
* **Níveis de dificuldade** (menu ➜ botão *Difficulty*):
  * Easy  –  2 inimigos
  * Medium – 4 inimigos
  * Hard  –  6 inimigos
* Botão *Audio ON/OFF* liga/desliga música e efeitos.
* Música de fundo em loop; efeitos para passo, moeda, dano, vitória e derrota.

## Controles

* Setas do teclado – mover o herói (uma célula por vez)
* Clique do mouse – interagir com botões do menu e telas de fim/vitória

## Licença

Código de exemplo livre para estudos.

## Autor

Alef Santos Viana

