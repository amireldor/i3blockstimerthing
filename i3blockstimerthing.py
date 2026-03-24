#!/usr/bin/env python3

# Copyright © 2020 Amir Eldor <amir@eldor.dev>
# This work is free. You can redistribute it and/or modify it under the
# terms of the Do What The Fuck You Want To Public License, Version 2,
# as published by Sam Hocevar. See the COPYING file for more details.

import subprocess
import os
import html
from datetime import datetime, timedelta
from os import getenv
from typing import Tuple

filename = getenv("I3BLOCKSTIMERTHING_FILE", "/tmp/i3blockstimerthing.txt")
notified_file = filename + ".notified"
button = getenv("button")
pomodoro_warning = getenv("POMODORO_WARNING", "1")

RUNNING = "running"
PAUSED = "paused"

def write_stuff_to_file(write_this: str, state: str) -> None:
    with open(filename, "w") as timer_file:
        timer_file.write(write_this + " " + state)

def restart_timer():
    now_as_str: str = str(int(datetime.now().timestamp()))
    write_stuff_to_file(now_as_str, RUNNING)
    if os.path.exists(notified_file):
        os.remove(notified_file)
    return 0, RUNNING

def read_stuff_from_file() -> Tuple[int, str]:
    with open(filename, "r") as timer_file:
        lines = timer_file.readlines()
        parts = lines[0].strip().split(' ')
        time_value = parts[0]
        state = parts[1]
        return int(time_value), state

def file_time_to_seconds_count(file_time: int) -> int:
    start_time = datetime.fromtimestamp(file_time)
    delta = datetime.now() - start_time
    return int(delta.total_seconds())

def read_timer() -> Tuple[int, str, int]:
    try:
        time_value, state = read_stuff_from_file()
        if state == RUNNING:
            seconds_count = file_time_to_seconds_count(time_value)
        elif state == PAUSED:
            seconds_count = int(time_value)
        else:
            seconds_count = 0
        return seconds_count, state, time_value
    except (IOError, ValueError, IndexError):
        restart_timer()
        return 0, RUNNING, int(datetime.now().timestamp())

def toggle_timer():
    try:
        time_value, state = read_stuff_from_file()
        if state == RUNNING:
            seconds_count = file_time_to_seconds_count(time_value)
            write_stuff_to_file(str(seconds_count), PAUSED)
        elif state == PAUSED:
            now_timestamp = datetime.now().timestamp()
            new_timer_start_time = int(now_timestamp) - time_value
            write_stuff_to_file(str(new_timer_start_time), RUNNING)
    except (IOError, ValueError, IndexError):
        restart_timer()

if button == "1":
    restart_timer()
elif button == "2" or button == "3":
    toggle_timer()

seconds_count, state, start_timestamp = read_timer()

def format_time(seconds_count):
    if seconds_count < 3600:
        minutes = str(int(seconds_count / 60)).zfill(2)
        seconds = str(int(seconds_count % 60)).zfill(2)
        return f"{minutes}:{seconds}"
    else:
        return str(timedelta(seconds=seconds_count)).split('.')[0]

# Determine Icon
if state == "paused":
    icon = "⏰⏸️ "
elif seconds_count >= 25 * 60 and pomodoro_warning == '1':
    # Flash the bell: show on even seconds, space on odd seconds
    if seconds_count % 2 == 0:
        icon = "🔔 "
    else:
        icon = "   " # Spaces to maintain width and prevent jumping
else:
    icon = "⏰ "

to_display = format_time(seconds_count)
display_text = icon + to_display

# Apply Pango markup
if seconds_count >= 25 * 60 and pomodoro_warning == '1' and state == 'running':
    # Wrap entire output in span for consistent rendering
    # Using monospace for the numbers part to prevent jumping
    inner_text = f"{icon}<span font_family='monospace'>{to_display}</span>"
    display_text = f'<span color="green">{inner_text}</span>'

    subprocess.Popen(["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Notification logic
    already_notified = False
    if os.path.exists(notified_file):
        with open(notified_file, "r") as f:
            if f.read().strip() == str(start_timestamp):
                already_notified = True
    
    if not already_notified:
        with open(notified_file, "w") as f:
            f.write(str(start_timestamp))
        subprocess.Popen(["notify-send", "Timer", "Time is up!"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
else:
    # Standard display with monospace numbers
    display_text = f"{icon}<span font_family='monospace'>{to_display}</span>"

print(display_text)
