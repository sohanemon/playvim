import subprocess
import sys
from youtubesearchpython import VideosSearch
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, IntPrompt

def main():
    """
    Main function to run the TUI application in a fullscreen-like mode.
    """
    console = Console()
    # Enter alternate screen buffer
    console.print("\x1b[?1049h", end="")
    try:
        console.clear()
        console.print("[bold magenta]YouTube Audio Player[/bold magenta]", justify="center")
        console.print("Powered by youtube-search-python, rich, and mpv", justify="center")

        # --- Get Search Query ---
        search_query = Prompt.ask("\n[bold cyan]Enter your music search query[/bold cyan]")
        if not search_query.strip():
            console.print("[yellow]Search query cannot be empty.[/yellow]")
            sys.exit(1)

        # --- Perform Search ---
        try:
            with console.status("[bold green]Searching YouTube...[/bold green]"):
                search = VideosSearch(search_query, limit=15)
                results = search.result()['result']
        except Exception as e:
            console.print(f"[bold red]An error occurred during search: {e}[/bold red]")
            sys.exit(1)

        if not results:
            console.print(f"[bold yellow]No results found for '{search_query}'.[/bold yellow]")
            sys.exit(0)

        # --- Display Results in a Table ---
        table = Table(title="YouTube Search Results", show_header=True, header_style="bold green")
        table.add_column("#", style="dim", width=4, justify="right")
        table.add_column("Title", style="cyan", no_wrap=False)
        table.add_column("Duration", style="magenta", justify="center")
        table.add_column("Channel", style="yellow")

        for i, video in enumerate(results, 1):
            table.add_row(
                str(i),
                video.get('title', 'N/A'),
                video.get('duration', 'N/A'),
                video.get('channel', {}).get('name', 'N/A')
            )
        
        console.print(table)

        # --- Prompt for Selection ---
        while True:
            try:
                prompt_text = f"[bold cyan]Enter the number of the video to play (1-{len(results)}), or 0 to exit[/bold cyan]"
                choice = IntPrompt.ask(
                    prompt_text,
                    choices=[str(i) for i in range(len(results) + 1)],
                    show_choices=False
                )
                
                if choice == 0:
                    console.print("[bold yellow]Exiting.[/bold yellow]")
                    sys.exit(0)

                # --- Play Selected Video ---
                selected_video = results[choice - 1]
                url = selected_video['link']
                title = selected_video['title']

                console.print(f"\n[bold green]▶️  Playing '[italic]{title}[/italic]'...[/bold green]")
                console.print(f"[dim]   Press 'q' in the mpv window to stop.[/dim]")

                # Construct the command to play audio only with mpv
                command = ['mpv', '--no-video', url]
                
                subprocess.run(command, check=True)
                
                console.print(f"\n[bold green]Finished playing '[italic]{title}[/italic]'.[/bold green]")
                # After playing, re-display the prompt to choose another song
                console.print("\n[bold cyan]Select another song or enter 0 to exit.[/bold cyan]")

            except (ValueError, IndexError):
                console.print("[bold red]Invalid input. Please enter a number from the list.[/bold red]")
            except FileNotFoundError:
                console.print("[bold red]Error: 'mpv' is not installed or not in your PATH.[/bold red]")
                console.print("[bold red]Please install mpv to play audio.[/bold red]")
                sys.exit(1)
            except subprocess.CalledProcessError:
                console.print(f"[bold red]Error playing video. It might be unavailable or region-locked.[/bold red]")
            except KeyboardInterrupt:
                console.print("\n[bold yellow]Exiting.[/bold yellow]")
                sys.exit(0)
    finally:
        # Exit alternate screen buffer, restoring the original terminal content
        console.print("\x1b[?1049l", end="")


if __name__ == "__main__":
    main()
