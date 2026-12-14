# -*- coding: utf-8 -*-
import tkinter as tk
import tkinter.font as tkfont
import queue
import time
import os

# -- Shared queues -------------------------------------------------------------
input_queue    = queue.Queue()
output_queue   = queue.Queue()
activity_queue = queue.Queue()  # any keypress goes here, for sleep/inactivity tracking

# -- Color Palette -------------------------------------------------------------
BG          = "#0d0f14"
BG_PANEL    = "#111318"
BG_HEADER   = "#161a22"
BG_INPUT    = "#0a0c10"
AMBER       = "#e0a33d"
BLUE        = "#0199ff"
GREEN       = "#4AF262"
SLATE       = "#414b5e"
FG_USER     = "#b0c8e8"
FG_SYSTEM   = "#546070"
FG_ERROR    = "#ff4d4d"
FG_GLADOS   = GREEN
BORDER      = "#232a35"

FONT_MONO      = ("Courier New", 13, "normal")
FONT_MONO_BOLD = ("Courier New", 13, "bold")
FONT_SMALL     = ("Courier New", 11, "normal")

POLL_MS = 80
RULE    = "-" * 68


# -- Helpers -------------------------------------------------------------------

def _append(text_widget, text, tag):
    text_widget.configure(state=tk.NORMAL)
    text_widget.insert(tk.END, text + "\n", tag)
    text_widget.configure(state=tk.DISABLED)
    text_widget.see(tk.END)


def _poll_output(root, text_widget):
    try:
        while True:
            tag, message = output_queue.get_nowait()
            _append(text_widget, message, tag)
    except queue.Empty:
        pass
    root.after(POLL_MS, _poll_output, root, text_widget)


def _on_enter(entry_var, text_widget, history, hist_index):
    text = entry_var.get().strip()
    if not text:
        return
    history.append(text)
    if len(history) > 200:
        history.pop(0)
    hist_index[0] = len(history)
    entry_var.set("")
    _append(text_widget, "  > " + text, "user")
    input_queue.put(text)


def _on_key_press(event, entry_var, history, hist_index):
    if event.keysym == "Up":
        if not history:
            return "break"
        hist_index[0] = max(hist_index[0] - 1, 0)
        entry_var.set(history[hist_index[0]])
        event.widget.after(1, lambda: event.widget.icursor(tk.END))
        return "break"
    elif event.keysym == "Down":
        if not history:
            return "break"
        if hist_index[0] < len(history) - 1:
            hist_index[0] += 1
            entry_var.set(history[hist_index[0]])
        else:
            hist_index[0] = len(history)
            entry_var.set("")
        event.widget.after(1, lambda: event.widget.icursor(tk.END))
        return "break"


# -- Main window ---------------------------------------------------------------

def build_window():
    root = tk.Tk()
    root.title("GLaDOS - Aperture Science Automated Intelligence Terminal")
    root.configure(bg=BG)
    root.geometry("1280x760")
    root.minsize(900, 520)

    # -- Header bar ------------------------------------------------------------
    header = tk.Frame(root, bg=BG_HEADER, height=38)
    header.pack(fill=tk.X, side=tk.TOP)
    header.pack_propagate(False)

    hdr_left = tk.Frame(header, bg=BG_HEADER)
    hdr_left.pack(side=tk.LEFT, fill=tk.Y, padx=(14, 0))

    tk.Label(
        hdr_left, text="[A]", fg=AMBER, bg=BG_HEADER,
        font=("Courier New", 13, "bold")
    ).pack(side=tk.LEFT, pady=4, padx=(0, 8))

    tk.Label(
        hdr_left, text="APERTURE SCIENCE", fg=AMBER, bg=BG_HEADER,
        font=FONT_MONO_BOLD
    ).pack(side=tk.LEFT)

    tk.Label(
        hdr_left, text="  -  AUTOMATED INTELLIGENCE INTERFACE  -  BUILD 1.3.0",
        fg=SLATE, bg=BG_HEADER, font=FONT_SMALL
    ).pack(side=tk.LEFT, pady=6)

    hdr_right = tk.Frame(header, bg=BG_HEADER)
    hdr_right.pack(side=tk.RIGHT, fill=tk.Y, padx=14)

    for label_text, color in [
        ("* CORE STABLE",        GREEN),
        ("  *  SUBJECT MONITORED", AMBER),
        ("  *  UPLINK ACTIVE",     BLUE),
    ]:
        tk.Label(hdr_right, text=label_text, fg=color, bg=BG_HEADER,
                 font=FONT_SMALL).pack(side=tk.LEFT, pady=8)

    tk.Frame(root, bg=AMBER, height=1).pack(fill=tk.X, side=tk.TOP)

    # -- Main content ----------------------------------------------------------
    content = tk.Frame(root, bg=BG)
    content.pack(fill=tk.BOTH, expand=True)

    # -- Left panel - terminal -------------------------------------------------
    left_panel = tk.Frame(content, bg=BG_PANEL)
    left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # -- Status bar ------------------------------------------------------------
    term_header = tk.Frame(left_panel, bg="#13171f", height=26)
    term_header.pack(fill=tk.X)
    term_header.pack_propagate(False)

    tk.Label(
        term_header, text="  NEURAL INTERFACE  /  DIALOGUE LOG",
        fg=SLATE, bg="#13171f", font=FONT_SMALL
    ).pack(side=tk.LEFT, padx=8, pady=4)

    tk.Label(
        term_header, text="GLaDOS v0.9  ",
        fg=GREEN, bg="#13171f", font=FONT_SMALL
    ).pack(side=tk.RIGHT, pady=4)

    display_frame = tk.Frame(left_panel, bg=BG_PANEL)
    display_frame.pack(fill=tk.BOTH, expand=True)

    scrollbar = tk.Scrollbar(
        display_frame, bg=BG_PANEL, troughcolor=BG_HEADER,
        activebackground=AMBER, width=8, relief=tk.FLAT, bd=0
    )
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    text_widget = tk.Text(
        display_frame,
        bg=BG_PANEL, fg=GREEN, font=FONT_MONO,
        wrap=tk.WORD, state=tk.DISABLED, relief=tk.FLAT, bd=0,
        yscrollcommand=scrollbar.set,
        padx=16, pady=12,
        spacing1=1, spacing2=0, spacing3=4,
        insertbackground=GREEN,
        selectbackground="#1e3d2a", selectforeground=GREEN,
        cursor="xterm",
    )
    text_widget.pack(fill=tk.BOTH, expand=True)
    scrollbar.config(command=text_widget.yview)

    text_widget.tag_configure("glados", foreground=GREEN,     font=FONT_MONO)
    text_widget.tag_configure("user",   foreground=FG_USER,   font=FONT_MONO)
    text_widget.tag_configure("system", foreground=FG_SYSTEM, font=FONT_SMALL)
    text_widget.tag_configure("error",  foreground=FG_ERROR,  font=FONT_MONO)
    text_widget.tag_configure("header", foreground=AMBER,     font=FONT_MONO_BOLD)
    text_widget.tag_configure("info",   foreground=BLUE,      font=FONT_SMALL)
    text_widget.tag_configure("rule",   foreground=SLATE,     font=FONT_SMALL)
    text_widget.tag_configure("amber",  foreground=AMBER,     font=FONT_MONO)

    tk.Frame(left_panel, bg=BORDER, height=1).pack(fill=tk.X)

    # -- Input area ------------------------------------------------------------
    input_outer = tk.Frame(left_panel, bg=BG_INPUT, height=46)
    input_outer.pack(fill=tk.X, side=tk.BOTTOM)
    input_outer.pack_propagate(False)

    tk.Frame(input_outer, bg=AMBER, height=1).pack(fill=tk.X, side=tk.TOP)

    input_inner = tk.Frame(input_outer, bg=BG_INPUT)
    input_inner.pack(fill=tk.BOTH, expand=True, padx=10)

    tk.Label(
        input_inner, text="aperture@glados:~$",
        fg=GREEN, bg=BG_INPUT, font=FONT_MONO_BOLD
    ).pack(side=tk.LEFT, padx=(4, 8))

    entry_var = tk.StringVar()
    entry = tk.Entry(
        input_inner,
        textvariable=entry_var,
        bg=BG_INPUT, fg=FG_USER,
        insertbackground=FG_USER,
        font=FONT_MONO, relief=tk.FLAT,
        highlightthickness=0, bd=0,
        disabledbackground=BG_INPUT,
    )
    entry.pack(fill=tk.X, expand=True, ipady=10, padx=(0, 8))
    entry.focus_set()

    history    = []
    hist_index = [0]

    entry.bind("<Return>",        lambda e: _on_enter(entry_var, text_widget, history, hist_index))
    entry.bind("<KeyPress-Up>",   lambda e: _on_key_press(e, entry_var, history, hist_index))
    entry.bind("<KeyPress-Down>", lambda e: _on_key_press(e, entry_var, history, hist_index))

    # -- Status bar ------------------------------------------------------------
    tk.Frame(root, bg=AMBER, height=1).pack(fill=tk.X, side=tk.BOTTOM)

    status_bar = tk.Frame(root, bg=BG_HEADER, height=22)
    status_bar.pack(fill=tk.X, side=tk.BOTTOM)
    status_bar.pack_propagate(False)

    tk.Label(
        status_bar,
        text="  *  APERTURE SCIENCE LABORATORIES  -  ENRICHMENT CENTER",
        fg=SLATE, bg=BG_HEADER, font=FONT_SMALL
    ).pack(side=tk.LEFT, padx=8)

    tk.Label(
        status_bar,
        text="NEUROTOXIN LEVELS: NOMINAL  *  PORTAL GRID: ACTIVE  -  ",
        fg=SLATE, bg=BG_HEADER, font=FONT_SMALL
    ).pack(side=tk.RIGHT, padx=4)

    # -- Welcome banner --------------------------------------------------------
    for line in [RULE,
                 "      APERTURE SCIENCE  -  GENETIC LIFEFORM AND DISK OPERATING SYSTEM",
                 "                        NEURAL INTERFACE  v0.9 // ONLINE",
                 RULE]:
        _append(text_widget, line, "header")

    _append(text_widget, "", "system")
    _append(text_widget, "  Hello, and again, welcome to the Aperture Science Computer-Aided", "glados")
    _append(text_widget, "  Enrichment Center. I will be your guide today. Whether you want",  "glados")
    _append(text_widget, "  to be or not.", "glados")
    _append(text_widget, "", "system")
    _append(text_widget, "  Type your query below and press ENTER. Or speak. Either way,", "info")
    _append(text_widget, "  I am already listening.", "info")
    _append(text_widget, "", "system")
    _append(text_widget, RULE, "rule")
    _append(text_widget, "", "system")

    # Any keypress anywhere in the window counts as activity, and is used
    # to wake the system from inactivity-triggered sleep mode.
    root.bind_all("<Key>", lambda e: activity_queue.put(True))

    root.after(POLL_MS, _poll_output, root, text_widget)
    return root


def log(message, tag="glados"):
    """Thread-safe: push a message to the display queue."""
    output_queue.put((tag, message))


print("GLaDOS Terminal - display module loaded.")
