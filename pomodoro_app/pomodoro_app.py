import json
import os
import time
from datetime import datetime, date
from threading import Thread
from tkinter import messagebox
import customtkinter as ctk
import winsound
winsound.Beep(800, 300)   # (frequency, duration)
import math

ctk.set_appearance_mode("dark")  # Default to dark mode
ctk.set_default_color_theme("blue")  # Can be "blue", "green", "dark-blue"

class PomodoroTimer:
    """Main Pomodoro Timer Application"""
    
    def __init__(self):
        # Load settings and statistics
        self.load_settings()
        self.load_statistics()
        
        # Initialize main window
        self.window = ctk.CTk()
        self.window.title("Pomodoro Timer Pro")
        self.window.geometry("1200x700")
        self.window.minsize(1000, 600)
        
        # Timer state variables
        self.is_running = False
        self.is_paused = False
        self.current_time = self.settings["work_duration"] * 60  # in seconds
        self.current_mode = "Work"
        self.pomodoros_completed = 0
        self.cycles_completed = 0
        self.start_time = None
        self.pause_time = None
        
        # Colors for different modes
        self.mode_colors = {
            "Work": "#FF6B6B",      # Coral red
            "Short Break": "#4ECDC4", # Turquoise
            "Long Break": "#45B7D1"   # Sky blue
        }
        
        # Configure grid
        self.window.grid_columnconfigure(0, weight=1)
        self.window.grid_columnconfigure(1, weight=0)
        self.window.grid_columnconfigure(2, weight=1)
        self.window.grid_rowconfigure(0, weight=1)
        
        # Build UI components
        self.create_timer_panel()
        self.create_controls_panel()
        self.create_settings_panel()
        self.create_todo_panel()
        
        # Start the timer update loop
        self.update_timer()
        
    def load_settings(self):
        """Load settings from JSON file or create default settings"""
        default_settings = {
            "work_duration": 25,
            "short_break": 5,
            "long_break": 15,
            "cycles_before_long_break": 4,
            "auto_start": False,
            "sound_file": "sounds/notification.mp3",
            "dark_mode": True
        }
        
        try:
            if os.path.exists("settings.json"):
                with open("settings.json", "r") as f:
                    self.settings = json.load(f)
                    # Ensure all keys exist
                    for key, value in default_settings.items():
                        if key not in self.settings:
                            self.settings[key] = value
            else:
                self.settings = default_settings
                self.save_settings()
        except:
            self.settings = default_settings
            self.save_settings()
    
    def save_settings(self):
        """Save settings to JSON file"""
        with open("settings.json", "w") as f:
            json.dump(self.settings, f, indent=4)
    
    def load_statistics(self):
        """Load statistics from JSON file"""
        today = str(date.today())
        default_stats = {
            "total_pomodoros": 0,
            "daily_stats": {
                today: 0
            },
            "total_work_time": 0  # in minutes
        }
        
        try:
            if os.path.exists("stats.json"):
                with open("stats.json", "r") as f:
                    self.stats = json.load(f)
                    # Initialize today's count if not exists
                    if today not in self.stats["daily_stats"]:
                        self.stats["daily_stats"][today] = 0
            else:
                self.stats = default_stats
                self.save_statistics()
        except:
            self.stats = default_stats
            self.save_statistics()
    
    def save_statistics(self):
        """Save statistics to JSON file"""
        with open("stats.json", "w") as f:
            json.dump(self.stats, f, indent=4)
    
    def update_daily_stats(self):
        """Update daily pomodoro count"""
        today = str(date.today())
        self.stats["daily_stats"][today] = self.stats["daily_stats"].get(today, 0) + 1
        self.stats["total_pomodoros"] += 1
        self.save_statistics()
        
        # Update stats label
        if hasattr(self, 'stats_label'):
            daily_count = self.stats["daily_stats"][today]
            self.stats_label.configure(
                text=f"Today: {daily_count} pomodoros • Total: {self.stats['total_pomodoros']}"
            )
    
    def create_timer_panel(self):
        """Create the main timer display panel"""
        self.timer_frame = ctk.CTkFrame(self.window, corner_radius=20)
        self.timer_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.timer_frame.grid_columnconfigure(0, weight=1)
        self.timer_frame.grid_rowconfigure(0, weight=1)
        self.timer_frame.grid_rowconfigure(1, weight=0)
        
        # Circular progress bar
        self.progress_canvas = ctk.CTkCanvas(
            self.timer_frame, 
            bg=self.timer_frame.cget("fg_color")[1] if ctk.get_appearance_mode() == "Dark" 
            else self.timer_frame.cget("fg_color")[0],
            highlightthickness=0
        )
        self.progress_canvas.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        
        # Timer label
        self.timer_label = ctk.CTkLabel(
            self.timer_frame,
            text=self.format_time(self.current_time),
            font=ctk.CTkFont(size=100, weight="bold")
        )
        self.timer_label.grid(row=0, column=0, padx=20, pady=20)
        
        # Mode label
        self.mode_label = ctk.CTkLabel(
            self.timer_frame,
            text=self.current_mode,
            font=ctk.CTkFont(size=30, weight="bold")
        )
        self.mode_label.grid(row=1, column=0, pady=(0, 20))
        
        # Pomodoros completed label
        self.completed_label = ctk.CTkLabel(
            self.timer_frame,
            text=f"Pomodoros: {self.pomodoros_completed}",
            font=ctk.CTkFont(size=20)
        )
        self.completed_label.grid(row=2, column=0, pady=(0, 20))
    
    def create_controls_panel(self):
        """Create the bottom controls panel"""
        controls_frame = ctk.CTkFrame(self.window, corner_radius=15, height=80)
        controls_frame.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="ew")
        controls_frame.grid_columnconfigure(0, weight=1)
        controls_frame.grid_columnconfigure(1, weight=1)
        controls_frame.grid_columnconfigure(2, weight=1)
        controls_frame.grid_rowconfigure(0, weight=1)
        
        # Start/Pause button
        self.start_button = ctk.CTkButton(
            controls_frame,
            text="Start",
            font=ctk.CTkFont(size=18, weight="bold"),
            height=50,
            corner_radius=25,
            command=self.toggle_timer
        )
        self.start_button.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        
        # Reset button
        self.reset_button = ctk.CTkButton(
            controls_frame,
            text="Reset",
            font=ctk.CTkFont(size=18, weight="bold"),
            height=50,
            corner_radius=25,
            fg_color="#6C757D",
            hover_color="#5A6268",
            command=self.reset_timer
        )
        self.reset_button.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        
        # Skip button
        self.skip_button = ctk.CTkButton(
            controls_frame,
            text="Skip",
            font=ctk.CTkFont(size=18, weight="bold"),
            height=50,
            corner_radius=25,
            fg_color="#FFA726",
            hover_color="#FF9800",
            command=self.skip_session
        )
        self.skip_button.grid(row=0, column=2, padx=20, pady=10, sticky="ew")
    
    def create_settings_panel(self):
        """Create the settings panel on the left"""
        settings_frame = ctk.CTkFrame(self.window, corner_radius=15, width=250)
        settings_frame.grid(row=0, column=1, padx=(0, 10), pady=20, sticky="ns")
        settings_frame.grid_propagate(False)
        
        # Settings title
        title_label = ctk.CTkLabel(
            settings_frame,
            text="Settings",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=(20, 10))
        
        # Work duration
        ctk.CTkLabel(settings_frame, text="Work Duration (min):", 
                    font=ctk.CTkFont(size=14)).pack(pady=(10, 5))
        self.work_slider = ctk.CTkSlider(
            settings_frame,
            from_=5,
            to=60,
            number_of_steps=55,
            command=self.update_work_duration
        )
        self.work_slider.pack(pady=(0, 10), padx=20)
        self.work_slider.set(self.settings["work_duration"])
        self.work_label = ctk.CTkLabel(settings_frame, 
                                      text=f"{self.settings['work_duration']} min")
        self.work_label.pack()
        
        # Short break
        ctk.CTkLabel(settings_frame, text="Short Break (min):", 
                    font=ctk.CTkFont(size=14)).pack(pady=(10, 5))
        self.short_break_slider = ctk.CTkSlider(
            settings_frame,
            from_=1,
            to=15,
            number_of_steps=14,
            command=self.update_short_break
        )
        self.short_break_slider.pack(pady=(0, 10), padx=20)
        self.short_break_slider.set(self.settings["short_break"])
        self.short_break_label = ctk.CTkLabel(settings_frame, 
                                            text=f"{self.settings['short_break']} min")
        self.short_break_label.pack()
        
        # Long break
        ctk.CTkLabel(settings_frame, text="Long Break (min):", 
                    font=ctk.CTkFont(size=14)).pack(pady=(10, 5))
        self.long_break_slider = ctk.CTkSlider(
            settings_frame,
            from_=5,
            to=30,
            number_of_steps=25,
            command=self.update_long_break
        )
        self.long_break_slider.pack(pady=(0, 10), padx=20)
        self.long_break_slider.set(self.settings["long_break"])
        self.long_break_label = ctk.CTkLabel(settings_frame, 
                                           text=f"{self.settings['long_break']} min")
        self.long_break_label.pack()
        
        # Cycles before long break
        ctk.CTkLabel(settings_frame, text="Cycles before Long Break:", 
                    font=ctk.CTkFont(size=14)).pack(pady=(10, 5))
        self.cycles_slider = ctk.CTkSlider(
            settings_frame,
            from_=2,
            to=8,
            number_of_steps=6,
            command=self.update_cycles
        )
        self.cycles_slider.pack(pady=(0, 10), padx=20)
        self.cycles_slider.set(self.settings["cycles_before_long_break"])
        self.cycles_label = ctk.CTkLabel(settings_frame, 
                                        text=f"{self.settings['cycles_before_long_break']}")
        self.cycles_label.pack()
        
        # Auto-start toggle
        self.auto_start_var = ctk.BooleanVar(value=self.settings["auto_start"])
        self.auto_start_switch = ctk.CTkSwitch(
            settings_frame,
            text="Auto-start next session",
            variable=self.auto_start_var,
            command=self.toggle_auto_start
        )
        self.auto_start_switch.pack(pady=20)
        
        # Dark/Light mode toggle
        self.theme_switch = ctk.CTkSwitch(
            settings_frame,
            text="Dark Mode",
            command=self.toggle_theme
        )
        self.theme_switch.pack(pady=10)
        self.theme_switch.select() if self.settings["dark_mode"] else self.theme_switch.deselect()
        
        # Statistics label
        today = str(date.today())
        daily_count = self.stats["daily_stats"].get(today, 0)
        self.stats_label = ctk.CTkLabel(
            settings_frame,
            text=f"Today: {daily_count} pomodoros\nTotal: {self.stats['total_pomodoros']}",
            font=ctk.CTkFont(size=12),
            justify="center"
        )
        self.stats_label.pack(pady=20)
    
    def create_todo_panel(self):
        """Create the todo list panel on the right"""
        todo_frame = ctk.CTkFrame(self.window, corner_radius=15)
        todo_frame.grid(row=0, column=2, padx=(10, 20), pady=20, sticky="nsew")
        todo_frame.grid_columnconfigure(0, weight=1)
        todo_frame.grid_rowconfigure(1, weight=1)
        
        # Todo title
        title_label = ctk.CTkLabel(
            todo_frame,
            text="To-Do List",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.grid(row=0, column=0, pady=(20, 10))
        
        # Add task frame
        add_frame = ctk.CTkFrame(todo_frame, fg_color="transparent")
        add_frame.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        self.task_entry = ctk.CTkEntry(
            add_frame,
            placeholder_text="Add a new task...",
            height=40,
            corner_radius=20
        )
        self.task_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        add_button = ctk.CTkButton(
            add_frame,
            text="+",
            width=40,
            height=40,
            corner_radius=20,
            command=self.add_task
        )
        add_button.pack(side="right")
        
        # Todo list frame with scrollbar
        self.todo_list_frame = ctk.CTkScrollableFrame(
            todo_frame,
            corner_radius=10
        )
        self.todo_list_frame.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="nsew")
        
        # Load saved tasks
        self.tasks = []
        self.load_tasks()
    
    def load_tasks(self):
        """Load tasks from file"""
        try:
            if os.path.exists("tasks.json"):
                with open("tasks.json", "r") as f:
                    self.tasks = json.load(f)
                    self.display_tasks()
        except:
            self.tasks = []
    
    def save_tasks(self):
        """Save tasks to file"""
        with open("tasks.json", "w") as f:
            json.dump(self.tasks, f, indent=4)
    
    def display_tasks(self):
        """Display all tasks in the todo list"""
        # Clear current tasks
        for widget in self.todo_list_frame.winfo_children():
            widget.destroy()
        
        # Add tasks
        for i, task in enumerate(self.tasks):
            task_frame = ctk.CTkFrame(self.todo_list_frame, fg_color="transparent")
            task_frame.pack(fill="x", pady=2)
            
            # Checkbox
            var = ctk.BooleanVar(value=task["completed"])
            checkbox = ctk.CTkCheckBox(
                task_frame,
                text="",
                variable=var,
                width=20,
                command=lambda idx=i: self.toggle_task(idx)
            )
            checkbox.pack(side="left", padx=(0, 10))
            if task["completed"]:
                checkbox.select()
            
            # Task label
            task_label = ctk.CTkLabel(
                task_frame,
                text=task["text"],
                font=ctk.CTkFont(size=14),
                anchor="w"
            )
            task_label.pack(side="left", fill="x", expand=True)
            
            if task["completed"]:
                task_label.configure(text_color="gray")
            
            # Delete button
            delete_btn = ctk.CTkButton(
                task_frame,
                text="×",
                width=30,
                height=30,
                corner_radius=15,
                fg_color="transparent",
                hover_color="#FF6B6B",
                text_color="white",
                font=ctk.CTkFont(size=16, weight="bold"),
                command=lambda idx=i: self.delete_task(idx)
            )
            delete_btn.pack(side="right")
    
    def add_task(self):
        """Add a new task to the list"""
        text = self.task_entry.get().strip()
        if text:
            self.tasks.append({"text": text, "completed": False})
            self.task_entry.delete(0, "end")
            self.display_tasks()
            self.save_tasks()
    
    def toggle_task(self, index):
        """Toggle task completion status"""
        self.tasks[index]["completed"] = not self.tasks[index]["completed"]
        self.display_tasks()
        self.save_tasks()
    
    def delete_task(self, index):
        """Delete a task from the list"""
        self.tasks.pop(index)
        self.display_tasks()
        self.save_tasks()
    
    def update_work_duration(self, value):
        """Update work duration from slider"""
        minutes = int(value)
        self.settings["work_duration"] = minutes
        self.work_label.configure(text=f"{minutes} min")
        
        # Update timer if in work mode and not running
        if self.current_mode == "Work" and not self.is_running:
            self.current_time = minutes * 60
            self.timer_label.configure(text=self.format_time(self.current_time))
        
        self.save_settings()
    
    def update_short_break(self, value):
        """Update short break duration from slider"""
        minutes = int(value)
        self.settings["short_break"] = minutes
        self.short_break_label.configure(text=f"{minutes} min")
        
        if self.current_mode == "Short Break" and not self.is_running:
            self.current_time = minutes * 60
            self.timer_label.configure(text=self.format_time(self.current_time))
        
        self.save_settings()
    
    def update_long_break(self, value):
        """Update long break duration from slider"""
        minutes = int(value)
        self.settings["long_break"] = minutes
        self.long_break_label.configure(text=f"{minutes} min")
        
        if self.current_mode == "Long Break" and not self.is_running:
            self.current_time = minutes * 60
            self.timer_label.configure(text=self.format_time(self.current_time))
        
        self.save_settings()
    
    def update_cycles(self, value):
        """Update cycles before long break from slider"""
        cycles = int(value)
        self.settings["cycles_before_long_break"] = cycles
        self.cycles_label.configure(text=f"{cycles}")
        self.save_settings()
    
    def toggle_auto_start(self):
        """Toggle auto-start setting"""
        self.settings["auto_start"] = self.auto_start_var.get()
        self.save_settings()
    
    def toggle_theme(self):
        """Toggle between dark and light mode"""
        current = ctk.get_appearance_mode()
        new_mode = "Light" if current == "Dark" else "Dark"
        ctk.set_appearance_mode(new_mode)
        self.settings["dark_mode"] = (new_mode == "Dark")
        self.save_settings()
    
    def format_time(self, seconds):
        """Format seconds into MM:SS format"""
        minutes = seconds // 60
        seconds = seconds % 60
        return f"{minutes:02d}:{seconds:02d}"
    
    def draw_progress_circle(self, progress):
        """Draw circular progress bar"""
        canvas = self.progress_canvas
        canvas.delete("all")
        
        # Get canvas dimensions
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        size = min(width, height) - 20
        
        # Center coordinates
        x = width // 2
        y = height // 2
        
        # Background circle
        canvas.create_oval(
            x - size/2, y - size/2,
            x + size/2, y + size/2,
            outline="#3A3A3A" if ctk.get_appearance_mode() == "Dark" else "#E0E0E0",
            width=15,
            fill=""
        )
        
        # Progress arc
        start_angle = 90
        extent = -360 * progress
        
        canvas.create_arc(
            x - size/2, y - size/2,
            x + size/2, y + size/2,
            start=start_angle,
            extent=extent,
            outline=self.mode_colors[self.current_mode],
            width=15,
            style="arc"
        )
    
    def update_timer(self):
        """Update the timer display and progress bar"""
        if self.is_running and not self.is_paused:
            elapsed = time.time() - self.start_time
            self.current_time = max(0, int(self.current_time - elapsed))
            
            # Update display
            self.timer_label.configure(text=self.format_time(self.current_time))
            
            # Update progress bar
            total_time = 0
            if self.current_mode == "Work":
                total_time = self.settings["work_duration"] * 60
            elif self.current_mode == "Short Break":
                total_time = self.settings["short_break"] * 60
            else:
                total_time = self.settings["long_break"] * 60
            
            progress = 1 - (self.current_time / total_time)
            self.draw_progress_circle(progress)
            
            # Check if timer reached zero
            if self.current_time == 0:
                self.session_complete()
                return
        
        # Schedule next update
        self.window.after(1000, self.update_timer)
    
    def toggle_timer(self):
        """Start or pause the timer"""
        if not self.is_running:
            # Start timer
            self.is_running = True
            self.is_paused = False
            self.start_time = time.time()
            self.start_button.configure(text="Pause", fg_color="#FFA726", hover_color="#FF9800")
        elif not self.is_paused:
            # Pause timer
            self.is_paused = True
            self.start_button.configure(text="Resume", fg_color="#4CAF50", hover_color="#45A049")
        else:
            # Resume timer
            self.is_paused = False
            self.start_time = time.time() - (self.pause_time - self.start_time if hasattr(self, 'pause_time') else 0)
            self.start_button.configure(text="Pause", fg_color="#FFA726", hover_color="#FF9800")
    
    def reset_timer(self):
        """Reset the timer to current mode's initial time"""
        self.is_running = False
        self.is_paused = False
        self.start_button.configure(text="Start", fg_color="#2196F3", hover_color="#1976D2")
        
        # Reset to current mode's duration
        if self.current_mode == "Work":
            self.current_time = self.settings["work_duration"] * 60
        elif self.current_mode == "Short Break":
            self.current_time = self.settings["short_break"] * 60
        else:
            self.current_time = self.settings["long_break"] * 60
        
        self.timer_label.configure(text=self.format_time(self.current_time))
        self.draw_progress_circle(0)
    
    def skip_session(self):
        """Skip to the next session"""
        self.session_complete(manual_skip=True)
    
    def session_complete(self, manual_skip=False):
        """Handle completion of a session"""
        # Play notification sound
        self.play_notification_sound()
        
        # Update statistics for completed work sessions
        if self.current_mode == "Work" and not manual_skip:
            self.pomodoros_completed += 1
            self.update_daily_stats()
            self.completed_label.configure(text=f"Pomodoros: {self.pomodoros_completed}")
        
        # Determine next mode
        if self.current_mode == "Work":
            self.cycles_completed += 1
            if self.cycles_completed >= self.settings["cycles_before_long_break"]:
                next_mode = "Long Break"
                self.cycles_completed = 0
            else:
                next_mode = "Short Break"
        else:
            next_mode = "Work"
        
        # Update mode
        self.current_mode = next_mode
        self.mode_label.configure(text=next_mode)
        
        # Set new time
        if next_mode == "Work":
            self.current_time = self.settings["work_duration"] * 60
        elif next_mode == "Short Break":
            self.current_time = self.settings["short_break"] * 60
        else:
            self.current_time = self.settings["long_break"] * 60
        
        # Update UI
        self.timer_label.configure(text=self.format_time(self.current_time))
        self.mode_label.configure(text_color=self.mode_colors[next_mode])
        self.draw_progress_circle(0)
        
        # Reset timer state
        self.is_running = False
        self.is_paused = False
        self.start_button.configure(text="Start", fg_color="#2196F3", hover_color="#1976D2")
        
        # Show notification
        if not manual_skip:
            messagebox.showinfo("Session Complete", 
                              f"{next_mode} session started!")
        
        # Auto-start if enabled
        if self.settings["auto_start"]:
            self.toggle_timer()
    
    def play_notification_sound(self):
        """Play notification sound in a separate thread"""
        def play_sound():
            try:
                sound_file = self.settings["sound_file"]
                if os.path.exists(sound_file):
                    playsound(sound_file)
            except:
                # Fallback to system beep if sound file not found
                self.window.bell()
        
        # Run in thread to avoid blocking UI
        sound_thread = Thread(target=play_sound)
        sound_thread.daemon = True
        sound_thread.start()
    
    def run(self):
        """Start the application"""
        self.window.mainloop()

# Main entry point
if __name__ == "__main__":
    # Create sounds directory if it doesn't exist
    os.makedirs("sounds", exist_ok=True)
    
    # Check for notification sound file
    sound_file = "sounds/notification.mp3"
    if not os.path.exists(sound_file):
        print("Note: Please add a notification.mp3 file to the sounds/ directory")
        print("You can download one from: https://notificationsounds.com/")
    
    app = PomodoroTimer()
    app.run()