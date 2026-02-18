import json
import math
import os
import tkinter as tk
from dataclasses import dataclass, asdict, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Set

APP_TITLE = "EpicSausage World Vault"
APP_SUBTITLE = "Создано TDChtoto для команды EpicSausage"
DATA_FILE = Path("world_vault_data.json")


@dataclass
class World:
    id: str
    name: str
    description: str = ""
    image_path: str = ""


@dataclass
class Card:
    id: str
    world_id: str
    title: str
    content: str = ""
    tags: List[str] = field(default_factory=list)


@dataclass
class Link:
    source_card_id: str
    target_card_id: str
    relation: str = "Связь"


class DataStore:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.worlds: Dict[str, World] = {}
        self.cards: Dict[str, Card] = {}
        self.links: List[Link] = []
        self.settings = {
            "theme": "Темная",
            "default_world": "",
        }
        self.load()

    def load(self):
        if not self.file_path.exists():
            self.save()
            return

        with self.file_path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        self.worlds = {w["id"]: World(**w) for w in data.get("worlds", [])}
        self.cards = {c["id"]: Card(**c) for c in data.get("cards", [])}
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
            if (
                candidate not in self.worlds
                and candidate not in self.cards
                and all(candidate not in (link.source_card_id, link.target_card_id) for link in self.links)
            ):
                return candidate
            i += 1

    def get_world_cards(self, world_id: str) -> List[Card]:
        return [c for c in self.cards.values() if c.world_id == world_id]

    def delete_world(self, world_id: str):
        if world_id not in self.worlds:
            return

        card_ids = {c.id for c in self.get_world_cards(world_id)}
        for card_id in card_ids:
            self.cards.pop(card_id, None)

        self.links = [
            link
            for link in self.links
            if link.source_card_id not in card_ids and link.target_card_id not in card_ids
        ]
        self.worlds.pop(world_id, None)


class WorldVaultApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1300x760")
        self.root.minsize(1100, 680)

        self.store = DataStore(DATA_FILE)
        self.current_world_id: Optional[str] = None
        self.current_card_id: Optional[str] = None
        self.world_card_frame_refs: List[tk.Widget] = []

        self._configure_style()
        self._build_layout()
        self.refresh_all_views()

    def _configure_style(self):
        self.colors = {
            "bg": "#171a1f",
            "panel": "#21262f",
            "panel_alt": "#2b313d",
            "text": "#e4e9f2",
            "text_soft": "#b7c1d5",
            "accent": "#4f8cff",
            "danger": "#cf5061",
            "border": "#3c4658",
        }
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background=self.colors["panel"])
        style.configure("Sidebar.TFrame", background="#14171d")
        style.configure("Content.TFrame", background=self.colors["bg"])
        style.configure("Card.TFrame", background=self.colors["panel_alt"], relief="flat")
        style.configure("TLabel", background=self.colors["panel"], foreground=self.colors["text"])
        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 18, "bold"),
            background=self.colors["bg"],
            foreground=self.colors["text"],
        )
        style.configure(
            "Subtitle.TLabel",
            font=("Segoe UI", 10),
            background=self.colors["bg"],
            foreground=self.colors["text_soft"],
        )
        style.configure(
            "Sidebar.TButton",
            font=("Segoe UI", 11, "bold"),
            padding=10,
            background="#1e2330",
            foreground=self.colors["text"],
            bordercolor=self.colors["border"],
            focusthickness=1,
            focuscolor=self.colors["accent"],
        )
        style.map("Sidebar.TButton", background=[("active", self.colors["accent"])])
        style.configure(
            "Accent.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=8,
            background=self.colors["accent"],
            foreground="white",
        )
        style.map("Accent.TButton", background=[("active", "#3f76dc")])
        style.configure(
            "Danger.TButton",
            font=("Segoe UI", 10, "bold"),
            padding=8,
            background=self.colors["danger"],
            foreground="white",
        )
        style.map("Danger.TButton", background=[("active", "#b34152")])

    def _build_layout(self):
        root_frame = ttk.Frame(self.root, style="Content.TFrame")
        root_frame.pack(fill="both", expand=True)

        self.sidebar = ttk.Frame(root_frame, width=240, style="Sidebar.TFrame")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        logo = ttk.Label(self.sidebar, text="World Vault", font=("Segoe UI", 16, "bold"), background="#14171d")
        logo.pack(anchor="w", padx=18, pady=(18, 6))
        subtitle = ttk.Label(self.sidebar, text="EpicSausage", font=("Segoe UI", 10), background="#14171d")
        subtitle.pack(anchor="w", padx=18, pady=(0, 20))

        self.page_buttons = {}
        for page_name in ("Хранилище", "Карточки", "Древо связей", "Настройки"):
            btn = ttk.Button(
                self.sidebar,
                text=page_name,
                style="Sidebar.TButton",
                command=lambda name=page_name: self.show_page(name),
            )
            btn.pack(fill="x", padx=14, pady=6)
            self.page_buttons[page_name] = btn

        self.main_area = ttk.Frame(root_frame, style="Content.TFrame")
        self.main_area.pack(side="left", fill="both", expand=True)

        header = ttk.Frame(self.main_area, style="Content.TFrame")
        header.pack(fill="x", padx=24, pady=(20, 10))
        ttk.Label(header, text="Личный центр миров", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text=APP_SUBTITLE, style="Subtitle.TLabel").pack(anchor="w", pady=(4, 0))

        self.page_container = ttk.Frame(self.main_area, style="Content.TFrame")
        self.page_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self.pages: Dict[str, ttk.Frame] = {}
        self._build_storage_page()
        self._build_cards_page()
        self._build_graph_page()
        self._build_settings_page()
        self.show_page("Хранилище")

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
        ttk.Button(toolbar, text="Удалить мир", style="Danger.TButton", command=self.remove_selected_world).pack(side="left", padx=8)

        canvas_holder = ttk.Frame(frame)
        canvas_holder.pack(fill="both", expand=True)

        self.storage_canvas = tk.Canvas(
            canvas_holder,
            bg=self.colors["bg"],
            highlightthickness=0,
            bd=0,
            relief="flat",
        )
        self.storage_canvas.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(canvas_holder, orient="vertical", command=self.storage_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.storage_canvas.configure(yscrollcommand=scrollbar.set)

        self.storage_grid_frame = ttk.Frame(self.storage_canvas, style="Content.TFrame")
        self.storage_canvas.create_window((0, 0), window=self.storage_grid_frame, anchor="nw")
        self.storage_grid_frame.bind(
            "<Configure>",
            lambda _: self.storage_canvas.configure(scrollregion=self.storage_canvas.bbox("all")),
        )

    def _build_cards_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Карточки"] = frame

        top = ttk.Frame(frame)
        top.pack(fill="x")

        ttk.Label(top, text="Мир:").pack(side="left", padx=(0, 8))
        self.world_selector = ttk.Combobox(top, state="readonly", width=32)
        self.world_selector.pack(side="left")
        self.world_selector.bind("<<ComboboxSelected>>", lambda _: self.on_world_selected())

        ttk.Button(top, text="+ Новая карточка", style="Accent.TButton", command=self.create_card).pack(side="left", padx=10)
        ttk.Button(top, text="Удалить карточку", style="Danger.TButton", command=self.delete_selected_card).pack(side="left")

        search_wrap = ttk.Frame(frame)
        search_wrap.pack(fill="x", pady=(12, 10))
        ttk.Label(search_wrap, text="Поиск по карточкам и тегам:").pack(side="left")
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_wrap, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=10)
        search_entry.bind("<KeyRelease>", lambda _: self.refresh_cards_list())

        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True)
        right = ttk.Frame(body, width=380)
        right.pack(side="left", fill="y", padx=(14, 0))
        right.pack_propagate(False)

        self.cards_list = tk.Listbox(
            left,
            bg="#1e2430",
            fg=self.colors["text"],
            selectbackground=self.colors["accent"],
            font=("Segoe UI", 10),
            highlightthickness=0,
            bd=0,
        )
        self.cards_list.pack(fill="both", expand=True)
        self.cards_list.bind("<<ListboxSelect>>", lambda _: self.load_selected_card_to_editor())

        editor_title = ttk.Label(right, text="Редактор карточки", font=("Segoe UI", 12, "bold"))
        editor_title.pack(anchor="w", pady=(4, 8))

        ttk.Label(right, text="Заголовок").pack(anchor="w")
        self.card_title_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.card_title_var).pack(fill="x", pady=(3, 8))

        ttk.Label(right, text="Теги (через запятую)").pack(anchor="w")
        self.card_tags_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.card_tags_var).pack(fill="x", pady=(3, 8))

        ttk.Label(right, text="Текст").pack(anchor="w")
        self.card_content_text = tk.Text(
            right,
            height=14,
            wrap="word",
            bg="#1e2430",
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            highlightthickness=0,
            bd=0,
            padx=8,
            pady=8,
        )
        self.card_content_text.pack(fill="both", expand=True, pady=(3, 10))

        ttk.Button(right, text="Сохранить карточку", style="Accent.TButton", command=self.save_card_from_editor).pack(fill="x")

    def _build_graph_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Древо связей"] = frame

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Label(toolbar, text="Источник").pack(side="left")
        self.source_selector = ttk.Combobox(toolbar, state="readonly", width=24)
        self.source_selector.pack(side="left", padx=(8, 12))
        ttk.Label(toolbar, text="Цель").pack(side="left")
        self.target_selector = ttk.Combobox(toolbar, state="readonly", width=24)
        self.target_selector.pack(side="left", padx=(8, 12))
        ttk.Label(toolbar, text="Тип связи").pack(side="left")
        self.relation_var = tk.StringVar(value="Связь")
        ttk.Entry(toolbar, textvariable=self.relation_var, width=16).pack(side="left", padx=(8, 12))

        ttk.Button(toolbar, text="+ Добавить связь", style="Accent.TButton", command=self.add_link).pack(side="left")
        ttk.Button(toolbar, text="Удалить последнюю", style="Danger.TButton", command=self.remove_last_link).pack(side="left", padx=8)

        self.graph_canvas = tk.Canvas(
            frame,
            bg="#11151b",
            highlightthickness=1,
            highlightbackground=self.colors["border"],
        )
        self.graph_canvas.pack(fill="both", expand=True)

    def _build_settings_page(self):
        frame = ttk.Frame(self.page_container, style="Content.TFrame")
        self.pages["Настройки"] = frame

        card = ttk.Frame(frame, style="Card.TFrame")
        card.pack(fill="both", expand=False, padx=8, pady=8)

        ttk.Label(card, text="Тема интерфейса").grid(row=0, column=0, sticky="w", padx=14, pady=(14, 6))
        self.theme_var = tk.StringVar(value=self.store.settings.get("theme", "Темная"))
        theme_combo = ttk.Combobox(card, textvariable=self.theme_var, values=["Темная", "Светлая"], state="readonly")
        theme_combo.grid(row=0, column=1, sticky="ew", padx=14, pady=(14, 6))

        ttk.Label(card, text="Мир по умолчанию").grid(row=1, column=0, sticky="w", padx=14, pady=6)
        self.default_world_var = tk.StringVar()
        self.default_world_combo = ttk.Combobox(card, textvariable=self.default_world_var, state="readonly")
        self.default_world_combo.grid(row=1, column=1, sticky="ew", padx=14, pady=6)

        ttk.Button(card, text="Сохранить настройки", style="Accent.TButton", command=self.save_settings).grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(10, 14)
        )

        card.columnconfigure(1, weight=1)

    def refresh_all_views(self):
        self.refresh_world_grid()
        self.refresh_world_selectors()
        self.refresh_cards_list()
        self.draw_graph()
        self.refresh_settings()

    def create_world(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Новый мир")
        dialog.geometry("470x330")
        dialog.configure(bg=self.colors["panel"])
        dialog.transient(self.root)
        dialog.grab_set()

        name_var = tk.StringVar()
        image_var = tk.StringVar()

        ttk.Label(dialog, text="Название мира").pack(anchor="w", padx=18, pady=(18, 4))
        ttk.Entry(dialog, textvariable=name_var).pack(fill="x", padx=18)

        ttk.Label(dialog, text="Описание").pack(anchor="w", padx=18, pady=(10, 4))
        description_text = tk.Text(
            dialog,
            height=6,
            bg="#1e2430",
            fg=self.colors["text"],
            insertbackground=self.colors["text"],
            highlightthickness=0,
        )
        description_text.pack(fill="both", padx=18, pady=(0, 6), expand=True)

        image_frame = ttk.Frame(dialog)
        image_frame.pack(fill="x", padx=18, pady=(6, 0))
        ttk.Entry(image_frame, textvariable=image_var).pack(side="left", fill="x", expand=True)
        ttk.Button(image_frame, text="Выбрать картинку", command=lambda: self.select_image_file(image_var)).pack(side="left", padx=8)

        def on_save():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Пустое имя", "Введите название мира")
                return
            world = World(
                id=self.store.next_id("world"),
                name=name,
                description=description_text.get("1.0", "end").strip(),
                image_path=image_var.get().strip(),
            )
            self.store.worlds[world.id] = world
            self.store.save()
            self.current_world_id = world.id
            dialog.destroy()
            self.refresh_all_views()

        ttk.Button(dialog, text="Создать", style="Accent.TButton", command=on_save).pack(fill="x", padx=18, pady=(12, 18))

    def select_image_file(self, target_var: tk.StringVar):
        path = filedialog.askopenfilename(
            title="Выбор изображения",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("Все файлы", "*.*")],
        )
        if path:
            target_var.set(path)

    def refresh_world_grid(self):
        for widget in self.world_card_frame_refs:
            widget.destroy()
        self.world_card_frame_refs.clear()

        worlds = list(self.store.worlds.values())
        if not worlds:
            label = ttk.Label(
                self.storage_grid_frame,
                text="Пока нет миров. Нажмите «Новый мир», чтобы начать собирать хранилище.",
                style="Subtitle.TLabel",
            )
            label.grid(row=0, column=0, padx=10, pady=20, sticky="w")
            self.world_card_frame_refs.append(label)
            return

        columns = 3
        for idx, world in enumerate(worlds):
            row = idx // columns
            col = idx % columns

            tile = ttk.Frame(self.storage_grid_frame, style="Card.TFrame")
            tile.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
            tile.configure(padding=12)

            preview = tk.Canvas(
                tile,
                width=280,
                height=120,
                bg="#131822",
                highlightthickness=1,
                highlightbackground=self.colors["border"],
            )
            preview.pack(fill="x")
            image_label = os.path.basename(world.image_path) if world.image_path else "Картинка не выбрана"
            preview.create_text(140, 50, text=image_label[:38], fill=self.colors["text_soft"], font=("Segoe UI", 9))
            preview.create_text(140, 78, text="Нажмите, чтобы открыть мир", fill=self.colors["accent"], font=("Segoe UI", 9, "bold"))

            ttk.Label(tile, text=world.name, font=("Segoe UI", 12, "bold"), background=self.colors["panel_alt"]).pack(anchor="w", pady=(8, 4))
            desc = world.description[:100] + ("…" if len(world.description) > 100 else "")
            ttk.Label(tile, text=desc or "Без описания", background=self.colors["panel_alt"], foreground=self.colors["text_soft"], wraplength=260).pack(anchor="w")

            for clickable in (tile, preview):
                clickable.bind("<Button-1>", lambda _, w_id=world.id: self.open_world(w_id))

            self.world_card_frame_refs.append(tile)

        for c in range(columns):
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
        self._world_combo_map = {w.id: f"{w.name} ({w.id})" for w in worlds}

        self.world_selector["values"] = options
        self.default_world_combo["values"] = ["(не выбрано)"] + options

        if worlds and not self.current_world_id:
            self.current_world_id = self.store.settings.get("default_world") or worlds[0].id

        if self.current_world_id and self.current_world_id in self._world_combo_map:
            self.world_selector.set(self._world_combo_map[self.current_world_id])

        cards_options = [f"{c.title} ({c.id})" for c in self.store.cards.values()]
        self._card_combo_map = {c.id: f"{c.title} ({c.id})" for c in self.store.cards.values()}
        self.source_selector["values"] = cards_options
        self.target_selector["values"] = cards_options

    def on_world_selected(self):
        selected = self.world_selector.get()
        for world_id, text in self._world_combo_map.items():
            if text == selected:
                self.current_world_id = world_id
                break
        self.refresh_cards_list()

    def create_card(self):
        if not self.current_world_id:
            messagebox.showwarning("Нет мира", "Сначала выберите мир на вкладке карточек.")
            return
        card = Card(id=self.store.next_id("card"), world_id=self.current_world_id, title="Новая карточка")
        self.store.cards[card.id] = card
        self.store.save()
        self.current_card_id = card.id
        self.refresh_all_views()

    def _filtered_cards(self) -> List[Card]:
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        cards = [c for c in self.store.cards.values() if (not self.current_world_id or c.world_id == self.current_world_id)]
        if not query:
            return sorted(cards, key=lambda c: c.title.lower())
        filtered = []
        for card in cards:
            searchable = " ".join([card.title, card.content, ",".join(card.tags)]).lower()
            if query in searchable:
                filtered.append(card)
        return sorted(filtered, key=lambda c: c.title.lower())

    def refresh_cards_list(self):
        if not hasattr(self, "cards_list"):
            return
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
        self.card_content_text.delete("1.0", "end")
        self.card_content_text.insert("1.0", card.content)

    def save_card_from_editor(self):
        if not self.current_card_id or self.current_card_id not in self.store.cards:
            messagebox.showwarning("Карточка не выбрана", "Выберите карточку слева или создайте новую.")
            return
        title = self.card_title_var.get().strip()
        if not title:
            messagebox.showwarning("Пустой заголовок", "Название карточки обязательно.")
            return

        tags = [t.strip() for t in self.card_tags_var.get().split(",") if t.strip()]
        card = self.store.cards[self.current_card_id]
        card.title = title
        card.tags = sorted(set(tags), key=lambda x: x.lower())
        card.content = self.card_content_text.get("1.0", "end").strip()

        self.store.save()
        self.refresh_all_views()

    def delete_selected_card(self):
        if not self.current_card_id:
            messagebox.showwarning("Нет карточки", "Выберите карточку, которую хотите удалить.")
            return
        card_id = self.current_card_id
        self.store.cards.pop(card_id, None)
        self.store.links = [l for l in self.store.links if l.source_card_id != card_id and l.target_card_id != card_id]
        self.current_card_id = None
        self.store.save()
        self.refresh_all_views()

    def add_link(self):
        source = self.source_selector.get()
        target = self.target_selector.get()
        relation = self.relation_var.get().strip() or "Связь"

        source_id = next((cid for cid, text in self._card_combo_map.items() if text == source), None)
        target_id = next((cid for cid, text in self._card_combo_map.items() if text == target), None)

        if not source_id or not target_id:
            messagebox.showwarning("Неполные данные", "Выберите и источник, и цель связи.")
            return
        if source_id == target_id:
            messagebox.showwarning("Ошибка", "Нельзя связать карточку саму с собой.")
            return

        self.store.links.append(Link(source_card_id=source_id, target_card_id=target_id, relation=relation))
        self.store.save()
        self.draw_graph()

    def remove_last_link(self):
        if not self.store.links:
            return
        self.store.links.pop()
        self.store.save()
        self.draw_graph()

    def draw_graph(self):
        if not hasattr(self, "graph_canvas"):
            return
        self.graph_canvas.delete("all")

        cards = list(self.store.cards.values())
        if not cards:
            self.graph_canvas.create_text(300, 120, text="Нет карточек для отображения древа.", fill=self.colors["text_soft"], anchor="w")
            return

        width = max(self.graph_canvas.winfo_width(), 900)
        height = max(self.graph_canvas.winfo_height(), 520)
        cx, cy = width / 2, height / 2
        radius = min(width, height) * 0.34
        positions = {}

        for idx, card in enumerate(cards):
            angle = (2 * math.pi * idx) / max(1, len(cards))
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            positions[card.id] = (x, y)

        for link in self.store.links:
            if link.source_card_id in positions and link.target_card_id in positions:
                x1, y1 = positions[link.source_card_id]
                x2, y2 = positions[link.target_card_id]
                self.graph_canvas.create_line(x1, y1, x2, y2, fill="#7ea2f5", width=2, smooth=True)
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                self.graph_canvas.create_text(mx, my - 8, text=link.relation, fill="#b5c8ff", font=("Segoe UI", 8))

        for card in cards:
            x, y = positions[card.id]
            world = self.store.worlds.get(card.world_id)
            world_label = world.name if world else "Мир"
            self.graph_canvas.create_oval(x - 56, y - 32, x + 56, y + 32, fill="#28334a", outline="#4f8cff", width=2)
            self.graph_canvas.create_text(x, y - 8, text=card.title[:14], fill="white", font=("Segoe UI", 9, "bold"))
            self.graph_canvas.create_text(x, y + 10, text=world_label[:14], fill="#9fb6e9", font=("Segoe UI", 8))

    def remove_selected_world(self):
        if not self.current_world_id:
            messagebox.showwarning("Нет выбора", "Выберите мир для удаления.")
            return
        self.store.delete_world(self.current_world_id)
        self.current_world_id = None
        self.store.save()
        self.refresh_all_views()

    def save_settings(self):
        default_world_text = self.default_world_var.get()
        default_world_id = ""
        for world_id, label in self._world_combo_map.items():
            if label == default_world_text:
                default_world_id = world_id
                break

        self.store.settings["theme"] = self.theme_var.get() or "Темная"
        self.store.settings["default_world"] = default_world_id
        self.store.save()
        messagebox.showinfo("Настройки", "Настройки сохранены.")

    def refresh_settings(self):
        theme = self.store.settings.get("theme", "Темная")
        self.theme_var.set(theme)
        default_world_id = self.store.settings.get("default_world", "")

        if default_world_id and default_world_id in self._world_combo_map:
            self.default_world_var.set(self._world_combo_map[default_world_id])
        else:
            self.default_world_var.set("(не выбрано)")


def main():
    root = tk.Tk()
    app = WorldVaultApp(root)
    app.draw_graph()
    root.mainloop()


if __name__ == "__main__":
    main()
