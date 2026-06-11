"""
Servicio de actualización automática de yt-dlp.
"""
import asyncio

from debug import debug, info, warning, error

_update_lock = asyncio.Lock()


async def get_ytdlp_version():
    proc = await asyncio.create_subprocess_exec(
        "yt-dlp", "--version",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode == 0:
        return stdout.decode().strip()
    return None


async def update_ytdlp():
    """Actualiza yt-dlp vía pip. Retorna True si la actualización fue exitosa."""
    async with _update_lock:
        current_version = await get_ytdlp_version()
        if current_version:
            debug(f"[YT-DLP] Current version: {current_version}")

        debug("[YT-DLP] Updating yt-dlp via pip...")
        proc = await asyncio.create_subprocess_exec(
            "pip3", "install", "--no-cache-dir", "--break-system-packages", "-U", "yt-dlp",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            stderr_text = stderr.decode().strip()
            warning(f"[YT-DLP] Update failed (exit code {proc.returncode}): {stderr_text}")
            return False

        new_version = await get_ytdlp_version()
        if new_version and new_version != current_version:
            info(f"[YT-DLP] Updated: {current_version} -> {new_version}")
        elif new_version:
            info(f"[YT-DLP] Already up to date (version {new_version})")
        else:
            info("[YT-DLP] Update completed")

        if stdout:
            debug(f"[YT-DLP] pip stdout: {stdout.decode().strip()}")

        return True


def has_active_downloads(active_tasks):
    """Comprueba si hay descargas o procesos activos en curso."""
    for item in active_tasks.values():
        if isinstance(item, asyncio.Task) and not item.done():
            return True
        if isinstance(item, asyncio.subprocess.Process) and item.returncode is None:
            return True
    return False


async def ytdlp_updater_loop(active_tasks, interval_seconds):
    """Bucle periódico que actualiza yt-dlp cuando no hay descargas activas."""
    while True:
        await asyncio.sleep(interval_seconds)

        if has_active_downloads(active_tasks):
            debug("[YT-DLP] Skipping periodic update: downloads in progress")
            continue

        try:
            await update_ytdlp()
        except Exception as e:
            error(f"[YT-DLP] Periodic update failed: {e}")
