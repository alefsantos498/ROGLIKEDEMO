@echo off
REM Instala dependências e executa o jogo
python -m pip install --upgrade pip
pip install -r requirements.txt
pgzrun gamepy\game.py
pause

