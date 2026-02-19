import ctypes
import json
import math
import os
import shutil
import tkinter as tk
from dataclasses import asdict, dataclass, field
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, ttk
from typing import Dict, List, Optional, Tuple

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

        self.links = [Link(**x) for x in data.get("links", [])]
        self.settings.update(data.get("settings", {}))

    def save(self):
        payload = {
            "worlds": [asdict(x) for x in self.worlds.values()],
            "cards": [asdict(x) for x in self.cards.values()],
            "links": [asdict(x) for x in self.links],
            "settings": self.settings,
        }
        with self.file_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    def next_id(self, prefix: str) -> str:
        n = 1
        while True:
            v = f"{prefix}_{n}"
            if v not in self.worlds and v not in self.cards:
                return v
            n += 1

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


class WorldVaultApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.store = DataStore(DATA_FILE)
        self.current_world_id: Optional[str] = None
        self.current_card_id: Optional[str] = None
        self._world_combo_map: Dict[str, str] = {}
        self._card_combo_map: Dict[str, str] = {}

        self.graph_positions: Dict[str, List[float]] = {}
        self.graph_pan = [0.0, 0.0]
        self.graph_zoom = 1.0
        self._mouse_down: Tuple[int, int] = (0, 0)
        self._drag_node_id: Optional[str] = None
        self._dragging = False

        self._drag_win = None

        self.root.title(APP_TITLE)
        self.root.geometry(self.store.settings.get("window", "1920x1080"))
        self.root.minsize(1280, 760)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._set_windows_app_id()
        self._configure_style()
        self._build_layout()
        self._bind_hotkeys()

        self.refresh_all_views()
        if self.store.settings.get("is_maximized"):
            self.toggle_maximize_window()

    def _set_windows_app_id(self):
        if os.name == "nt":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EpicSausage.WorldVault.TDChtoto")
            except Exception:
                pass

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
            "input_bg": "#11151d",
        }
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=self.colors["panel"])
        style.configure("Sidebar.TFrame", background="#0f131a")
        style.configure("Content.TFrame", background=self.colors["bg"])
        style.configure("TLabel", background=self.colors["panel"], foreground=self.colors["text"])
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), background=self.colors["bg"])
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), background=self.colors["bg"], foreground=self.colors["text_soft"])
        style.configure("Sidebar.TButton", font=("Segoe UI", 11), padding=12, background="#141926", foreground=self.colors["text"], bordercolor=self.colors["border"])
        style.map("Sidebar.TButton", background=[("active", "#202c43")])
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["accent"], foreground="white")
        style.map("Accent.TButton", background=[("active", "#5a88ea")])
        style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=8, background=self.colors["danger"], foreground="white")

    def _styled_entry(self, parent, textvariable=None):
        return tk.Entry(parent, textvariable=textvariable, bg=self.colors["input_bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief="flat", highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"], font=("Segoe UI", 10))

    def _build_layout(self):
        # custom title bar integrated into app design
        self.root.overrideredirect(True)

        outer = tk.Frame(self.root, bg=self.colors["border"], highlightthickness=1, highlightbackground=self.colors["border"])
        outer.pack(fill="both", expand=True)

        title = tk.Frame(outer, bg="#0c0f15", height=38)
        title.pack(fill="x")
        title.pack_propagate(False)
        tk.Label(title, text=APP_TITLE, bg="#0c0f15", fg=self.colors["text_soft"], font=("Segoe UI", 10, "bold")).pack(side="left", padx=12)

        ctl = tk.Frame(title, bg="#0c0f15")
        ctl.pack(side="right")

        def tbtn(text, cmd, danger=False):
            b = tk.Label(ctl, text=text, bg="#0c0f15", fg=self.colors["text"], width=5, height=2, font=("Segoe UI", 9))
            b.bind("<Button-1>", lambda _: cmd())
            b.bind("<Enter>", lambda _: b.configure(bg=("#ab4254" if danger else "#1f2635")))
            b.bind("<Leave>", lambda _: b.configure(bg="#0c0f15"))
            b.pack(side="left")

        tbtn("—", self.minimize_window)
        tbtn("▢", self.toggle_maximize_window)
        tbtn("✕", self.on_close, danger=True)

        for w in (title,):
            w.bind("<ButtonPress-1>", self._start_window_drag)
            w.bind("<B1-Motion>", self._do_window_drag)
            w.bind("<Double-Button-1>", lambda _: self.toggle_maximize_window())

        root_frame = ttk.Frame(outer, style="Content.TFrame")
        root_frame.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(root_frame, width=220, style="Sidebar.TFrame")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ttk.Label(self.sidebar, text="World Vault", font=("Segoe UI", 16, "bold"), background="#0f131a").pack(anchor="w", padx=18, pady=(18, 2))
        ttk.Label(self.sidebar, text="EpicSausage", font=("Segoe UI", 9), background="#0f131a", foreground=self.colors["text_soft"]).pack(anchor="w", padx=18, pady=(0, 18))

        self.page_buttons = {}
        for page in ("Хранилище", "Карточки", "Поиск", "Древо связей", "Настройки"):
            btn = ttk.Button(self.sidebar, text=page, style="Sidebar.TButton", command=lambda p=page: self.show_page(p))
            btn.pack(fill="x", padx=12, pady=5)
            self.page_buttons[page] = btn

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

    def _start_window_drag(self, event):
        self._drag_win = (event.x_root, event.y_root)

    def _do_window_drag(self, event):
        if self.root.state() == "zoomed" or not self._drag_win:
            return
        dx = event.x_root - self._drag_win[0]
        dy = event.y_root - self._drag_win[1]
        self.root.geometry(f"+{self.root.winfo_x() + dx}+{self.root.winfo_y() + dy}")
        self._drag_win = (event.x_root, event.y_root)

    def minimize_window(self):
        self.root.overrideredirect(False)
        self.root.iconify()
        self.root.after(100, lambda: self.root.overrideredirect(True))

    def toggle_maximize_window(self):
        if self.root.state() == "zoomed":
            self.root.state("normal")
        else:
            self.root.state("zoomed")

    def show_page(self, page_name: str):
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[page_name].pack(fill="both", expand=True)

    def _build_storage_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Хранилище"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x", pady=(0, 10))
        ttk.Button(top, text="+ Новый мир", style="Accent.TButton", command=self.create_world).pack(side="left")
        ttk.Button(top, text="Редактировать", command=self.edit_current_world).pack(side="left", padx=8)
        ttk.Button(top, text="Удалить", style="Danger.TButton", command=self.choose_delete_target).pack(side="left")

        self.storage_canvas = tk.Canvas(frame, bg=self.colors["bg"], highlightthickness=0)
        self.storage_canvas.pack(fill="both", expand=True)
        self.storage_grid = ttk.Frame(self.storage_canvas, style="Content.TFrame")
        self.storage_canvas.create_window((0, 0), window=self.storage_grid, anchor="nw")
        self.storage_grid.bind("<Configure>", lambda _: self.storage_canvas.configure(scrollregion=self.storage_canvas.bbox("all")))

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
        ttk.Button(top, text="Цвет", command=self.pick_card_color).pack(side="left", padx=8)
        ttk.Button(top, text="Удалить", style="Danger.TButton", command=self.choose_delete_target).pack(side="left", padx=8)

        self.search_var = tk.StringVar()
        self.cards_search = self._styled_entry(top, self.search_var)
        self.cards_search.pack(side="left", fill="x", expand=True, padx=8)
        self.cards_search.bind("<KeyRelease>", lambda _: self.refresh_cards_list())
        self.cards_search.bind("<Return>", lambda _: self.refresh_cards_list())

        body = ttk.Panedwindow(frame, orient="horizontal")
        body.pack(fill="both", expand=True, pady=(10, 0))

        left = ttk.Frame(body)
        right = ttk.Frame(body)
        body.add(left, weight=2)
        body.add(right, weight=5)

        self.cards_list = tk.Listbox(left, bg="#111722", fg=self.colors["text"], selectbackground=self.colors["accent"], bd=0, highlightthickness=0, font=("Segoe UI", 10))
        self.cards_list.pack(fill="both", expand=True)
        self.cards_list.bind("<<ListboxSelect>>", lambda _: self.load_selected_card_to_editor())
        self.cards_list.bind("<Return>", lambda _: self.load_selected_card_to_editor())

        edit_top = ttk.Frame(right)
        edit_top.pack(fill="x")
        ttk.Label(edit_top, text="Название").pack(side="left")
        self.card_title_var = tk.StringVar()
        title_entry = self._styled_entry(edit_top, self.card_title_var)
        title_entry.pack(side="left", fill="x", expand=True, padx=8)
        title_entry.bind("<Return>", lambda _: self.save_card_from_editor())

        ttk.Label(right, text="Теги (через запятую)").pack(anchor="w", pady=(8, 2))
        self.card_tags_var = tk.StringVar()
        tags_entry = self._styled_entry(right, self.card_tags_var)
        tags_entry.pack(fill="x")
        tags_entry.bind("<Return>", lambda _: self.save_card_from_editor())

        ttk.Label(right, text="Текст карточки").pack(anchor="w", pady=(8, 2))
        self.card_content = tk.Text(right, wrap="word", bg="#111722", fg=self.colors["text"], insertbackground=self.colors["text"], bd=0, highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"], padx=10, pady=10)
        self.card_content.pack(fill="both", expand=True)
        self.card_content.bind("<Control-Return>", lambda _: self.save_card_from_editor())

        bottom = ttk.Frame(right)
        bottom.pack(fill="x", pady=(8, 0))
        ttk.Button(bottom, text="Сохранить (Ctrl+S)", style="Accent.TButton", command=self.save_card_from_editor).pack(side="left")
        self.card_meta = ttk.Label(bottom, text="")
        self.card_meta.pack(side="left", padx=12)

    def _build_search_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Поиск"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x", pady=(0, 8))
        self.global_search_var = tk.StringVar()
        e = self._styled_entry(top, self.global_search_var)
        e.pack(side="left", fill="x", expand=True)
        e.bind("<Return>", lambda _: self.run_global_search())

        self.search_world_combo = ttk.Combobox(top, state="readonly", width=24)
        self.search_world_combo.pack(side="left", padx=8)
        self.search_world_combo.bind("<<ComboboxSelected>>", lambda _: self.run_global_search())

        self.search_tag_var = tk.StringVar()
        t = self._styled_entry(top, self.search_tag_var)
        t.pack(side="left", padx=(0, 8))
        t.bind("<Return>", lambda _: self.run_global_search())

        ttk.Button(top, text="Найти", style="Accent.TButton", command=self.run_global_search).pack(side="left")

        self.search_results = tk.Listbox(frame, bg="#111722", fg=self.colors["text"], selectbackground=self.colors["accent"], bd=0, highlightthickness=0, font=("Segoe UI", 10))
        self.search_results.pack(fill="both", expand=True)
        self.search_results.bind("<Double-Button-1>", lambda _: self.jump_to_selected_search_result())
        self.search_results.bind("<Return>", lambda _: self.jump_to_selected_search_result())

    def _build_graph_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Древо связей"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x", pady=(0, 8))
        self.source_selector = ttk.Combobox(top, state="readonly", width=24)
        self.source_selector.pack(side="left")
        self.target_selector = ttk.Combobox(top, state="readonly", width=24)
        self.target_selector.pack(side="left", padx=8)
        self.relation_var = tk.StringVar(value="Связь")
        rel = self._styled_entry(top, self.relation_var)
        rel.pack(side="left", padx=(0, 8))
        rel.bind("<Return>", lambda _: self.add_link())

        ttk.Button(top, text="+ Связь", style="Accent.TButton", command=self.add_link).pack(side="left")
        ttk.Button(top, text="Удалить последнюю", style="Danger.TButton", command=self.remove_last_link).pack(side="left", padx=8)
        ttk.Button(top, text="Сбросить вид", command=self.reset_graph_view).pack(side="left", padx=8)

        self.graph_canvas = tk.Canvas(frame, bg="#0d1219", highlightthickness=1, highlightbackground=self.colors["border"])
        self.graph_canvas.pack(fill="both", expand=True)
        self.graph_canvas.bind("<ButtonPress-1>", self.on_graph_press)
        self.graph_canvas.bind("<B1-Motion>", self.on_graph_motion)
        self.graph_canvas.bind("<ButtonRelease-1>", self.on_graph_release)
        self.graph_canvas.bind("<MouseWheel>", self.on_graph_zoom)

    def _build_settings_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Настройки"] = frame
        card = ttk.Frame(frame)
        card.pack(fill="x", padx=6, pady=6)

        ttk.Label(card, text="Разрешение").grid(row=0, column=0, sticky="w", padx=12, pady=10)
        self.resolution_var = tk.StringVar(value=self.store.settings.get("resolution", "1920x1080"))
        combo = ttk.Combobox(card, values=SUPPORTED_RESOLUTIONS, textvariable=self.resolution_var, state="readonly")
        combo.grid(row=0, column=1, sticky="ew", padx=12, pady=10)
        combo.bind("<<ComboboxSelected>>", lambda _: self.save_settings())

        ttk.Label(card, text="Мир по умолчанию").grid(row=1, column=0, sticky="w", padx=12, pady=10)
        self.default_world_var = tk.StringVar()
        self.default_world_combo = ttk.Combobox(card, textvariable=self.default_world_var, state="readonly")
        self.default_world_combo.grid(row=1, column=1, sticky="ew", padx=12, pady=10)

        ttk.Button(card, text="Сохранить", style="Accent.TButton", command=self.save_settings).grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=12)
        card.columnconfigure(1, weight=1)

    def _bind_hotkeys(self):
        self.root.bind_all("<Control-s>", lambda _: self.save_card_from_editor())
        self.root.bind_all("<Control-n>", lambda _: self.create_card())
        self.root.bind_all("<Delete>", lambda _: self.choose_delete_target())

    def refresh_all_views(self):
        self.refresh_world_grid()
        self.refresh_world_selectors()
        self.refresh_cards_list()
        self.refresh_settings()
        self.run_global_search()
        self.draw_graph()

    def choose_delete_target(self):
        d = tk.Toplevel(self.root)
        d.title("Удаление")
        d.geometry("380x190")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.colors["panel"])

        choice = tk.StringVar(value="card")
        ttk.Label(d, text="Что удалить?").pack(anchor="w", padx=14, pady=(14, 8))

        rb1 = ttk.Radiobutton(d, text="Текущую карточку", value="card", variable=choice)
        rb1.pack(anchor="w", padx=14)
        rb2 = ttk.Radiobutton(d, text="Текущий мир", value="world", variable=choice)
        rb2.pack(anchor="w", padx=14, pady=(6, 0))

        def confirm():
            if choice.get() == "card":
                self.delete_selected_card()
            else:
                self.remove_selected_world()
            d.destroy()

        row = ttk.Frame(d)
        row.pack(fill="x", padx=14, pady=(16, 10))
        ttk.Button(row, text="Удалить", style="Danger.TButton", command=confirm).pack(side="left")
        ttk.Button(row, text="Отмена", command=d.destroy).pack(side="left", padx=8)

    def _card_name_dialog(self, initial: str = "Новая карточка") -> Optional[str]:
        d = tk.Toplevel(self.root)
        d.title("Новая карточка")
        d.geometry("460x200")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.colors["panel"])

        wrap = tk.Frame(d, bg=self.colors["panel_alt"])
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        tk.Label(wrap, text="Введите название карточки", bg=self.colors["panel_alt"], fg=self.colors["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(12, 8))
        value = tk.StringVar(value=initial)
        e = self._styled_entry(wrap, value)
        e.pack(fill="x", padx=12)
        e.focus_set()
        e.select_range(0, "end")

        tk.Label(wrap, text="Нажмите Enter для быстрого создания", bg=self.colors["panel_alt"], fg=self.colors["text_soft"]).pack(anchor="w", padx=12, pady=(8, 0))

        out = {"name": None}

        def ok():
            v = value.get().strip()
            if v:
                out["name"] = v
                d.destroy()

        row = ttk.Frame(wrap)
        row.pack(fill="x", padx=12, pady=(12, 12))
        ttk.Button(row, text="Создать", style="Accent.TButton", command=ok).pack(side="left")
        ttk.Button(row, text="Отмена", command=d.destroy).pack(side="left", padx=8)
        e.bind("<Return>", lambda _: ok())

        d.wait_window()
        return out["name"]

    def _world_dialog(self, title: str, world: Optional[World] = None):
        d = tk.Toplevel(self.root)
        d.title(title)
        d.geometry("640x520")
        d.transient(self.root)
        d.grab_set()
        d.configure(bg=self.colors["panel"])

        card = tk.Frame(d, bg=self.colors["panel_alt"], bd=0)
        card.pack(fill="both", expand=True, padx=14, pady=14)

        name_var = tk.StringVar(value=world.name if world else "")
        image_var = tk.StringVar(value=world.image_path if world else "")
        color_var = tk.StringVar(value=world.color if world else DEFAULT_WORLD_COLOR)

        tk.Label(card, text="Название мира", bg=self.colors["panel_alt"], fg=self.colors["text"]).pack(anchor="w", padx=14, pady=(14, 4))
        self._styled_entry(card, name_var).pack(fill="x", padx=14)

        tk.Label(card, text="Описание", bg=self.colors["panel_alt"], fg=self.colors["text"]).pack(anchor="w", padx=14, pady=(10, 4))
        desc = tk.Text(card, height=10, wrap="word", bg="#111722", fg=self.colors["text"], insertbackground=self.colors["text"], bd=0, highlightthickness=1, highlightbackground=self.colors["border"], highlightcolor=self.colors["accent"], padx=10, pady=10)
        desc.pack(fill="both", expand=True, padx=14)
        desc.insert("1.0", world.description if world else "")

        row = tk.Frame(card, bg=self.colors["panel_alt"])
        row.pack(fill="x", padx=14, pady=(10, 6))
        self._styled_entry(row, image_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Картинка", command=lambda: self.select_image_file(image_var)).pack(side="left", padx=8)

        row2 = tk.Frame(card, bg=self.colors["panel_alt"])
        row2.pack(fill="x", padx=14, pady=(0, 10))
        preview = tk.Label(row2, text=color_var.get(), bg=color_var.get(), fg="white", width=12)
        preview.pack(side="left")

        def pick_world_color():
            chosen = colorchooser.askcolor(color_var.get(), title="Цвет мира")[1]
            if chosen:
                color_var.set(chosen)
                preview.configure(text=chosen, bg=chosen)

        ttk.Button(row2, text="Цвет мира", command=pick_world_color).pack(side="left", padx=8)

        def save_world():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Ошибка", "Название мира обязательно")
                return
            world_id = world.id if world else self.store.next_id("world")
            saved_image = self.store.persist_image(image_var.get().strip()) if image_var.get().strip() else (world.image_path if world else "")
            self.store.worlds[world_id] = World(id=world_id, name=name, description=desc.get("1.0", "end").strip(), image_path=saved_image, color=color_var.get() or DEFAULT_WORLD_COLOR)
            self.current_world_id = world_id
            self.store.save()
            d.destroy()
            self.refresh_all_views()

        ttk.Button(card, text="Сохранить мир", style="Accent.TButton", command=save_world).pack(fill="x", padx=14, pady=(0, 14))

    def create_world(self):
        self._world_dialog("Новый мир")

    def edit_current_world(self):
        if not self.current_world_id or self.current_world_id not in self.store.worlds:
            messagebox.showwarning("Нет выбора", "Выберите мир")
            return
        self._world_dialog("Редактирование мира", self.store.worlds[self.current_world_id])

    def select_image_file(self, target_var: tk.StringVar):
        path = filedialog.askopenfilename(filetypes=[("Изображения", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Все файлы", "*.*")])
        if path:
            target_var.set(path)

    def refresh_world_grid(self):
        for c in self.storage_grid.winfo_children():
            c.destroy()
        worlds = list(self.store.worlds.values())
        if not worlds:
            ttk.Label(self.storage_grid, text="Пока нет миров", style="Subtitle.TLabel").grid(row=0, column=0, padx=12, pady=12)
            return
        cols = 4
        for i, world in enumerate(worlds):
            row, col = divmod(i, cols)
            tile = tk.Frame(self.storage_grid, bg=world.color or DEFAULT_WORLD_COLOR)
            tile.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")
            inner = tk.Frame(tile, bg="#11161f")
            inner.pack(fill="both", expand=True, padx=2, pady=2)
            tk.Label(inner, text=world.name, bg="#11161f", fg=self.colors["text"], font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
            desc = world.description[:90] + ("…" if len(world.description) > 90 else "")
            tk.Label(inner, text=desc or "Без описания", bg="#11161f", fg=self.colors["text_soft"], wraplength=240, justify="left").pack(anchor="w", padx=10, pady=(0, 10))
            for w in (tile, inner):
                w.bind("<Button-1>", lambda _, wid=world.id: self.open_world(wid))

    def refresh_world_selectors(self):
        worlds = list(self.store.worlds.values())
        options = [f"{w.name} ({w.id})" for w in worlds]
        self._world_combo_map = {w.id: f"{w.name} ({w.id})" for w in worlds}

        self.world_selector["values"] = options
        self.default_world_combo["values"] = ["(не выбрано)"] + options
        self.search_world_combo["values"] = ["(все миры)"] + options
        if not self.search_world_combo.get():
            self.search_world_combo.set("(все миры)")

        if worlds and (not self.current_world_id or self.current_world_id not in self.store.worlds):
            self.current_world_id = self.store.settings.get("default_world") if self.store.settings.get("default_world") in self.store.worlds else worlds[0].id

        if self.current_world_id in self._world_combo_map:
            self.world_selector.set(self._world_combo_map[self.current_world_id])

        cards_options = [f"{c.title} ({c.id})" for c in self.store.cards.values()]
        self._card_combo_map = {c.id: f"{c.title} ({c.id})" for c in self.store.cards.values()}
        self.source_selector["values"] = cards_options
        self.target_selector["values"] = cards_options

    def open_world(self, world_id: str):
        self.current_world_id = world_id
        self.show_page("Карточки")
        self.refresh_world_selectors()
        self.on_world_selected()

    def on_world_selected(self):
        selected = self.world_selector.get()
        for wid, text in self._world_combo_map.items():
            if text == selected:
                self.current_world_id = wid
                break
        self.refresh_cards_list()

    def create_card(self):
        if not self.current_world_id:
            messagebox.showwarning("Ошибка", "Сначала выберите мир")
            return
        name = self._card_name_dialog()
        if not name:
            return
        cid = self.store.next_id("card")
        self.store.cards[cid] = Card(id=cid, world_id=self.current_world_id, title=name)
        self.current_card_id = cid
        self.store.save()
        self.refresh_all_views()
        for i, card in enumerate(self._visible_cards):
            if card.id == cid:
                self.cards_list.selection_clear(0, "end")
                self.cards_list.selection_set(i)
                self.cards_list.see(i)
                self.load_selected_card_to_editor()
                break

    def _filtered_cards(self) -> List[Card]:
        query = self.search_var.get().strip().lower()
        cards = [c for c in self.store.cards.values() if not self.current_world_id or c.world_id == self.current_world_id]
        if not query:
            return sorted(cards, key=lambda c: c.title.lower())
        return sorted([c for c in cards if query in f"{c.title} {c.content} {','.join(c.tags)}".lower()], key=lambda c: c.title.lower())

    def refresh_cards_list(self):
        self.cards_list.delete(0, "end")
        self._visible_cards = self._filtered_cards()
        for card in self._visible_cards:
            tags = f" [{', '.join(card.tags)}]" if card.tags else ""
            self.cards_list.insert("end", f"{card.title}{tags}")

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
        self.card_content.delete("1.0", "end")
        self.card_content.insert("1.0", card.content)
        world_name = self.store.worlds.get(card.world_id).name if card.world_id in self.store.worlds else "Без мира"
        self.card_meta.configure(text=f"{world_name} • цвет {card.color}")

    def save_card_from_editor(self):
        if not self.current_card_id or self.current_card_id not in self.store.cards:
            return
        title = self.card_title_var.get().strip()
        if not title:
            return
        card = self.store.cards[self.current_card_id]
        card.title = title
        card.tags = sorted({t.strip() for t in self.card_tags_var.get().split(",") if t.strip()}, key=str.lower)
        card.content = self.card_content.get("1.0", "end").strip()
        self.store.save()
        self.refresh_all_views()

    def pick_card_color(self):
        if not self.current_card_id or self.current_card_id not in self.store.cards:
            return
        chosen = colorchooser.askcolor(self.store.cards[self.current_card_id].color, title="Цвет карточки")[1]
        if chosen:
            self.store.cards[self.current_card_id].color = chosen
            self.store.save()
            self.draw_graph()
            self.load_selected_card_to_editor()

    def delete_selected_card(self):
        if not self.current_card_id:
            return
        cid = self.current_card_id
        self.store.cards.pop(cid, None)
        self.store.links = [l for l in self.store.links if l.source_card_id != cid and l.target_card_id != cid]
        self.graph_positions.pop(cid, None)
        self.current_card_id = None
        self.store.save()
        self.refresh_all_views()

    def run_global_search(self):
        self.search_results.delete(0, "end")
        query = self.global_search_var.get().strip().lower()
        tag_filter = self.search_tag_var.get().strip().lower()
        world_filter = self.search_world_combo.get()
        allowed_world_id = None
        if world_filter and world_filter != "(все миры)":
            for wid, label in self._world_combo_map.items():
                if label == world_filter:
                    allowed_world_id = wid
                    break

        self._search_result_ids = []
        for card in sorted(self.store.cards.values(), key=lambda c: c.title.lower()):
            if allowed_world_id and card.world_id != allowed_world_id:
                continue
            if tag_filter and not any(tag_filter in t.lower() for t in card.tags):
                continue
            searchable = f"{card.title} {card.content} {','.join(card.tags)}".lower()
            if query and query not in searchable:
                continue
            world_name = self.store.worlds.get(card.world_id).name if card.world_id in self.store.worlds else "Без мира"
            self.search_results.insert("end", f"{card.title} | {world_name} | {', '.join(card.tags) if card.tags else '-'}")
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
        self.show_page("Карточки")
        self.refresh_world_selectors()
        self.on_world_selected()
        for i, item in enumerate(self._visible_cards):
            if item.id == cid:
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
        if not source_id or not target_id or source_id == target_id:
            return
        self.store.links.append(Link(source_id, target_id, relation))
        self.store.save()
        self.draw_graph()

    def remove_last_link(self):
        if not self.store.links:
            return
        self.store.links.pop()
        self.store.save()
        self.draw_graph()

    def reset_graph_view(self):
        self.graph_positions.clear()
        self.graph_pan = [0.0, 0.0]
        self.graph_zoom = 1.0
        self.draw_graph()

    def _initialize_graph_positions(self, width: int, height: int):
        cards = list(self.store.cards.values())
        if not cards:
            return
        cx, cy = width / 2 + self.graph_pan[0], height / 2 + self.graph_pan[1]
        radius = min(width, height) * 0.33 * self.graph_zoom
        for i, card in enumerate(cards):
            if card.id not in self.graph_positions:
                angle = (2 * math.pi * i) / max(1, len(cards))
                self.graph_positions[card.id] = [cx + radius * math.cos(angle), cy + radius * math.sin(angle)]

    def draw_graph(self):
        self.graph_canvas.delete("all")
        cards = list(self.store.cards.values())
        if not cards:
            self.graph_canvas.create_text(18, 18, text="Нет карточек для графа", fill=self.colors["text_soft"], anchor="nw")
            return
        width = max(self.graph_canvas.winfo_width(), 1000)
        height = max(self.graph_canvas.winfo_height(), 620)
        self._initialize_graph_positions(width, height)

        for link in self.store.links:
            if link.source_card_id in self.graph_positions and link.target_card_id in self.graph_positions:
                x1, y1 = self.graph_positions[link.source_card_id]
                x2, y2 = self.graph_positions[link.target_card_id]
                self.graph_canvas.create_line(x1, y1, x2, y2, fill="#7ca4ff", width=2)
                self.graph_canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2 - 10, text=link.relation[:18], fill="#b5c8ff", font=("Segoe UI", 8))

        for card in cards:
            x, y = self.graph_positions[card.id]
            world = self.store.worlds.get(card.world_id)
            self.graph_canvas.create_oval(x - 66, y - 36, x + 66, y + 36, fill=card.color or DEFAULT_CARD_COLOR, outline="#6d9dff", width=2, tags=(f"node_{card.id}", "node"))
            self.graph_canvas.create_text(x, y - 8, text=card.title[:16], fill="white", font=("Segoe UI", 9, "bold"), tags=(f"node_{card.id}", "node"))
            self.graph_canvas.create_text(x, y + 12, text=(world.name if world else "Мир")[:16], fill="#d2dcf6", font=("Segoe UI", 8), tags=(f"node_{card.id}", "node"))

    def _node_id_at(self, x: int, y: int) -> Optional[str]:
        item = self.graph_canvas.find_closest(x, y)
        if not item:
            return None
        tags = self.graph_canvas.gettags(item[0])
        for t in tags:
            if t.startswith("node_"):
                return t.replace("node_", "")
        return None

    def on_graph_press(self, event):
        self._mouse_down = (event.x, event.y)
        self._drag_node_id = self._node_id_at(event.x, event.y)
        self._dragging = False

    def on_graph_motion(self, event):
        dx = event.x - self._mouse_down[0]
        dy = event.y - self._mouse_down[1]
        if abs(dx) + abs(dy) < 4:
            return
        self._dragging = True
        self._mouse_down = (event.x, event.y)
        if self._drag_node_id and self._drag_node_id in self.graph_positions:
            self.graph_positions[self._drag_node_id] = [event.x, event.y]
        else:
            self.graph_pan[0] += dx
            self.graph_pan[1] += dy
            for cid in list(self.graph_positions.keys()):
                self.graph_positions[cid][0] += dx
                self.graph_positions[cid][1] += dy
        self.draw_graph()

    def on_graph_release(self, event):
        if not self._dragging:
            node_id = self._node_id_at(event.x, event.y)
            if node_id and node_id in self.store.cards:
                card = self.store.cards[node_id]
                self.current_world_id = card.world_id
                self.show_page("Карточки")
                self.refresh_world_selectors()
                self.on_world_selected()
                for i, item in enumerate(self._visible_cards):
                    if item.id == node_id:
                        self.cards_list.selection_clear(0, "end")
                        self.cards_list.selection_set(i)
                        self.cards_list.see(i)
                        self.load_selected_card_to_editor()
                        break
        self._drag_node_id = None
        self._dragging = False

    def on_graph_zoom(self, event):
        factor = 1.08 if event.delta > 0 else 0.92
        self.graph_zoom *= factor
        cx = self.graph_canvas.winfo_width() / 2
        cy = self.graph_canvas.winfo_height() / 2
        for cid, p in self.graph_positions.items():
            px, py = p
            self.graph_positions[cid] = [cx + (px - cx) * factor, cy + (py - cy) * factor]
        self.draw_graph()

    def remove_selected_world(self):
        if not self.current_world_id:
            return
        card_ids = {c.id for c in self.store.cards.values() if c.world_id == self.current_world_id}
        for cid in card_ids:
            self.store.cards.pop(cid, None)
            self.graph_positions.pop(cid, None)
        self.store.links = [l for l in self.store.links if l.source_card_id not in card_ids and l.target_card_id not in card_ids]
        self.store.worlds.pop(self.current_world_id, None)
        self.current_world_id = None
        self.store.save()
        self.refresh_all_views()

    def save_settings(self):
        selected_resolution = self.resolution_var.get() if self.resolution_var.get() in SUPPORTED_RESOLUTIONS else "1920x1080"
        self.store.settings["resolution"] = selected_resolution
        default_world_id = ""
        for wid, text in self._world_combo_map.items():
            if text == self.default_world_var.get():
                default_world_id = wid
                break
        self.store.settings["default_world"] = default_world_id
        if self.root.state() != "zoomed":
            self.root.geometry(selected_resolution)
            self.store.settings["window"] = selected_resolution
        self.store.save()

    def refresh_settings(self):
        self.resolution_var.set(self.store.settings.get("resolution", "1920x1080"))
        default_world_id = self.store.settings.get("default_world", "")
        self.default_world_var.set(self._world_combo_map.get(default_world_id, "(не выбрано)"))

    def on_close(self):
        self.store.settings["is_maximized"] = self.root.state() == "zoomed"
        if self.root.state() != "zoomed":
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
    app = WorldVaultApp(root)
    # avoid secondary python taskbar entry when running script by hiding console app window in windows
    if os.name == "nt":
        try:
            ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
        except Exception:
            pass
    root.mainloop()


if __name__ == "__main__":
    main()
