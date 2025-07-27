import subprocess
import sys
import time
from youtubesearchpython import VideosSearch
from rich.console import Console, Group
from rich.table import Table
from rich.prompt import Prompt, IntPrompt
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.align import Align
from rich.panel import Panel
from rich.text import Text
from rich.live import Live

def parse_duration(duration_str: str) -> int:
    """Converts a 'HH:MM:SS' or 'MM:SS' duration string to seconds."""
    if not duration_str:
        return 0
    parts = list(map(int, duration_str.split(':')))
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 1:
        return parts[0]
    return 0

def main():
    """
    Main function to run the TUI application in a centered, fullscreen-like mode.
    """
    console = Console()
    # Enter alternate screen buffer
    console.print("\x1b[?1049h", end="")
    try:
        console.clear()
        
        # --- Centered Initial View ---
        title_group = Group(
            Text("YouTube Audio Player", style="bold magenta", justify="center"),
            Text("Powered by youtube-search-python, rich, and mpv", justify="center")
        )
        console.print(Align.center(title_group, vertical="middle"))

        # --- Get Search Query ---
        search_query = Prompt.ask("\n[bold cyan]Enter your music search query[/bold cyan]")
        if not search_query.strip():
            return

        # --- Perform Search ---
        try:
            with console.status(Align.center("[bold green]Searching YouTube...[/bold green]")):
                search = VideosSearch(search_query, limit=15)
                results = search.result()['result']
        except Exception as e:
            console.print(Align.center(f"[bold red]An error occurred during search: {e}[/bold red]", vertical="middle"))
            time.sleep(3)
            return

        if not results:
            console.print(Align.center(f"[bold yellow]No results found for '{search_query}'.[/bold yellow]", vertical="middle"))
            time.sleep(2)
            return

        # --- Main Loop ---
        while True:
            console.clear()
            
            # --- Display Results Table (Horizontally Centered) ---
            table = Table(title="YouTube Search Results", show_header=True, header_style="bold green", width=100)
            table.add_column("#", style="dim", width=4, justify="right")
            table.add_column("Title", style="cyan", no_wrap=False)
            table.add_column("Duration", style="magenta", justify="center", width=10)
            table.add_column("Channel", style="yellow", width=30)

            for i, video in enumerate(results, 1):
                table.add_row(
                    str(i),
                    video.get('title', 'N/A'),
                    video.get('duration', 'N/A'),
                    video.get('channel', {}).get('name', 'N/A')
                )
            console.print(Align.center(table))

            # --- Prompt for Selection ---
            try:
                prompt_text = f"\n[bold cyan]Enter the number of the video to play (1-{len(results)}), or 0 to exit[/bold cyan]"
                choice = IntPrompt.ask(
                    prompt_text,
                    choices=[str(i) for i in range(len(results) + 1)],
                    show_choices=False
                )
                
                if choice == 0:
                    break

                # --- Get Video Info ---
                selected_video = results[choice - 1]
                url = selected_video['link']
                title = selected_video['title']
                duration_str = selected_video.get('duration')
                duration_sec = parse_duration(duration_str)

                # --- "Now Playing" Screen ---
                console.clear()
                player_process = subprocess.Popen(['mpv', '--no-video', '--quiet', url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                progress = Progress(
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(),
                    "[progress.percentage]{task.percentage:>3.0f}%",
                    TimeRemainingColumn(),
                )
                
                now_playing_group = Group(
                    Align.center(Text(f"▶️ {title}", style="bold green")),
                    "",
                    progress
                )
                
                panel = Panel(now_playing_group, title="Now Playing", border_style="green", width=80)

                with Live(Align.center(panel, vertical="middle"), console=console, transient=True, refresh_per_second=4):
                    if duration_sec > 0:
                        task = progress.add_task("[green]Playing...", total=duration_sec)
                        while not progress.finished:
                            progress.update(task, advance=1)
                            time.sleep(1)
                            if player_process.poll() is not None:
                                break
                    player_process.wait() # Wait for mpv to finish

            except (ValueError, IndexError):
                console.print(Align.center("[bold red]Invalid input. Please enter a number from the list.[/bold red]", vertical="middle"))
                time.sleep(2)
            except FileNotFoundError:
                console.print(Align.center("[bold red]Error: 'mpv' is not installed or not in your PATH.[/bold red]", vertical="middle"))
                time.sleep(3)
                break
            except KeyboardInterrupt:
                break
    finally:
        # Exit alternate screen buffer
        console.print("\x1b[?1049l", end="")


if __name__ == "__main__":
    main()

