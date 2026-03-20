"""
Student Productivity Hub - Mobile App
Run on Android/iOS using Flet
Install: pip install flet
"""

import flet as ft
import sqlite3
import json
from datetime import datetime, date, timedelta
import re
import random
import threading
import time

class StudentHubApp:
    def __init__(self):
        # Database attributes
        self.conn: sqlite3.Connection = None # type: ignore
        self.cursor: sqlite3.Cursor = None # type: ignore
        
        # UI & Navigation
        self.page: ft.Page = None # type: ignore
        self.nav_rail: ft.NavigationRail = None # type: ignore
        
        # Timer attributes
        self.timer_running: bool = False
        self.timer_seconds: int = 25 * 60
        self.timer_task: threading.Thread = None # type: ignore
        self.timer_text: ft.Text = None # type: ignore
        self.timer_button: ft.ElevatedButton = None # type: ignore
        
        # Cache / State
        self.last_event_check: str = ""
        
        # Game State
        self.turn: str = "X"
        self.board: list = [""] * 9
        self.game_display: ft.Text = None # type: ignore
        self.buttons: list[ft.ElevatedButton] = []
        self.load_notes: callable = None # type: ignore
        self.content_area: ft.Container = None # type: ignore
        
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database"""
        self.conn = sqlite3.connect('student_hub.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        
        # Notes table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT,
                category TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tasks table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                priority TEXT DEFAULT 'medium'
            )
        ''')
        
        # Events table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT,
                description TEXT
            )
        ''')
        
        # Flashcards table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                correct_count INTEGER DEFAULT 0,
                wrong_count INTEGER DEFAULT 0
            )
        ''')
        
        # New table: Code snippets
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS snippets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                code TEXT NOT NULL,
                language TEXT DEFAULT 'python',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
    
    def main(self, page: ft.Page):
        self.page = page
        page.title = "Student Hub"
        page.theme_mode = ft.ThemeMode.DARK
        page.window_width = 400
        page.window_height = 800
        page.padding = 0
        
        # Add side navigation for more space or bottom nav for mobile feel
        def on_nav_change(e):
            # Update content based on selected tab
            idx = e.control.selected_index
            if idx == 0:
                content_area.content = self.create_home(page)
            elif idx == 1:
                content_area.content = self.create_calculator()
            elif idx == 2:
                content_area.content = self.create_notes(page)
            elif idx == 3:
                content_area.content = self.create_todo(page)
            elif idx == 4:
                content_area.content = self.create_calendar(page)
            elif idx == 5:
                content_area.content = self.create_flashcards(page)
            elif idx == 6:
                content_area.content = self.create_pomodoro(page)
            elif idx == 7:
                content_area.content = self.create_code_editor(page)
            elif idx == 8:
                content_area.content = self.create_game(page)
            
            page.update()
        
        # We can use a NavigationBar for mobile feel or Rail if many items
        # Let's use a Rail but maybe more compact or a Grid on Home
        
        self.nav_rail = ft.NavigationRail(
            selected_index=0,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=70,
            min_extended_width=400,
            group_alignment=-0.9,
            destinations=[
                ft.NavigationRailDestination(icon=ft.icons.HOME, label="Home"),
                ft.NavigationRailDestination(icon=ft.icons.CALCULATE, label="Calc"),
                ft.NavigationRailDestination(icon=ft.icons.NOTE_ALT, label="Notes"),
                ft.NavigationRailDestination(icon=ft.icons.CHECKLIST, label="Tasks"),
                ft.NavigationRailDestination(icon=ft.icons.CALENDAR_MONTH, label="Cal"),
                ft.NavigationRailDestination(icon=ft.icons.SCHOOL, label="Study"),
                ft.NavigationRailDestination(icon=ft.icons.TIMER, label="Pomo"),
                ft.NavigationRailDestination(icon=ft.icons.CODE, label="Code"),
                ft.NavigationRailDestination(icon=ft.icons.GAMES, label="Game"),
            ],
            on_change=on_nav_change,
        )
        
        # Content area
        content_area = ft.Container(
            content=self.create_home(page),
            expand=True,
            padding=10
        )
        
        # Container for navigation
        self.content_area = content_area

        # Main layout
        page.add(
            ft.Row(
                [
                    self.nav_rail,
                    ft.VerticalDivider(width=1),
                    content_area,
                ],
                expand=True,
            )
        )
        
        # Start background heartbeat AFTER UI is added
        threading.Thread(target=self.heartbeat, daemon=True).start()
    
    def create_home(self, page):
        """Home screen with dashboard"""
        # Get stats
        self.cursor.execute("SELECT COUNT(*) FROM tasks WHERE completed=0")
        pending_tasks = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT COUNT(*) FROM notes")
        total_notes = self.cursor.fetchone()[0]
        
        self.cursor.execute("SELECT COUNT(*) FROM flashcards")
        total_cards = self.cursor.fetchone()[0]

        self.cursor.execute("SELECT COUNT(*) FROM snippets")
        total_snippets = self.cursor.fetchone()[0]
        
        return ft.Column(
            [
                ft.Row([
                    ft.Text("Student Hub", size=32, weight=ft.FontWeight.BOLD),
                    ft.IconButton(ft.icons.BRIGHTNESS_4, on_click=self.toggle_theme)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Text(f"📅 {datetime.now().strftime('%A, %B %d, %Y')}"),
                ft.Text(f"⏰ {datetime.now().strftime('%I:%M %p')}"),
                ft.Divider(),
                ft.Text("Quick Stats", size=20, weight=ft.FontWeight.BOLD),
                ft.GridView(
                    expand=1,
                    runs_count=2,
                    max_extent=150,
                    child_aspect_ratio=1.0,
                    spacing=10,
                    run_spacing=10,
                    controls=[
                        self.stat_card("📝", "Notes", str(total_notes)),
                        self.stat_card("✅", "Tasks", str(pending_tasks)),
                        self.stat_card("📇", "Cards", str(total_cards)),
                        self.stat_card("💻", "Snippets", str(total_snippets)),
                    ],
                ),
                ft.Divider(),
                ft.Text("Quick Actions", size=20, weight=ft.FontWeight.BOLD),
                ft.Row([
                    ft.ElevatedButton("📝 New Note", on_click=lambda e: self.new_note_dialog(page), expand=True),
                    ft.ElevatedButton("✅ Add Task", on_click=lambda e: self.new_task_dialog(page), expand=True),
                ]),
                ft.Row([
                    ft.ElevatedButton("📇 Study", on_click=lambda e: self.go_to_nav(5), expand=True),
                    ft.ElevatedButton("🧮 Calculator", on_click=lambda e: self.go_to_nav(1), expand=True),
                ]),
                ft.Row([
                    ft.ElevatedButton("📤 Export Data", on_click=self.export_data, expand=True),
                    ft.ElevatedButton("📥 Import Data", on_click=self.import_data, expand=True),
                ]),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

    def stat_card(self, icon, label, val):
        return ft.Card(
            content=ft.Container(
                content=ft.Column([
                    ft.Text(icon, size=40),
                    ft.Text(label, size=16),
                    ft.Text(val, size=24, weight=ft.FontWeight.BOLD),
                ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
            ),
        )

    def go_to_nav(self, index):
        self.nav_rail.selected_index = index
        self.nav_rail.on_change(ft.ControlEvent(target="", name="", data=str(index), control=self.nav_rail, page=self.page))
        self.page.update()

    def create_calculator(self):
        """Scientific calculator"""
        expression = ft.TextField(read_only=True, text_align=ft.TextAlign.RIGHT, expand=True)
        result = ft.Text(size=24, text_align=ft.TextAlign.RIGHT)
        
        def on_button_click(e):
            value = e.control.data
            if value == "=":
                try:
                    # Evaluate expression safely
                    expr = expression.value
                    # Replace special operators
                    expr = expr.replace("×", "*").replace("÷", "/")
                    result.value = f"= {eval(expr)}"
                    expression.value = str(eval(expr))
                except:
                    result.value = "Error"
            elif value == "C":
                expression.value = ""
                result.value = ""
            elif value == "⌫":
                expression.value = expression.value[:-1]
                result.value = ""
            else:
                expression.value += value
                result.value = ""
            expression.update()
            result.update()
        
        buttons = [
            ["7", "8", "9", "÷"],
            ["4", "5", "6", "×"],
            ["1", "2", "3", "-"],
            ["0", ".", "=", "+"],
            ["C", "⌫", "(", ")"],
        ]
        
        grid = ft.Column([
            ft.Row([expression], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([result], alignment=ft.MainAxisAlignment.END),
            *[
                ft.Row([
                    ft.ElevatedButton(
                        text=btn, 
                        data=btn, 
                        on_click=on_button_click,
                        expand=True,
                        height=60
                    ) for btn in row
                ]) for row in buttons
            ]
        ])
        
        return ft.Container(
            content=grid,
            padding=20,
            expand=True,
        )
    
    def create_notes(self, page):
        """Note taking app"""
        notes_list = ft.ListView(expand=True, spacing=10)
        
        def load_notes():
            notes_list.controls.clear()
            self.cursor.execute("SELECT id, title, content, created_at FROM notes ORDER BY created_at DESC")
            for note in self.cursor.fetchall():
                notes_list.controls.append(
                    ft.Card(
                        content=ft.Container(
                            content=ft.Column([
                                ft.Text(note[1], weight=ft.FontWeight.BOLD, size=18),
                                ft.Text(note[2][:100] + "..." if len(note[2]) > 100 else note[2]),
                                ft.Row([
                                    ft.Text(note[3], size=12, color=ft.colors.GREY),
                                    ft.IconButton(ft.icons.DELETE, icon_size=18, on_click=lambda e, id=note[0]: self.delete_note(id, load_notes))
                                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                            ]),
                            padding=10,
                            on_click=lambda e, id=note[0]: self.edit_note_dialog(page, id, load_notes),
                        ),
                    )
                )
            page.update()
        
        self.load_notes = load_notes # Store reference for dialogs
        load_notes()
        
        return ft.Column([
            ft.Row([
                ft.Text("My Notes", size=24, weight=ft.FontWeight.BOLD),
                ft.IconButton(ft.icons.ADD, icon_size=30, on_click=lambda e: self.new_note_dialog(page, load_notes)),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            notes_list,
        ], expand=True)
    
    def create_todo(self, page):
        """Todo list with priorities"""
        tasks_list = ft.ListView(expand=True, spacing=10)
        filter_dd = ft.Dropdown(
            label="Filter",
            options=[
                ft.dropdown.Option("all", "All Tasks"),
                ft.dropdown.Option("active", "Active"),
                ft.dropdown.Option("completed", "Completed"),
            ],
            value="all",
            on_change=lambda e: load_tasks()
        )
        
        def load_tasks():
            tasks_list.controls.clear()
            query = "SELECT id, title, completed, priority FROM tasks"
            if filter_dd.value == "active":
                query += " WHERE completed = 0"
            elif filter_dd.value == "completed":
                query += " WHERE completed = 1"
            query += " ORDER BY completed, priority DESC"
            
            self.cursor.execute(query)
            
            colors = {"high": ft.colors.RED, "medium": ft.colors.ORANGE, "low": ft.colors.GREEN}
            
            for task in self.cursor.fetchall():
                task_item = ft.Row([
                    ft.Checkbox(
                        value=bool(task[2]),
                        on_change=lambda e, id=task[0]: self.toggle_task(id, e.control.value),
                    ),
                    ft.Text(task[1], expand=True, 
                           color=colors.get(task[3], ft.colors.WHITE),
                           size=16),
                    ft.IconButton(
                        ft.icons.DELETE,
                        icon_size=20,
                        on_click=lambda e, id=task[0]: self.delete_task(id, load_tasks),
                    ),
                ])
                tasks_list.controls.append(task_item)
            page.update()
        
        load_tasks()
        
        return ft.Column([
            ft.Row([
                ft.Text("Todo List", size=24, weight=ft.FontWeight.BOLD),
                ft.IconButton(ft.icons.ADD, icon_size=30, on_click=lambda e: self.new_task_dialog(page, load_tasks)),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            filter_dd,
            tasks_list,
        ], expand=True)
    
    def create_calendar(self, page):
        """Calendar with events"""
        current_date = date.today()
        
        def show_month(year, month):
            calendar_grid = ft.GridView(expand=True, runs_count=7, max_extent=50)
            for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
                calendar_grid.controls.append(ft.Text(day, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER))
            
            first_day = date(year, month, 1)
            start_weekday = first_day.weekday()
            for _ in range(start_weekday):
                calendar_grid.controls.append(ft.Container())
            
            # Days in month
            if month == 12:
                next_month_start = date(year + 1, 1, 1)
            else:
                next_month_start = date(year, month + 1, 1)
            days_in_month = (next_month_start - first_day).days
            
            # Get days with events
            self.cursor.execute("SELECT DISTINCT event_date FROM events WHERE event_date LIKE ?", (f"{year}-{month}-%",))
            event_days = [int(row[0].split("-")[-1]) for row in self.cursor.fetchall()]

            for day in range(1, days_in_month + 1):
                has_event = day in event_days
                day_button = ft.ElevatedButton(
                    text=str(day),
                    on_click=lambda e, d=day: self.add_event_dialog(page, year, month, d),
                    width=40,
                    height=40,
                    style=ft.ButtonStyle(
                        color=ft.colors.CYAN if has_event else None,
                        bgcolor=ft.colors.SURFACE_VARIANT if has_event else None
                    )
                )
                calendar_grid.controls.append(day_button)
            return calendar_grid
        
        month_label = ft.Text(f"{current_date.strftime('%B %Y')}", size=20, weight=ft.FontWeight.BOLD)
        calendar_view = ft.Container(content=show_month(current_date.year, current_date.month), expand=True)
        
        def change_month(delta):
            nonlocal current_date
            # Simple month delta
            new_month = current_date.month + delta
            new_year = current_date.year
            if new_month > 12:
                new_month = 1
                new_year += 1
            elif new_month < 1:
                new_month = 12
                new_year -= 1
            current_date = date(new_year, new_month, 1)
            month_label.value = f"{current_date.strftime('%B %Y')}"
            calendar_view.content = show_month(current_date.year, current_date.month)
            page.update()
        
        return ft.Column([
            ft.Row([
                ft.IconButton(ft.icons.CHEVRON_LEFT, on_click=lambda e: change_month(-1)),
                month_label,
                ft.IconButton(ft.icons.CHEVRON_RIGHT, on_click=lambda e: change_month(1)),
            ], alignment=ft.MainAxisAlignment.CENTER),
            calendar_view,
        ], expand=True)
    
    def create_flashcards(self, page):
        """Study flashcards"""
        current_card_index = [0]
        cards = []
        
        def load_cards():
            nonlocal cards
            self.cursor.execute("SELECT id, question, answer FROM flashcards")
            cards = self.cursor.fetchall()
            if cards:
                show_card(current_card_index[0])
            else:
                card_display.content = ft.Text("No flashcards yet!", size=16)
            page.update()
        
        def show_card(index):
            if 0 <= index < len(cards):
                card_id, question, answer = cards[index]
                card_display.content = ft.Card(
                    content=ft.Container(
                        content=ft.Column([
                            ft.Text(question, size=20, weight=ft.FontWeight.BOLD),
                            ft.Divider(),
                            ft.Text("Tap to reveal answer", color=ft.colors.GREY),
                        ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=40,
                        height=300,
                    ),
                    on_click=lambda e: show_answer(card_id, question, answer),
                )
            page.update()
        
        def show_answer(card_id, question, answer):
            card_display.content = ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Text(question, size=20, weight=ft.FontWeight.BOLD),
                        ft.Divider(),
                        ft.Text(answer, size=18),
                        ft.Row([
                            ft.ElevatedButton("Easy", on_click=lambda e: rate_card(card_id, "easy")),
                            ft.ElevatedButton("Hard", on_click=lambda e: rate_card(card_id, "hard")),
                        ], alignment=ft.MainAxisAlignment.CENTER),
                    ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=40,
                    height=300,
                ),
            )
            page.update()
        
        def rate_card(card_id, rating):
            column = "correct_count" if rating == "easy" else "wrong_count"
            self.cursor.execute(f"UPDATE flashcards SET {column} = {column} + 1 WHERE id = ?", (card_id,))
            self.conn.commit()
            current_card_index[0] = (current_card_index[0] + 1) % len(cards) if cards else 0
            load_cards()
        
        card_display = ft.Container(expand=True, alignment=ft.alignment.center)
        load_cards()
        
        return ft.Column([
            ft.Row([
                ft.Text("Flashcards", size=24, weight=ft.FontWeight.BOLD),
                ft.IconButton(ft.icons.ADD, icon_size=30, on_click=lambda e: self.add_flashcard_dialog(page, load_cards)),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            card_display,
            ft.Row([
                ft.IconButton(ft.icons.ARROW_BACK, on_click=lambda e: self.nav_card(-1, current_card_index, cards, show_card)),
                ft.IconButton(ft.icons.ARROW_FORWARD, on_click=lambda e: self.nav_card(1, current_card_index, cards, show_card)),
            ], alignment=ft.MainAxisAlignment.CENTER),
        ], expand=True)

    def nav_card(self, delta, index, cards, show_func):
        if cards:
            index[0] = (index[0] + delta) % len(cards)
            show_func(index[0])

    def create_pomodoro(self, page):
        """Pomodoro Timer"""
        self.timer_text = ft.Text("25:00", size=60, weight=ft.FontWeight.BOLD)
        self.timer_button = ft.ElevatedButton("Start", on_click=self.toggle_timer, icon=ft.icons.PLAY_ARROW)
        
        def set_time(minutes):
            self.stop_timer()
            self.timer_seconds = minutes * 60
            self.update_timer_display()
            page.update()

        return ft.Column([
            ft.Text("Pomodoro Timer", size=24, weight=ft.FontWeight.BOLD),
            ft.Container(height=20),
            self.timer_text,
            ft.Row([
                self.timer_button,
                ft.ElevatedButton("Reset", on_click=lambda e: set_time(25), icon=ft.icons.RESTART_ALT),
            ], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([
                ft.TextButton("Work (25m)", on_click=lambda e: set_time(25)),
                ft.TextButton("Short Break (5m)", on_click=lambda e: set_time(5)),
                ft.TextButton("Long Break (15m)", on_click=lambda e: set_time(15)),
            ], alignment=ft.MainAxisAlignment.CENTER),
            ft.Divider(),
            ft.Text("Stay focused and productive!", color=ft.colors.GREY),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)

    def toggle_timer(self, e):
        if self.timer_running:
            self.stop_timer()
        else:
            self.start_timer()

    def start_timer(self):
        self.timer_running = True
        self.timer_button.text = "Pause"
        self.timer_button.icon = ft.icons.PAUSE
        self.timer_task = threading.Thread(target=self.run_timer, daemon=True)
        self.timer_task.start()
        self.page.update()

    def stop_timer(self):
        self.timer_running = False
        self.timer_button.text = "Start"
        self.timer_button.icon = ft.icons.PLAY_ARROW
        self.page.update()

    def run_timer(self):
        while self.timer_running and self.timer_seconds > 0:
            time.sleep(1)
            if self.timer_running:
                self.timer_seconds -= 1
                self.update_timer_display()
                self.page.update()
        
        if self.timer_seconds == 0:
            self.timer_running = False
            self.timer_button.text = "Start"
            self.timer_button.icon = ft.icons.PLAY_ARROW
            self.page.snack_bar = ft.SnackBar(ft.Text("Time is up! Take a break."), open=True)
            self.page.update()

    def update_timer_display(self):
        mins, secs = divmod(self.timer_seconds, 60)
        self.timer_text.value = f"{mins:02d}:{secs:02d}"

    def create_code_editor(self, page):
        """Python Code Editor"""
        code_input = ft.TextField(
            multiline=True, 
            expand=True, 
            text_style=ft.TextStyle(font_family="monospace"),
            hint_text="Write your Python code here...",
        )
        snippet_name = ft.TextField(label="Snippet Name", expand=True)
        snippets_list = ft.ListView(expand=True, spacing=5)

        def load_snippets():
            snippets_list.controls.clear()
            self.cursor.execute("SELECT id, title, code FROM snippets ORDER BY created_at DESC")
            for s in self.cursor.fetchall():
                snippets_list.controls.append(
                    ft.ListTile(
                        title=ft.Text(s[1]),
                        on_click=lambda e, code=s[2], name=s[1]: load_into_editor(code, name),
                        trailing=ft.IconButton(ft.icons.DELETE, on_click=lambda e, sid=s[0]: delete_snippet(sid))
                    )
                )
            page.update()

        def load_into_editor(code, name):
            code_input.value = code
            snippet_name.value = name
            page.update()

        def save_snippet(e):
            if snippet_name.value and code_input.value:
                self.cursor.execute(
                    "INSERT INTO snippets (title, code) VALUES (?, ?)",
                    (snippet_name.value, code_input.value)
                )
                self.conn.commit()
                load_snippets()
                page.snack_bar = ft.SnackBar(ft.Text("Snippet saved!"), open=True)
                page.update()

        def delete_snippet(sid):
            self.cursor.execute("DELETE FROM snippets WHERE id=?", (sid,))
            self.conn.commit()
            load_snippets()

        load_snippets()

        return ft.Row([
            ft.Column([
                ft.Text("Saved Snippets", size=18, weight=ft.FontWeight.BOLD),
                snippets_list,
            ], width=200),
            ft.VerticalDivider(width=1),
            ft.Column([
                ft.Row([
                    snippet_name,
                    ft.ElevatedButton("Save", icon=ft.icons.SAVE, on_click=save_snippet),
                ]),
                code_input,
            ], expand=True)
        ], expand=True)

    def create_game(self, page):
        """Tic-Tac-Toe Game"""
        self.turn = "X"
        self.board = [""] * 9
        self.game_display = ft.Text("Turn: X", size=20, weight=ft.FontWeight.BOLD)
        self.buttons = []

        def check_winner():
            win_patterns = [
                (0,1,2), (3,4,5), (6,7,8), # Rows
                (0,3,6), (1,4,7), (2,5,8), # Cols
                (0,4,8), (2,4,6)           # Diagonals
            ]
            for p in win_patterns:
                if self.board[p[0]] == self.board[p[1]] == self.board[p[2]] != "":
                    return self.board[p[0]]
            if "" not in self.board:
                return "Draw"
            return None

        def on_click(idx):
            if self.board[idx] == "" and not check_winner():
                self.board[idx] = self.turn
                self.buttons[idx].text = self.turn
                self.buttons[idx].disabled = True
                
                winner = check_winner()
                if winner:
                    if winner == "Draw":
                        self.game_display.value = "It's a Draw!"
                    else:
                        self.game_display.value = f"Winner: {winner}!"
                        # Disable all buttons
                        for btn in self.buttons: btn.disabled = True
                else:
                    self.turn = "O" if self.turn == "X" else "X"
                    self.game_display.value = f"Turn: {self.turn}"
                
                page.update()

        def reset_game(e):
            self.turn = "X"
            self.board = [""] * 9
            self.game_display.value = "Turn: X"
            for btn in self.buttons:
                btn.text = ""
                btn.disabled = False
            page.update()

        self.buttons = [
            ft.ElevatedButton(
                "", 
                on_click=lambda e, i=i: on_click(i),
                width=80, 
                height=80,
                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
            ) for i in range(9)
        ]

        grid = ft.Column([
            ft.Row(self.buttons[0:3], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row(self.buttons[3:6], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row(self.buttons[6:9], alignment=ft.MainAxisAlignment.CENTER),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)

        return ft.Column([
            ft.Text("Tic-Tac-Toe", size=24, weight=ft.FontWeight.BOLD),
            self.game_display,
            ft.Container(height=20),
            grid,
            ft.Container(height=20),
            ft.ElevatedButton("Reset Game", icon=ft.icons.RESTART_ALT, on_click=reset_game),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True)

    # Dialogs & Logic
    def toggle_theme(self, e):
        self.page.theme_mode = ft.ThemeMode.LIGHT if self.page.theme_mode == ft.ThemeMode.DARK else ft.ThemeMode.DARK
        self.page.update()

    def delete_note(self, id, callback):
        self.cursor.execute("DELETE FROM notes WHERE id=?", (id,))
        self.conn.commit()
        callback()

    def new_note_dialog(self, page, callback=None):
        title_f = ft.TextField(label="Title")
        cont_f = ft.TextField(label="Content", multiline=True, min_lines=5)
        def save(e):
            if title_f.value:
                self.cursor.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (title_f.value, cont_f.value))
                self.conn.commit()
                page.dialog.open = False
                page.update()
                if callback: callback()
        page.dialog = ft.AlertDialog(title=ft.Text("New Note"), content=ft.Column([title_f, cont_f], width=300), actions=[ft.TextButton("Save", on_click=save)])
        page.dialog.open = True
        page.update()

    def edit_note_dialog(self, page, id, callback=None):
        self.cursor.execute("SELECT title, content FROM notes WHERE id=?", (id,))
        n = self.cursor.fetchone()
        title_f = ft.TextField(label="Title", value=n[0])
        cont_f = ft.TextField(label="Content", value=n[1], multiline=True, min_lines=5)
        def save(e):
            self.cursor.execute("UPDATE notes SET title=?, content=? WHERE id=?", (title_f.value, cont_f.value, id))
            self.conn.commit()
            page.dialog.open = False
            page.update()
            if callback: callback()
        page.dialog = ft.AlertDialog(title=ft.Text("Edit Note"), content=ft.Column([title_f, cont_f], width=300), actions=[ft.TextButton("Update", on_click=save)])
        page.dialog.open = True
        page.update()

    def new_task_dialog(self, page, callback=None):
        title_f = ft.TextField(label="Task")
        prio_d = ft.Dropdown(label="Priority", options=[ft.dropdown.Option("high"), ft.dropdown.Option("medium"), ft.dropdown.Option("low")], value="medium")
        def save(e):
            if title_f.value:
                self.cursor.execute("INSERT INTO tasks (title, priority) VALUES (?, ?)", (title_f.value, prio_d.value))
                self.conn.commit()
                page.dialog.open = False
                page.update()
                if callback: callback()
        page.dialog = ft.AlertDialog(title=ft.Text("New Task"), content=ft.Column([title_f, prio_d], width=300), actions=[ft.TextButton("Save", on_click=save)])
        page.dialog.open = True
        page.update()

    def add_event_dialog(self, page, y, m, d):
        title_f = ft.TextField(label="Title")
        def save(e):
            if title_f.value:
                self.cursor.execute("INSERT INTO events (title, event_date) VALUES (?, ?)", (title_f.value, f"{y}-{m}-{d}"))
                self.conn.commit()
                page.dialog.open = False
                page.snack_bar = ft.SnackBar(ft.Text("Event added!"))
                page.snack_bar.open = True
                page.update()
        page.dialog = ft.AlertDialog(title=ft.Text(f"Add Event {y}-{m}-{d}"), content=title_f, actions=[ft.TextButton("Save", on_click=save)])
        page.dialog.open = True
        page.update()

    def add_flashcard_dialog(self, page, callback=None):
        q_f = ft.TextField(label="Question")
        a_f = ft.TextField(label="Answer")
        def save(e):
            if q_f.value and a_f.value:
                self.cursor.execute("INSERT INTO flashcards (question, answer) VALUES (?, ?)", (q_f.value, a_f.value))
                self.conn.commit()
                page.dialog.open = False
                page.update()
                if callback: callback()
        page.dialog = ft.AlertDialog(title=ft.Text("New Flashcard"), content=ft.Column([q_f, a_f], width=300), actions=[ft.TextButton("Save", on_click=save)])
        page.dialog.open = True
        page.update()

    def toggle_task(self, id, val):
        self.cursor.execute("UPDATE tasks SET completed=? WHERE id=?", (int(val), id))
        self.conn.commit()

    def delete_task(self, id, callback):
        self.cursor.execute("DELETE FROM tasks WHERE id=?", (id,))
        self.conn.commit()
        callback()

    def export_data(self, e):
        # Dump tables to JSON
        data = {}
        tables = ["notes", "tasks", "events", "flashcards", "snippets"]
        for table in tables:
            self.cursor.execute(f"SELECT * FROM {table}")
            columns = [column[0] for column in self.cursor.description]
            data[table] = [dict(zip(columns, row)) for row in self.cursor.fetchall()]
        
        json_str = json.dumps(data, indent=4)
        # For mobile/standalone, we can save to a local file or show in a dialog
        # Here we'll show it in a dialog for the user to copy
        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Export Data (JSON)"),
            content=ft.TextField(value=json_str, multiline=True, read_only=True, min_lines=10),
            actions=[ft.TextButton("Close", on_click=lambda _: setattr(self.page.dialog, 'open', False) or self.page.update())]
        )
        self.page.dialog.open = True
        self.page.update()

    def import_data(self, e):
        import_field = ft.TextField(label="Paste JSON here", multiline=True, min_lines=5)
        
        def do_import(ev):
            try:
                data = json.loads(import_field.value)
                for table, rows in data.items():
                    if rows:
                        # Clear table first (optional but safer for clean import)
                        self.cursor.execute(f"DELETE FROM {table}")
                        columns = rows[0].keys()
                        placeholders = ",".join(["?"] * len(columns))
                        query = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
                        self.cursor.executemany(query, [tuple(r.values()) for r in rows])
                self.conn.commit()
                self.page.dialog.open = False
                self.page.snack_bar = ft.SnackBar(ft.Text("Data imported successfully! Please restart/refresh."), open=True)
                self.page.update()
            except Exception as ex:
                self.page.snack_bar = ft.SnackBar(ft.Text(f"Import failed: {str(ex)}"), open=True)
                self.page.update()

        self.page.dialog = ft.AlertDialog(
            title=ft.Text("Import Data"),
            content=import_field,
            actions=[ft.TextButton("Import", on_click=do_import)]
        )
        self.page.dialog.open = True
        self.page.update()

    def heartbeat(self):
        """Background thread to check for events periodically"""
        while True:
            try:
                # Need to use a new connection for background thread in SQLite
                conn = sqlite3.connect('student_hub.db', check_same_thread=False)
                cursor = conn.cursor()
                now_str = date.today().strftime("%Y-%m-%d")
                if self.last_event_check != now_str:
                    cursor.execute("SELECT title FROM events WHERE event_date = ?", (now_str,))
                    events = cursor.fetchall()
                    if events:
                        evt_titles = ", ".join([e[0] for e in events])
                        if self.page:
                            self.page.snack_bar = ft.SnackBar(ft.Text(f"Today's Events: {evt_titles}"), open=True)
                            self.page.update()
                    self.last_event_check = now_str
                conn.close()
            except:
                pass
            time.sleep(60) # Check every minute

if __name__ == "__main__":
    app = StudentHubApp()
    # Flet 0.27.3 standard app entry
    # Using WEB_BROWSER view to ensure compatibility on all laptops
    ft.app(target=app.main, view=ft.AppView.WEB_BROWSER, port=8550)
