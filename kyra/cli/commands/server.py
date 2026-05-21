"""Server management commands."""

import os
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Server management commands")
console = Console()


@app.command()
def start(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
    dashboard_port: int = typer.Option(3000, "--dashboard-port", help="Dashboard port"),
    no_dashboard: bool = typer.Option(False, "--no-dashboard", help="Skip dashboard launch"),
    no_browser: bool = typer.Option(False, "--no-browser", help="Don't open browser"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable auto-reload"),
):
    """Start the Kyra Network server and dashboard."""
    console.print("[bold blue]Starting Kyra Network...[/bold blue]")
    
    # Find the kyra-network package directory
    package_dir = Path(__file__).parent.parent.parent.parent
    dashboard_dir = package_dir / "dashboard"
    
    processes = []
    
    try:
        # Start the API server
        console.print(f"[green]→[/green] Starting API server on http://{host}:{port}")
        
        api_cmd = [
            sys.executable, "-m", "uvicorn",
            "kyra.server.main:app",
            "--host", host,
            "--port", str(port),
        ]
        if reload:
            api_cmd.append("--reload")
        
        api_process = subprocess.Popen(
            api_cmd,
            cwd=str(package_dir),
            env={**os.environ, "KYRA_HOST": host, "KYRA_PORT": str(port)},
        )
        processes.append(("API Server", api_process))
        
        # Start dashboard if not disabled
        if not no_dashboard and dashboard_dir.exists():
            console.print(f"[green]→[/green] Starting dashboard on http://localhost:{dashboard_port}")
            
            # Check if node_modules exists
            node_modules = dashboard_dir / "node_modules"
            if not node_modules.exists():
                console.print("[yellow]Installing dashboard dependencies...[/yellow]")
                subprocess.run(
                    ["npm", "install"],
                    cwd=str(dashboard_dir),
                    check=True,
                )
            
            dashboard_process = subprocess.Popen(
                ["npm", "run", "dev"],
                cwd=str(dashboard_dir),
                env={**os.environ, "PORT": str(dashboard_port)},
            )
            processes.append(("Dashboard", dashboard_process))
            
            # Wait a bit for servers to start
            time.sleep(3)
            
            # Open browser
            if not no_browser:
                webbrowser.open(f"http://localhost:{dashboard_port}")
        
        console.print()
        console.print("[bold green]Kyra Network is running![/bold green]")
        console.print(f"  API:       http://{host}:{port}")
        console.print(f"  API Docs:  http://{host}:{port}/docs")
        if not no_dashboard:
            console.print(f"  Dashboard: http://localhost:{dashboard_port}")
        console.print()
        console.print("[dim]Press Ctrl+C to stop[/dim]")
        
        # Wait for processes
        for name, process in processes:
            process.wait()
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down...[/yellow]")
    finally:
        # Terminate all processes
        for name, process in processes:
            if process.poll() is None:
                console.print(f"[dim]Stopping {name}...[/dim]")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        
        console.print("[green]Stopped.[/green]")


@app.command()
def stop(
    port: int = typer.Option(8000, "--port", "-p", help="API server port"),
    dashboard_port: int = typer.Option(3000, "--dashboard-port", help="Dashboard port"),
):
    """Stop running server processes on specified ports."""
    import signal
    
    killed = 0
    
    for port_num, service_name in [(port, "API server"), (dashboard_port, "Dashboard")]:
        try:
            # Find process using the port
            result = subprocess.run(
                ["lsof", "-ti", f":{port_num}"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0 and result.stdout.strip():
                pids = result.stdout.strip().split('\n')
                for pid_str in pids:
                    if not pid_str.strip():
                        continue
                    try:
                        pid = int(pid_str.strip())
                        
                        # Try graceful termination first
                        try:
                            os.kill(pid, signal.SIGTERM)
                            time.sleep(0.5)
                            
                            # Check if process still exists
                            try:
                                os.kill(pid, 0)  # Signal 0 just checks if process exists
                                # Still running, force kill
                                console.print(f"[yellow]Process {pid} didn't stop, force killing...[/yellow]")
                                os.kill(pid, signal.SIGKILL)
                                time.sleep(0.3)
                                console.print(f"[green]✓[/green] Force stopped {service_name} (PID {pid}) on port {port_num}")
                            except ProcessLookupError:
                                # Process is gone, success
                                console.print(f"[green]✓[/green] Stopped {service_name} (PID {pid}) on port {port_num}")
                            
                            killed += 1
                        except ProcessLookupError:
                            # Process already dead
                            console.print(f"[dim]Process {pid} already stopped[/dim]")
                    except ValueError:
                        console.print(f"[yellow]Invalid PID: {pid_str}[/yellow]")
                    except PermissionError:
                        console.print(f"[red]Permission denied to kill process {pid}[/red]")
                    except Exception as e:
                        console.print(f"[red]Error stopping process {pid_str}: {e}[/red]")
            else:
                console.print(f"[dim]No process found on port {port_num}[/dim]")
        except FileNotFoundError:
            # lsof not available (Windows)
            console.print(f"[yellow]Cannot auto-detect processes on this OS. Use Ctrl+C to stop.[/yellow]")
            break
        except Exception as e:
            console.print(f"[yellow]Error checking port {port_num}: {e}[/yellow]")
    
    if killed > 0:
        console.print(f"\n[green]Stopped {killed} process(es)[/green]")
    else:
        console.print("[yellow]No running servers found[/yellow]")


@app.command()
def restart(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
    dashboard_port: int = typer.Option(3000, "--dashboard-port", help="Dashboard port"),
    no_dashboard: bool = typer.Option(False, "--no-dashboard", help="Skip dashboard launch"),
    no_browser: bool = typer.Option(False, "--no-browser", help="Don't open browser"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable auto-reload"),
):
    """Restart the Kyra Network server (kills existing processes on ports)."""
    import signal
    
    console.print("[bold blue]Restarting Kyra Network...[/bold blue]")
    
    # First, kill any processes on our ports
    console.print("\n[yellow]Checking for existing processes...[/yellow]")
    
    for port_num, service_name in [(port, "API server"), (dashboard_port, "Dashboard")]:
        try:
            result = subprocess.run(
                ["lsof", "-ti", f":{port_num}"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0 and result.stdout.strip():
                pids = result.stdout.strip().split('\n')
                for pid_str in pids:
                    if not pid_str.strip():
                        continue
                    try:
                        pid = int(pid_str.strip())
                        
                        # Try graceful termination
                        try:
                            os.kill(pid, signal.SIGTERM)
                            time.sleep(0.5)
                            
                            # Check if still running
                            try:
                                os.kill(pid, 0)
                                # Still alive, force kill
                                os.kill(pid, signal.SIGKILL)
                                time.sleep(0.3)
                            except ProcessLookupError:
                                pass  # Successfully killed
                            
                            console.print(f"[green]✓[/green] Killed existing {service_name} (PID {pid}) on port {port_num}")
                        except ProcessLookupError:
                            pass  # Already dead
                    except (ValueError, PermissionError):
                        pass
        except FileNotFoundError:
            # lsof not available, skip
            pass
        except Exception as e:
            console.print(f"[dim]Could not check port {port_num}: {e}[/dim]")
    
    # Wait a moment for ports to be released
    console.print("[dim]Waiting for ports to be released...[/dim]")
    time.sleep(2)
    
    # Now start fresh servers
    console.print("\n[green]Starting fresh servers...[/green]\n")
    
    # Call start with the same parameters
    start(
        host=host,
        port=port,
        dashboard_port=dashboard_port,
        no_dashboard=no_dashboard,
        no_browser=no_browser,
        reload=reload
    )


@app.command()
def kill_port(
    port: int = typer.Argument(..., help="Port number to kill processes on"),
):
    """Kill any process using the specified port."""
    import signal
    
    try:
        result = subprocess.run(
            ["lsof", "-ti", f":{port}"],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0 and result.stdout.strip():
            pids = [p.strip() for p in result.stdout.strip().split('\n') if p.strip()]
            console.print(f"[yellow]Found {len(pids)} process(es) on port {port}[/yellow]")
            
            killed_count = 0
            for pid_str in pids:
                try:
                    pid_int = int(pid_str)
                    
                    # Try graceful termination first
                    try:
                        os.kill(pid_int, signal.SIGTERM)
                        time.sleep(0.5)
                        
                        # Check if still running, force kill if needed
                        try:
                            os.kill(pid_int, 0)  # Check if process exists
                            console.print(f"[yellow]Process {pid_int} still running, force killing...[/yellow]")
                            os.kill(pid_int, signal.SIGKILL)
                            time.sleep(0.3)
                            console.print(f"[green]✓[/green] Force killed process {pid_int} on port {port}")
                        except ProcessLookupError:
                            console.print(f"[green]✓[/green] Killed process {pid_int} on port {port}")
                        
                        killed_count += 1
                    except ProcessLookupError:
                        console.print(f"[dim]Process {pid_int} already stopped[/dim]")
                        
                except ValueError:
                    console.print(f"[yellow]Invalid PID: {pid_str}[/yellow]")
                except PermissionError:
                    console.print(f"[red]Permission denied to kill process {pid_str}[/red]")
                except Exception as e:
                    console.print(f"[red]Error killing process {pid_str}: {e}[/red]")
            
            if killed_count > 0:
                console.print(f"\n[green]Port {port} is now free[/green]")
            else:
                console.print(f"\n[yellow]Could not free port {port}[/yellow]")
        else:
            console.print(f"[dim]No process found on port {port}[/dim]")
    except FileNotFoundError:
        console.print("[red]Error: 'lsof' command not found (not available on this OS)[/red]")
        console.print("[yellow]On Windows, use: netstat -ano | findstr :{port}[/yellow]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")




