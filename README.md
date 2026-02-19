# EpicSausage World Vault

Десктоп-приложение для Windows 11 (без npm), создано для команды **EpicSausage**, автор — **TDChtoto**.

## Что улучшено
- Кнопка **Удалить** теперь открывает выбор, что удалять:
  - текущую карточку,
  - текущий мир.
- Переработан дизайн всплывающего окна создания карточки.
- Кнопки окна (**свернуть / развернуть / закрыть**) встроены в дизайн верхней панели приложения.
- Древо связей:
  - drag узлов,
  - drag пустого пространства для панорамирования,
  - zoom колесом,
  - клик по узлу открывает карточку,
  - клик и drag не конфликтуют.
- Переработан UX вкладки «Карточки» и диалога мира.

## Важно про запуск в Windows
Чтобы не видеть отдельное окно/иконку консольного Python, запускайте:

```powershell
pythonw main.py
```

Или соберите `.exe` с `--windowed`.

## Сборка EXE
```powershell
python -m pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "EpicSausageWorldVault" main.py
```

## Структура
```text
main.py
app_data/
  world_vault_data.json
  images/
README.md
```
