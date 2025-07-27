#!/home/oneman/temp/play-yt/venv/bin/python

import select
import subprocess
import sys
import time
import readchar
from enum import Enum
from youtubesearchpython import VideosSearch
from rich.console import Console, Group
from rich.table import Table
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.align import Align
from rich.panel import Panel
from rich.text import Text
from rich.live import Live

class AppState(Enum):
    SEARCH = 1
    SONG_LIST = 2
    PLAYER = 3
    EXIT = 4

def parse_duration(duration_str: str) -> int:
    if not duration_str: return 0
    parts = list(map(int, duration_str.split(':')))
    if len(parts) == 3: return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2: return parts[0] * 60 + parts[1]
    return parts[0]

def generate_search_renderable(query: str) -> Align:
    prompt_text = Text.from_markup(f"[bold cyan]Enter your music search query[/bold cyan]: {query}▌")
    title_group = Group(
        Text("YouTube Audio Player", style="bold magenta", justify="center"),
        Text("Powered by youtube-search-python, rich, and mpv", justify="center"),
        "\n",
        prompt_text,
        Text("\nPress Enter to search, Esc to exit", style="dim", justify="center")
    )
    return Align.center(title_group, vertical="middle")

def generate_song_list_renderable(results: list, selected_index: int) -> Group:
    table = Table(title="YouTube Search Results", show_header=True, header_style="bold green", width=120)
    table.add_column("#", style="dim", width=4, justify="right")
    table.add_column("Title", style="cyan", no_wrap=True, width=70)
    table.add_column("Duration", style="magenta", justify="center", width=10)
    table.add_column("Channel", style="yellow", width=30)

    for i, video in enumerate(results):
        row_style = "reverse" if i == selected_index else ""
        title = video.get('title', 'N/A')
        if len(title) > 68: title = title[:67] + "…"
        table.add_row(str(i + 1), title, video.get('duration', 'N/A'), video.get('channel', {}).get('name', 'N/A'), style=row_style)
    
    info_text = Text("Use ↑/↓ or j/k to select, Enter/l to play, Esc/h to go back", justify="center")
    return Group(Align.center(table), Align.center(info_text))

def generate_player_renderable(video: dict, progress: Progress) -> Align:
    title = video.get('title', 'N/A')
    now_playing_group = Group(Align.center(Text(f"▶️ {title}", style="bold green")), "", progress)
    panel = Panel(now_playing_group, title="Now Playing", subtitle="Press Esc/h to go back", border_style="green", width=80)
    return Align.center(panel, vertical="middle")

def main():
    console = Console()
    state = AppState.SEARCH
    search_query = ""
    search_results = []
    selected_index = 0
    player_process = None

    with Live(generate_search_renderable(search_query), console=console, screen=True, auto_refresh=False) as live:
        while state != AppState.EXIT:
            # Determine what to render based on the current state
            if state == AppState.SEARCH:
                renderable = generate_search_renderable(search_query)
            elif state == AppState.SONG_LIST:
                renderable = generate_song_list_renderable(search_results, selected_index)
            elif state == AppState.PLAYER:
                # The player state has a more complex render loop, handled below
                pass
            
            if state != AppState.PLAYER:
                live.update(renderable, refresh=True)

            # --- Input Handling ---
            key = readchar.readkey()

            if key == readchar.key.CTRL_C:
                state = AppState.EXIT
                continue

            if state == AppState.SEARCH:
                if key == readchar.key.ENTER:
                    if search_query.strip():
                        try:
                            live.update(Align.center("[bold green]Searching...[/bold green]"), refresh=True)
                            search_results = VideosSearch(search_query, limit=10).result()['result']
                            if not search_results:
                                live.update(Align.center("[yellow]No results found.[/yellow]", vertical="middle"), refresh=True)
                                time.sleep(2)
                            else:
                                state = AppState.SONG_LIST
                                selected_index = 0
                        except Exception as e:
                            live.update(Align.center(f"[red]Error: {e}[/red]", vertical="middle"), refresh=True)
                            time.sleep(3)
                elif key == readchar.key.ESC:
                    state = AppState.EXIT
                elif key == readchar.key.BACKSPACE:
                    search_query = search_query[:-1]
                elif len(key) == 1:
                    search_query += key
            
            elif state == AppState.SONG_LIST:
                if key in (readchar.key.UP, 'k'):
                    selected_index = (selected_index - 1) % len(search_results)
                elif key in (readchar.key.DOWN, 'j'):
                    selected_index = (selected_index + 1) % len(search_results)
                elif key in (readchar.key.ENTER, 'l'):
                    state = AppState.PLAYER
                elif key in (readchar.key.ESC, 'h'):
                    state = AppState.SEARCH
                    search_query = ""

            elif state == AppState.PLAYER:
                # This state is entered immediately after the key press in SONG_LIST
                video = search_results[selected_index]
                player_process = subprocess.Popen(['mpv', '--no-video', '--quiet', video['link']], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                duration_sec = parse_duration(video.get('duration'))
                progress = Progress(TextColumn("{task.description}"), BarColumn(), "[progress.percentage]{task.percentage:>3.0f}%", TimeRemainingColumn())
                task = progress.add_task("[green]Playing...", total=duration_sec or 100)

                while player_process.poll() is None:
                    live.update(generate_player_renderable(video, progress), refresh=True)
                    rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
                    if rlist:
                        key = readchar.readkey()
                        if key in (readchar.key.ESC, 'h'):
                            player_process.terminate()
                            player_process.wait()
                            break
                    if duration_sec > 0:
                        progress.update(task, advance=0.1)
                
                state = AppState.SONG_LIST

if __name__ == "__main__":
    try:
        main()
    except Exception:
        import os
        if os.name != 'nt':
            os.system("stty echo")
        print("\x1b[?1049l")
        raise


