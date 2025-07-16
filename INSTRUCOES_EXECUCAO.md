# Instruções de Execução

1. **Pré-requisitos**
   * Python 3.8+ instalado (recomenda-se 64 bits).
   * A internet disponível para baixar as dependências.

2. **Instalação das dependências**
   ```bat
   install_and_run.bat
   ````
   O script fará `pip install -r requirements.txt` automaticamente.

3. **Execução manual**
   ```bash
   # dentro da pasta do projeto
   pip install -r requirements.txt
   pgzrun gamepy/game.py
   ```

4. **Controles**
   * Setas do teclado movimentam o herói.
   * Clique para navegar pelos botões do menu.

5. **Estrutura de pastas**
   * `gamepy/` – código-fonte do jogo.
   * `images/` – sprites PNG.
   * `sounds/` – efeitos sonoros.
   * `music/` – trilhas (.ogg) e arquivos `*_loop.txt` para loop.

