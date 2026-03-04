"""Always-on-top overlay window showing recent transcripts."""
import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable, List
import threading
import subprocess
import pyperclip

class TranscriptOverlay:
    """Always-on-top window showing recent transcripts with quick copy."""
    
    def __init__(
        self,
        get_transcripts: Callable[[], List],
        on_copy_callback: Optional[Callable[[str], None]] = None,
        on_toggle_favorite: Optional[Callable[[int], None]] = None
    ):
        self.get_transcripts = get_transcripts
        self.on_copy_callback = on_copy_callback
        self.on_toggle_favorite = on_toggle_favorite
        
        self.root: Optional[tk.Tk] = None
        self.visible = False
        self.transcript_widgets = []
        
    def create_window(self):
        """Create the overlay window."""
        self.root = tk.Tk()
        self.root.title("My Whisper - Recent Transcripts")
        
        # Window properties
        self.root.attributes(
            '-topmost', True,          # Always on top
            '-alpha', 0.95,            # Slight transparency
        )
        
        # Set window size and position (top-right corner)
        screen_width = self.root.winfo_screenwidth()
        window_width = 400
        window_height = 350
        x_pos = screen_width - window_width - 20
        y_pos = 50
        
        self.root.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")
        self.root.resizable(True, True)
        
        # Configure style
        style = ttk.Style()
        style.configure("Title.TLabel", font=("SF Pro Display", 12, "bold"))
        style.configure("Transcript.TLabel", font=("SF Pro Text", 10))
        style.configure("Time.TLabel", font=("SF Pro Text", 9), foreground="gray")
        
        # Header
        header_frame = ttk.Frame(self.root, padding="10")
        header_frame.pack(fill=tk.X)
        
        ttk.Label(
            header_frame,
            text="🎤 Recent Transcripts",
            style="Title.TLabel"
        ).pack(side=tk.LEFT)
        
        # Copy all button
        copy_all_btn = ttk.Button(
            header_frame,
            text="Copy All",
            command=self._copy_all,
            width=8
        )
        copy_all_btn.pack(side=tk.RIGHT)
        
        # Scrollable transcript list
        self.list_frame = ttk.Frame(self.root)
        self.list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Canvas for scrolling
        self.canvas = tk.Canvas(self.list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Footer with hotkey hint
        footer = ttk.Frame(self.root, padding="5")
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        ttk.Label(
            footer,
            text="Hold Ctrl+Option to dictate • Click transcript to copy",
            font=("SF Pro Text", 9),
            foreground="gray"
        ).pack()
        
        # Bind keyboard shortcuts
        self.root.bind('<Escape>', lambda e: self.hide())
        self.root.bind('<Command-w>', lambda e: self.hide())
        
        # Close button behavior - hide instead of close
        self.root.protocol("WM_DELETE_WINDOW", self.hide)
        
        # Initial refresh
        self.refresh()
        
    def _create_transcript_item(self, parent, transcript, index):
        """Create a widget for a single transcript."""
        frame = ttk.Frame(parent, padding="5")
        frame.pack(fill=tk.X, pady=2)
        
        # Add border effect
        frame.configure(style="Card.TFrame")
        
        # Time and favorite
        header = ttk.Frame(frame)
        header.pack(fill=tk.X)
        
        time_text = transcript.timestamp.strftime("%H:%M") if transcript.timestamp else "Now"
        time_label = ttk.Label(header, text=time_text, style="Time.TLabel")
        time_label.pack(side=tk.LEFT)
        
        # Favorite indicator
        if transcript.isFavorite:
            fav_label = ttk.Label(header, text="⭐", font=("SF Pro Text", 10))
            fav_label.pack(side=tk.LEFT, padx=5)
            
            if transcript.hotkeyLabel:
                hotkey_label = ttk.Label(
                    header, 
                    text=f"[{transcript.hotkeyLabel}]",
                    font=("SF Pro Text", 9),
                    foreground="#8B5CF6"
                )
                hotkey_label.pack(side=tk.RIGHT)
        
        # Transcript text (truncated)
        text = transcript.formattedText or transcript.asrText
        display_text = text[:80] + "..." if len(text) > 80 else text
        
        text_label = ttk.Label(
            frame,
            text=display_text,
            style="Transcript.TLabel",
            wraplength=350,
            justify=tk.LEFT
        )
        text_label.pack(fill=tk.X, pady=2)
        
        # Buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X)
        
        copy_btn = ttk.Button(
            btn_frame,
            text="📋 Copy",
            command=lambda: self._copy_transcript(transcript),
            width=8
        )
        copy_btn.pack(side=tk.LEFT)
        
        fav_btn = ttk.Button(
            btn_frame,
            text="⭐" if not transcript.isFavorite else "☆",
            command=lambda: self._toggle_favorite(transcript.id),
            width=3
        )
        fav_btn.pack(side=tk.LEFT, padx=5)
        
        # Click on text to copy
        text_label.bind("<Button-1>", lambda e: self._copy_transcript(transcript))
        frame.bind("<Button-1>", lambda e: self._copy_transcript(transcript))
        
        # Hover effect
        def on_enter(e):
            frame.configure(style="Hover.TFrame")
        def on_leave(e):
            frame.configure(style="Card.TFrame")
        
        frame.bind("<Enter>", on_enter)
        frame.bind("<Leave>", on_leave)
        
        return frame
    
    def _copy_transcript(self, transcript):
        """Copy transcript to clipboard."""
        text = transcript.formattedText or transcript.asrText
        
        # Use pyperclip
        try:
            pyperclip.copy(text)
        except:
            # Fallback to tk clipboard
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
        
        # Also try to paste directly
        try:
            script = '''
            tell application "System Events"
                keystroke "v" using command down
            end tell
            '''
            subprocess.run(["osascript", "-e", script], check=True, capture_output=True)
        except:
            pass
        
        if self.on_copy_callback:
            self.on_copy_callback(text)
        
        # Visual feedback
        self._show_toast("Copied!")
    
    def _copy_all(self):
        """Copy all visible transcripts."""
        transcripts = self.get_transcripts()
        all_text = "\n\n".join(
            t.formattedText or t.asrText 
            for t in transcripts[:10]
        )
        
        try:
            pyperclip.copy(all_text)
        except:
            self.root.clipboard_clear()
            self.root.clipboard_append(all_text)
        
        self._show_toast("Copied all!")
    
    def _toggle_favorite(self, transcript_id: int):
        """Toggle favorite status."""
        if self.on_toggle_favorite:
            self.on_toggle_favorite(transcript_id)
            self.refresh()
    
    def _show_toast(self, message: str):
        """Show a toast notification."""
        toast = tk.Toplevel(self.root)
        toast.attributes('-topmost', True, '-alpha', 0.9)
        toast.overrideredirect(True)
        
        label = ttk.Label(
            toast,
            text=message,
            background="#10B981",
            foreground="white",
            padding="10 5"
        )
        label.pack()
        
        # Position near mouse
        x = self.root.winfo_x() + 150
        y = self.root.winfo_y() + 150
        toast.geometry(f"+{x}+{y}")
        
        # Auto-destroy after 1 second
        toast.after(1000, toast.destroy)
    
    def refresh(self):
        """Refresh the transcript list."""
        if not self.root:
            return
            
        # Clear existing widgets
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        
        # Get latest transcripts
        transcripts = self.get_transcripts()
        
        if not transcripts:
            empty_label = ttk.Label(
                self.scrollable_frame,
                text="No transcripts yet.\nHold Ctrl+Option to start dictating.",
                font=("SF Pro Text", 11),
                foreground="gray",
                justify=tk.CENTER
            )
            empty_label.pack(pady=50)
            return
        
        # Create widgets for each transcript
        for i, t in enumerate(transcripts[:10]):
            self._create_transcript_item(self.scrollable_frame, t, i)
    
    def show(self):
        """Show the overlay window."""
        if not self.root:
            self.create_window()
        else:
            self.root.deiconify()
        self.visible = True
        self.refresh()
    
    def hide(self):
        """Hide the overlay window."""
        if self.root:
            self.root.withdraw()
        self.visible = False
    
    def toggle(self):
        """Toggle overlay visibility."""
        if self.visible:
            self.hide()
        else:
            self.show()
    
    def run(self):
        """Run the overlay window (blocking)."""
        if not self.root:
            self.create_window()
        self.visible = True
        self.root.mainloop()
    
    def run_in_thread(self):
        """Run the overlay in a separate thread."""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread
