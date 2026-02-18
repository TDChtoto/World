import ctypes
import json
import math
import os
import shutil
import tkinter as tk
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk
from typing import Dict, List, Optional

APP_TITLE = "EpicSausage World Vault"
APP_SUBTITLE = "Создано TDChtoto для команды EpicSausage"
DATA_DIR = Path("app_data")
IMAGES_DIR = DATA_DIR / "images"
DATA_FILE = DATA_DIR / "world_vault_data.json"
SUPPORTED_RESOLUTIONS = ["1280x720", "1366x768", "1600x900", "1920x1080", "2560x1440"]
DEFAULT_WORLD_COLOR = "#2B3A55"
DEFAULT_CARD_COLOR = "#223049"


@dataclass
class World:
    id: str
    name: str
    description: str = ""
    image_path: str = ""
    color: str = DEFAULT_WORLD_COLOR


@dataclass
class Card:
    id: str
    world_id: str
    title: str
    content: str = ""
    tags: List[str] = field(default_factory=list)
    color: str = DEFAULT_CARD_COLOR


@dataclass
class Link:
    source_card_id: str
    target_card_id: str
    relation: str = "Связь"


class DataStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        self.worlds: Dict[str, World] = {}
        self.cards: Dict[str, Card] = {}
        self.links: List[Link] = []
        self.settings = {
            "theme": "Темная",
            "default_world": "",
            "window": "1920x1080",
            "resolution": "1920x1080",
            "is_maximized": False,
        }
        self.load()

    def load(self):
        if not self.file_path.exists():
            self.save()
            return
        with self.file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        self.worlds = {}
        for w in data.get("worlds", []):
            w.setdefault("color", DEFAULT_WORLD_COLOR)
            self.worlds[w["id"]] = World(**w)

        self.cards = {}
        for c in data.get("cards", []):
            c.setdefault("color", DEFAULT_CARD_COLOR)
            self.cards[c["id"]] = Card(**c)

        self.links = [Link(**l) for l in data.get("links", [])]
        self.settings.update(data.get("settings", {}))

    def save(self):
        payload = {
            "worlds": [asdict(w) for w in self.worlds.values()],
            "cards": [asdict(c) for c in self.cards.values()],
            "links": [asdict(l) for l in self.links],
            "settings": self.settings,
        }
        with self.file_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def next_id(self, prefix: str) -> str:
        i = 1
        while True:
            candidate = f"{prefix}_{i}"
            if candidate not in self.worlds and candidate not in self.cards:
                return candidate
            i += 1

    def persist_image(self, source_file: str) -> str:
        if not source_file:
            return ""
        src = Path(source_file)
        if not src.exists() or not src.is_file():
            return ""
        target_name = f"img_{abs(hash((src.name, src.stat().st_mtime_ns)))}{src.suffix.lower()}"
        target = IMAGES_DIR / target_name
        if not target.exists():
            shutil.copy2(src, target)
        return str(target.as_posix())

    def get_world_cards(self, world_id: str) -> List[Card]:
        return [c for c in self.cards.values() if c.world_id == world_id]

    def delete_world(self, world_id: str):
        card_ids = {c.id for c in self.get_world_cards(world_id)}
        for cid in card_ids:
            self.cards.pop(cid, None)
        self.links = [l for l in self.links if l.source_card_id not in card_ids and l.target_card_id not in card_ids]
        self.worlds.pop(world_id, None)


class WorldVaultApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.store = DataStore(DATA_FILE)
        self.current_world_id: Optional[str] = None
        self.current_card_id: Optional[str] = None
        self.world_card_frame_refs: List[tk.Widget] = []
        self._world_combo_map: Dict[str, str] = {}
        self._card_combo_map: Dict[str, str] = {}
        self._drag_start_x = 0
        self._drag_start_y = 0
        self.is_maximized = bool(self.store.settings.get("is_maximized", False))
        self.resizable_enabled = True

        self.root.overrideredirect(True)
        self.root.title(APP_TITLE)
        self.root.bind("<Map>", self._on_map)
        self.root.bind("<Escape>", lambda _: self.on_close())

        start_geometry = self.store.settings.get("window") or self.store.settings.get("resolution", "1920x1080")
        self.root.geometry(start_geometry)
        self.root.minsize(1280, 760)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._configure_style()
        self._build_layout()
        self.refresh_all_views()
        if self.is_maximized:
            self.toggle_maximize()

    def _configure_style(self):
        self.colors = {
            "bg": "#0f1116",
            "panel": "#171a21",
            "panel_alt": "#1d222c",
            "text": "#edf1f8",
            "text_soft": "#9da8bd",
            "accent": "#6f9bff",
            "danger": "#cb5c70",
            "border": "#2b3442",
            "titlebar": "#0b0d12",
            "titlebar_hover": "#1a2232",
            "titlebar_close": "#b94a5d",
            "input_bg": "#11151d",
        }
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=self.colors["panel"])
        style.configure("Sidebar.TFrame", background="#0f131a")
        style.configure("Content.TFrame", background=self.colors["bg"])
        style.configure("Card.TFrame", background=self.colors["panel_alt"])
        style.configure("TLabel", background=self.colors["panel"], foreground=self.colors["text"])
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), background=self.colors["bg"])
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), background=self.colors["bg"], foreground=self.colors["text_soft"])
        style.configure("Sidebar.TButton", font=("Segoe UI", 11), padding=12, background="#141926", foreground=self.colors["text"], bordercolor=self.colors["border"])
        style.map("Sidebar.TButton", background=[("active", "#202c43")])
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["accent"], foreground="white")
        style.map("Accent.TButton", background=[("active", "#5a88ea")])
        style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["danger"], foreground="white")

    def _build_layout(self):
        outer = tk.Frame(self.root, bg=self.colors["border"], highlightthickness=1, highlightbackground=self.colors["border"])
        outer.pack(fill="both", expand=True)

        self._build_custom_titlebar(outer)

        root_frame = ttk.Frame(outer, style="Content.TFrame")
        root_frame.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(root_frame, width=220, style="Sidebar.TFrame")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ttk.Label(self.sidebar, text="World Vault", font=("Segoe UI", 16, "bold"), background="#0f131a").pack(anchor="w", padx=18, pady=(18, 2))
        ttk.Label(self.sidebar, text="EpicSausage", font=("Segoe UI", 9), background="#0f131a", foreground=self.colors["text_soft"]).pack(anchor="w", padx=18, pady=(0, 18))

        self.page_buttons = {}
        for page in ("Хранилище", "Карточки", "Поиск", "Древо связей", "Настройки"):
            b = ttk.Button(self.sidebar, text=page, style="Sidebar.TButton", command=lambda n=page: self.show_page(n))
            b.pack(fill="x", padx=12, pady=5)
            self.page_buttons[page] = b

        self.main_area = ttk.Frame(root_frame, style="Content.TFrame")
        self.main_area.pack(side="left", fill="both", expand=True)

        header = ttk.Frame(self.main_area, style="Content.TFrame")
        header.pack(fill="x", padx=22, pady=(14, 10))
        ttk.Label(header, text="Хранилище миров", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text=APP_SUBTITLE, style="Subtitle.TLabel").pack(anchor="w")

        self.page_container = ttk.Frame(self.main_area, style="Content.TFrame")
        self.page_container.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(self.main_area, textvariable=self.status_var, style="Subtitle.TLabel").pack(anchor="w", padx=22, pady=(0, 10))

        self.pages: Dict[str, ttk.Frame] = {}
        self._build_storage_page()
        self._build_cards_page()
        self._build_search_page()
        self._build_graph_page()
        self._build_settings_page()
        self.show_page("Хранилище")

    def _build_custom_titlebar(self, parent: tk.Widget):
        bar = tk.Frame(parent, bg=self.colors["titlebar"], height=38)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        title = tk.Label(bar, text=APP_TITLE, bg=self.colors["titlebar"], fg=self.colors["text_soft"], font=("Segoe UI", 10, "bold"))
        title.pack(side="left", padx=12)

        buttons_frame = tk.Frame(bar, bg=self.colors["titlebar"])
        buttons_frame.pack(side="right")

        self.max_btn = self._titlebar_button(buttons_frame, "▢", self.toggle_maximize)
        self.min_btn = self._titlebar_button(buttons_frame, "—", self.minimize_window)
        close_btn = self._titlebar_button(buttons_frame, "✕", self.on_close, close=True)
        self.min_btn.pack(side="left")
        self.max_btn.pack(side="left")
        close_btn.pack(side="left")

        for widget in (bar, title):
            widget.bind("<ButtonPress-1>", self.start_move)
            widget.bind("<B1-Motion>", self.do_move)
            widget.bind("<Double-Button-1>", lambda _: self.toggle_maximize())

    def _titlebar_button(self, parent: tk.Widget, text: str, command, close: bool = False):
        bg = self.colors["titlebar"]
        hover = self.colors["titlebar_close"] if close else self.colors["titlebar_hover"]
        btn = tk.Label(parent, text=text, bg=bg, fg=self.colors["text"], width=5, height=2, font=("Segoe UI", 9))
        btn.bind("<Button-1>", lambda _: command())
        btn.bind("<Enter>", lambda _: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda _: btn.configure(bg=bg))
        return btn

    def _styled_entry(self, parent, textvariable=None):
        return tk.Entry(parent, textvariable=textvariable, bg=self.colors["input_bg"], fg=self.colors["text"],
                        insertbackground=self.colors["text"], relief="flat", highlightthickness=1,
                        highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"],
                        font=("Segoe UI", 10))

    def _on_map(self, _):
        self.root.overrideredirect(True)

    def start_move(self, event):
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root

    def do_move(self, event):
        if self.is_maximized:
            return
        x = self.root.winfo_x() + (event.x_root - self._drag_start_x)
        y = self.root.winfo_y() + (event.y_root - self._drag_start_y)
        self.root.geometry(f"+{x}+{y}")
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root

    def minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()

    def toggle_maximize(self):
        if not self.is_maximized:
            self.store.settings["window"] = self.root.geometry()
            screen_w = self.root.winfo_screenwidth()
            screen_h = self.root.winfo_screenheight()
            self.root.geometry(f"{screen_w}x{screen_h}+0+0")
            self.is_maximized = True
            self.max_btn.configure(text="❐")
        else:
            restore = self.store.settings.get("window", self.store.settings.get("resolution", "1920x1080"))
            self.root.geometry(restore)
            self.is_maximized = False
            self.max_btn.configure(text="▢")

    def show_page(self, page_name: str):
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[page_name].pack(fill="both", expand=True)

    def _build_storage_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Хранилище"] = frame

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill="x", pady=(0, 10))
        ttk.Button(toolbar, text="+ Новый мир", style="Accent.TButton", command=self.create_world).pack(side="left")
        ttk.Button(toolbar, text="Редактировать", command=self.edit_current_world).pack(side="left", padx=8)
        ttk.Button(toolbar, text="Удалить", style="Danger.TButton", command=self.remove_selected_world).pack(side="left")

        holder = ttk.Frame(frame)
        holder.pack(fill="both", expand=True)
        self.storage_canvas = tk.Canvas(holder, bg=self.colors["bg"], highlightthickness=0)
        self.storage_canvas.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(holder, orient="vertical", command=self.storage_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.storage_canvas.configure(yscrollcommand=scrollbar.set)

        self.storage_grid_frame = ttk.Frame(self.storage_canvas, style="Content.TFrame")
        self.storage_canvas.create_window((0, 0), window=self.storage_grid_frame, anchor="nw")
        self.storage_grid_frame.bind("<Configure>", lambda _: self.storage_canvas.configure(scrollregion=self.storage_canvas.bbox("all")))

    def _build_cards_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Карточки"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x")
        ttk.Label(top, text="Мир").pack(side="left")
        self.world_selector = ttk.Combobox(top, state="readonly", width=28)
        self.world_selector.pack(side="left", padx=8)
        self.world_selector.bind("<<ComboboxSelected>>", lambda _: self.on_world_selected())
        ttk.Button(top, text="+ Карточка", style="Accent.TButton", command=self.create_card).pack(side="left")
        ttk.Button(top, text="Цвет карточки", command=self.pick_card_color).pack(side="left", padx=8)
        ttk.Button(top, text="Удалить", style="Danger.TButton", command=self.delete_selected_card).pack(side="left", padx=8)

        search_wrap = ttk.Frame(frame)
        search_wrap.pack(fill="x", pady=(10, 10))
        ttk.Label(search_wrap, text="Поиск в мире").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = self._styled_entry(search_wrap, self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=8)
        search_entry.bind("<KeyRelease>", lambda _: self.refresh_cards_list())

        paned = ttk.Panedwindow(frame, orient="horizontal")
        paned.pack(fill="both", expand=True)

        left = ttk.Frame(paned)
        right = ttk.Frame(paned)
        paned.add(left, weight=2)
        paned.add(right, weight=3)

        self.cards_list = tk.Listbox(left, bg="#111722", fg=self.colors["text"], selectbackground=self.colors["accent"], font=("Segoe UI", 10), bd=0, highlightthickness=0)
        self.cards_list.pack(fill="both", expand=True)
        self.cards_list.bind("<<ListboxSelect>>", lambda _: self.load_selected_card_to_editor())

        ttk.Label(right, text="Заголовок").pack(anchor="w")
        self.card_title_var = tk.StringVar()
        self._styled_entry(right, self.card_title_var).pack(fill="x", pady=(2, 8))
        ttk.Label(right, text="Теги (через запятую)").pack(anchor="w")
        self.card_tags_var = tk.StringVar()
        self._styled_entry(right, self.card_tags_var).pack(fill="x", pady=(2, 8))
        ttk.Label(right, text="Текст карточки").pack(anchor="w")
        self.card_content_text = tk.Text(right, wrap="word", bg="#111722", fg=self.colors["text"], insertbackground=self.colors["text"], bd=0, highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"], padx=10, pady=10)
        self.card_content_text.pack(fill="both", expand=True, pady=(3, 8))
        ttk.Button(right, text="Сохранить", style="Accent.TButton", command=self.save_card_from_editor).pack(fill="x")

    def _build_search_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Поиск"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Глобальный поиск").pack(side="left")
        self.global_search_var = tk.StringVar()
        self._styled_entry(top, self.global_search_var).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(top, text="Найти", style="Accent.TButton", command=self.run_global_search).pack(side="left")

        filter_row = ttk.Frame(frame)
        filter_row.pack(fill="x", pady=(0, 10))
        ttk.Label(filter_row, text="Мир").pack(side="left")
        self.search_world_combo = ttk.Combobox(filter_row, state="readonly", width=30)
        self.search_world_combo.pack(side="left", padx=8)
        ttk.Label(filter_row, text="Тег").pack(side="left")
        self.search_tag_var = tk.StringVar()
        self._styled_entry(filter_row, self.search_tag_var).pack(side="left", padx=8)

        self.search_results = tk.Listbox(frame, bg="#111722", fg=self.colors["text"], selectbackground=self.colors["accent"], font=("Segoe UI", 10), bd=0, highlightthickness=0)
        self.search_results.pack(fill="both", expand=True)
        self.search_results.bind("<Double-Button-1>", lambda _: self.jump_to_selected_search_result())

    def _build_graph_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Древо связей"] = frame

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill="x", pady=(0, 8))
        self.source_selector = ttk.Combobox(toolbar, state="readonly", width=24)
        self.source_selector.pack(side="left", padx=(0, 8))
        self.target_selector = ttk.Combobox(toolbar, state="readonly", width=24)
        self.target_selector.pack(side="left", padx=(0, 8))
        self.relation_var = tk.StringVar(value="Связь")
        self._styled_entry(toolbar, self.relation_var).pack(side="left", padx=(0, 8))
        ttk.Button(toolbar, text="+ Связь", style="Accent.TButton", command=self.add_link).pack(side="left")
        ttk.Button(toolbar, text="Удалить последнюю", style="Danger.TButton", command=self.remove_last_link).pack(side="left", padx=8)

        self.graph_canvas = tk.Canvas(frame, bg="#0d1219", highlightthickness=1, highlightbackground=self.colors["border"])
        self.graph_canvas.pack(fill="both", expand=True)

    def _build_settings_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Настройки"] = frame
        card = ttk.Frame(frame, style="Card.TFrame")
        card.pack(fill="x", padx=6, pady=6)

        ttk.Label(card, text="Тема").grid(row=0, column=0, sticky="w", padx=12, pady=10)
        self.theme_var = tk.StringVar(value=self.store.settings.get("theme", "Темная"))
        ttk.Combobox(card, textvariable=self.theme_var, values=["Темная", "Светлая"], state="readonly").grid(row=0, column=1, sticky="ew", padx=12, pady=10)

        ttk.Label(card, text="Разрешение окна").grid(row=1, column=0, sticky="w", padx=12, pady=10)
        self.resolution_var = tk.StringVar(value=self.store.settings.get("resolution", "1920x1080"))
        ttk.Combobox(card, textvariable=self.resolution_var, values=SUPPORTED_RESOLUTIONS, state="readonly").grid(row=1, column=1, sticky="ew", padx=12, pady=10)

        ttk.Label(card, text="Мир по умолчанию").grid(row=2, column=0, sticky="w", padx=12, pady=10)
        self.default_world_var = tk.StringVar()
        self.default_world_combo = ttk.Combobox(card, textvariable=self.default_world_var, state="readonly")
        self.default_world_combo.grid(row=2, column=1, sticky="ew", padx=12, pady=10)

        ttk.Button(card, text="Сохранить настройки", style="Accent.TButton", command=self.save_settings).grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=12)
        card.columnconfigure(1, weight=1)

    def refresh_all_views(self):
        self.refresh_world_grid()
        self.refresh_world_selectors()
        self.refresh_cards_list()
        self.refresh_settings()
        self.draw_graph()
        self.run_global_search()

    def _world_dialog(self, title: str, world: Optional[World] = None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("620x440")
        dialog.configure(bg=self.colors["panel"])
        dialog.transient(self.root)
        dialog.grab_set()

        name_var = tk.StringVar(value=world.name if world else "")
        image_var = tk.StringVar(value=world.image_path if world else "")
        color_var = tk.StringVar(value=world.color if world else DEFAULT_WORLD_COLOR)

        ttk.Label(dialog, text="Название мира").pack(anchor="w", padx=16, pady=(16, 4))
        self._styled_entry(dialog, name_var).pack(fill="x", padx=16)
        ttk.Label(dialog, text="Описание").pack(anchor="w", padx=16, pady=(10, 4))
        description = tk.Text(dialog, height=8, bg="#111722", fg=self.colors["text"], insertbackground=self.colors["text"], bd=0, highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"], padx=10, pady=10)
        description.pack(fill="both", expand=True, padx=16)
        description.insert("1.0", world.description if world else "")

        img_row = ttk.Frame(dialog)
        img_row.pack(fill="x", padx=16, pady=10)
        self._styled_entry(img_row, image_var).pack(side="left", fill="x", expand=True)
        ttk.Button(img_row, text="Выбрать", command=lambda: self.select_image_file(image_var)).pack(side="left", padx=8)

        color_row = ttk.Frame(dialog)
        color_row.pack(fill="x", padx=16, pady=(0, 10))
        ttk.Label(color_row, text="Цвет мира").pack(side="left")
        color_preview = tk.Label(color_row, text=color_var.get(), bg=color_var.get(), fg="white", width=14)
        color_preview.pack(side="left", padx=8)

        def pick_world_color():
            chosen = colorchooser.askcolor(color_var.get(), title="Выберите цвет мира")[1]
            if chosen:
                color_var.set(chosen)
                color_preview.configure(text=chosen, bg=chosen)

        ttk.Button(color_row, text="Выбрать цвет", command=pick_world_color).pack(side="left")

        def submit():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Пусто", "Введите название мира")
                return
            world_id = world.id if world else self.store.next_id("world")
            saved_image = self.store.persist_image(image_var.get().strip()) if image_var.get().strip() else (world.image_path if world else "")
            self.store.worlds[world_id] = World(
                id=world_id,
                name=name,
                description=description.get("1.0", "end").strip(),
                image_path=saved_image,
                color=color_var.get() or DEFAULT_WORLD_COLOR,
            )
            self.current_world_id = world_id
            self.store.save()
            dialog.destroy()
            self.refresh_all_views()
            self.status_var.set(f"Мир «{name}» сохранён")

        ttk.Button(dialog, text="Сохранить", style="Accent.TButton", command=submit).pack(fill="x", padx=16, pady=(0, 16))

    def create_world(self):
        self._world_dialog("Новый мир")

    def edit_current_world(self):
        if not self.current_world_id or self.current_world_id not in self.store.worlds:
            messagebox.showwarning("Нет выбора", "Выберите мир в Хранилище")
            return
        self._world_dialog("Редактирование мира", self.store.worlds[self.current_world_id])

    def select_image_file(self, target_var: tk.StringVar):
        path = filedialog.askopenfilename(title="Выбор изображения", filetypes=[("Изображения", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Все файлы", "*.*")])
        if path:
            target_var.set(path)

    def refresh_world_grid(self):
        for w in self.world_card_frame_refs:
            w.destroy()
        self.world_card_frame_refs.clear()
        worlds = list(self.store.worlds.values())
        if not worlds:
            empty = ttk.Label(self.storage_grid_frame, text="Пока нет миров. Нажмите «Новый мир».", style="Subtitle.TLabel")
            empty.grid(row=0, column=0, padx=12, pady=12, sticky="w")
            self.world_card_frame_refs.append(empty)
            return

        cols = 4
        for i, world in enumerate(worlds):
            row, col = divmod(i, cols)
            tile = tk.Frame(self.storage_grid_frame, bg=world.color or DEFAULT_WORLD_COLOR, bd=0)
            tile.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

            inner = tk.Frame(tile, bg="#11161f")
            inner.pack(fill="both", expand=True, padx=2, pady=2)

            preview = tk.Canvas(inner, width=250, height=116, bg="#0f1520", highlightthickness=0)
            preview.pack(fill="x")
            image_name = Path(world.image_path).name if world.image_path else "Нет обложки"
            preview.create_text(125, 52, text=image_name[:30], fill="#93a5c9", font=("Segoe UI", 9))

            tk.Label(inner, text=world.name, font=("Segoe UI", 11, "bold"), bg="#11161f", fg=self.colors["text"]).pack(anchor="w", padx=10, pady=(8, 3))
            desc = (world.description[:90] + "…") if len(world.description) > 90 else (world.description or "Без описания")
            tk.Label(inner, text=desc, wraplength=240, justify="left", bg="#11161f", fg=self.colors["text_soft"]).pack(anchor="w", padx=10, pady=(0, 10))

            for clickable in (tile, inner, preview):
                clickable.bind("<Button-1>", lambda _, wid=world.id: self.open_world(wid))
            self.world_card_frame_refs.append(tile)

        for c in range(cols):
            self.storage_grid_frame.columnconfigure(c, weight=1)

    def open_world(self, world_id: str):
        self.current_world_id = world_id
        self.show_page("Карточки")
        self.refresh_world_selectors()
        if world_id in self._world_combo_map:
            self.world_selector.set(self._world_combo_map[world_id])
        self.on_world_selected()

    def refresh_world_selectors(self):
        worlds = list(self.store.worlds.values())
        options = [f"{w.name} ({w.id})" for w in worlds]
        search_options = ["(все миры)"] + options
        self._world_combo_map = {w.id: f"{w.name} ({w.id})" for w in worlds}
        self.world_selector["values"] = options
        self.default_world_combo["values"] = ["(не выбрано)"] + options
        self.search_world_combo["values"] = search_options
        if not self.search_world_combo.get():
            self.search_world_combo.set("(все миры)")

        if worlds and (not self.current_world_id or self.current_world_id not in self.store.worlds):
            preferred = self.store.settings.get("default_world")
            self.current_world_id = preferred if preferred in self.store.worlds else worlds[0].id
        if self.current_world_id in self._world_combo_map:
            self.world_selector.set(self._world_combo_map[self.current_world_id])

        card_options = [f"{c.title} ({c.id})" for c in self.store.cards.values()]
        self._card_combo_map = {c.id: f"{c.title} ({c.id})" for c in self.store.cards.values()}
        self.source_selector["values"] = card_options
        self.target_selector["values"] = card_options

    def on_world_selected(self):
        selected = self.world_selector.get()
        for wid, text in self._world_combo_map.items():
            if text == selected:
                self.current_world_id = wid
                break
        self.refresh_cards_list()

    def create_card(self):
        if not self.current_world_id:
            messagebox.showwarning("Нет мира", "Сначала выберите мир")
            return
        card = Card(id=self.store.next_id("card"), world_id=self.current_world_id, title="Новая карточка")
        self.store.cards[card.id] = card
        self.current_card_id = card.id
        self.store.save()
        self.refresh_all_views()

    def pick_card_color(self):
        if not self.current_card_id or self.current_card_id not in self.store.cards:
            messagebox.showwarning("Нет карточки", "Сначала выберите карточку")
            return
        current = self.store.cards[self.current_card_id].color
        chosen = colorchooser.askcolor(current, title="Выберите цвет карточки")[1]
        if chosen:
            self.store.cards[self.current_card_id].color = chosen
            self.store.save()
            self.refresh_cards_list()
            self.draw_graph()

    def _filtered_cards(self) -> List[Card]:
        query = self.search_var.get().strip().lower()
        cards = [c for c in self.store.cards.values() if not self.current_world_id or c.world_id == self.current_world_id]
        if not query:
            return sorted(cards, key=lambda c: c.title.lower())
        result = []
        for c in cards:
            hay = f"{c.title} {c.content} {','.join(c.tags)}".lower()
            if query in hay:
                result.append(c)
        return sorted(result, key=lambda c: c.title.lower())

    def refresh_cards_list(self):
        self.cards_list.delete(0, "end")
        self._visible_cards = self._filtered_cards()
        for c in self._visible_cards:
            tags = f" [{', '.join(c.tags)}]" if c.tags else ""
            self.cards_list.insert("end", f"{c.title}{tags}")

    def load_selected_card_to_editor(self):
        if not self.cards_list.curselection():
            return
        idx = self.cards_list.curselection()[0]
        if idx >= len(self._visible_cards):
            return
        card = self._visible_cards[idx]
        self.current_card_id = card.id
        self.card_title_var.set(card.title)
        self.card_tags_var.set(", ".join(card.tags))
        self.card_content_text.delete("1.0", "end")
        self.card_content_text.insert("1.0", card.content)

    def save_card_from_editor(self):
        if not self.current_card_id or self.current_card_id not in self.store.cards:
            messagebox.showwarning("Нет карточки", "Выберите карточку")
            return
        title = self.card_title_var.get().strip()
        if not title:
            messagebox.showwarning("Пустой заголовок", "Введите заголовок")
            return
        card = self.store.cards[self.current_card_id]
        card.title = title
        card.tags = sorted({t.strip() for t in self.card_tags_var.get().split(",") if t.strip()}, key=str.lower)
        card.content = self.card_content_text.get("1.0", "end").strip()
        self.store.save()
        self.refresh_all_views()
        self.status_var.set(f"Карточка «{title}» сохранена")

    def delete_selected_card(self):
        if not self.current_card_id:
            messagebox.showwarning("Нет карточки", "Выберите карточку")
            return
        cid = self.current_card_id
        self.store.cards.pop(cid, None)
        self.store.links = [l for l in self.store.links if l.source_card_id != cid and l.target_card_id != cid]
        self.current_card_id = None
        self.store.save()
        self.refresh_all_views()

    def run_global_search(self):
        self.search_results.delete(0, "end")
        query = self.global_search_var.get().strip().lower() if hasattr(self, "global_search_var") else ""
        tag_filter = self.search_tag_var.get().strip().lower() if hasattr(self, "search_tag_var") else ""
        world_filter_text = self.search_world_combo.get() if hasattr(self, "search_world_combo") else "(все миры)"
        allowed_world_id = None
        if world_filter_text and world_filter_text != "(все миры)":
            for wid, label in self._world_combo_map.items():
                if label == world_filter_text:
                    allowed_world_id = wid
                    break

        self._search_result_ids = []
        for card in sorted(self.store.cards.values(), key=lambda c: c.title.lower()):
            if allowed_world_id and card.world_id != allowed_world_id:
                continue
            if tag_filter and not any(tag_filter in t.lower() for t in card.tags):
                continue
            hay = f"{card.title} {card.content} {','.join(card.tags)}".lower()
            if query and query not in hay:
                continue
            world_name = self.store.worlds.get(card.world_id).name if card.world_id in self.store.worlds else "Без мира"
            row = f"{card.title}  |  {world_name}  |  теги: {', '.join(card.tags) if card.tags else '-'}"
            self.search_results.insert("end", row)
            self._search_result_ids.append(card.id)

    def jump_to_selected_search_result(self):
        if not self.search_results.curselection():
            return
        idx = self.search_results.curselection()[0]
        if idx >= len(self._search_result_ids):
            return
        cid = self._search_result_ids[idx]
        card = self.store.cards.get(cid)
        if not card:
            return
        self.current_world_id = card.world_id
        self.current_card_id = cid
        self.show_page("Карточки")
        self.refresh_world_selectors()
        if self.current_world_id in self._world_combo_map:
            self.world_selector.set(self._world_combo_map[self.current_world_id])
        self.on_world_selected()
        for i, visible_card in enumerate(self._visible_cards):
            if visible_card.id == cid:
                self.cards_list.selection_clear(0, "end")
                self.cards_list.selection_set(i)
                self.cards_list.see(i)
                self.load_selected_card_to_editor()
                break

    def add_link(self):
        source = self.source_selector.get()
        target = self.target_selector.get()
        relation = self.relation_var.get().strip() or "Связь"
        source_id = next((cid for cid, text in self._card_combo_map.items() if text == source), None)
        target_id = next((cid for cid, text in self._card_combo_map.items() if text == target), None)
        if not source_id or not target_id:
            messagebox.showwarning("Неполные данные", "Выберите источник и цель")
            return
        if source_id == target_id:
            messagebox.showwarning("Ошибка", "Нельзя связать карточку саму с собой")
            return
        self.store.links.append(Link(source_card_id=source_id, target_card_id=target_id, relation=relation))
        self.store.save()
        self.draw_graph()

    def remove_last_link(self):
        if self.store.links:
            self.store.links.pop()
            self.store.save()
            self.draw_graph()

    def draw_graph(self):
        self.graph_canvas.delete("all")
        cards = list(self.store.cards.values())
        if not cards:
            self.graph_canvas.create_text(30, 30, text="Нет карточек для графа.", fill=self.colors["text_soft"], anchor="nw")
            return
        width = max(self.graph_canvas.winfo_width(), 1000)
        height = max(self.graph_canvas.winfo_height(), 620)
        cx, cy = width / 2, height / 2
        radius = min(width, height) * 0.35
        pos = {}
        for i, card in enumerate(cards):
            ang = (2 * math.pi * i) / len(cards)
            pos[card.id] = (cx + radius * math.cos(ang), cy + radius * math.sin(ang))
        for link in self.store.links:
            if link.source_card_id in pos and link.target_card_id in pos:
                x1, y1 = pos[link.source_card_id]
                x2, y2 = pos[link.target_card_id]
                self.graph_canvas.create_line(x1, y1, x2, y2, fill="#7ca4ff", width=2)
                self.graph_canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 8, text=link.relation[:16], fill="#b5c8ff", font=("Segoe UI", 8))
        for card in cards:
            x, y = pos[card.id]
            world = self.store.worlds.get(card.world_id)
            node_fill = card.color or "#223049"
            self.graph_canvas.create_oval(x - 64, y - 36, x + 64, y + 36, fill=node_fill, outline="#6d9dff", width=2)
            self.graph_canvas.create_text(x, y - 8, text=card.title[:16], fill="white", font=("Segoe UI", 9, "bold"))
            self.graph_canvas.create_text(x, y + 10, text=(world.name if world else "Мир")[:16], fill="#d2dcf6", font=("Segoe UI", 8))

    def remove_selected_world(self):
        if not self.current_world_id:
            messagebox.showwarning("Нет выбора", "Выберите мир")
            return
        self.store.delete_world(self.current_world_id)
        self.current_world_id = None
        self.store.save()
        self.refresh_all_views()

    def save_settings(self):
        default_world_id = ""
        for wid, label in self._world_combo_map.items():
            if label == self.default_world_var.get():
                default_world_id = wid
                break

        selected_resolution = self.resolution_var.get() if self.resolution_var.get() in SUPPORTED_RESOLUTIONS else "1920x1080"
        self.store.settings["theme"] = self.theme_var.get() or "Темная"
        self.store.settings["default_world"] = default_world_id
        self.store.settings["resolution"] = selected_resolution

        if not self.is_maximized:
            self.root.geometry(selected_resolution)
            self.store.settings["window"] = selected_resolution

        self.store.save()
        messagebox.showinfo("Настройки", "Сохранено")

    def refresh_settings(self):
        self.theme_var.set(self.store.settings.get("theme", "Темная"))
        default_world_id = self.store.settings.get("default_world", "")
        self.default_world_var.set(self._world_combo_map.get(default_world_id, "(не выбрано)"))
        self.resolution_var.set(self.store.settings.get("resolution", "1920x1080"))

    def on_close(self):
        self.store.settings["is_maximized"] = self.is_maximized
        if not self.is_maximized:
            self.store.settings["window"] = self.root.geometry()
        self.store.save()
        self.root.destroy()


def apply_windows_dpi_awareness():
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    apply_windows_dpi_awareness()
    root = tk.Tk()
    WorldVaultApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
