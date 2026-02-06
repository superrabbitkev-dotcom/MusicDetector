import asyncio
import threading
import time
import urllib.parse
from pypresence import Presence
from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as SessionManager
from pystray import Icon, Menu, MenuItem
from PIL import Image, ImageDraw

# --- CONFIG ---
CLIENT_ID = 'YOUR_CLIENT_ID_HERE' 
is_running = True

async def get_media_info():
    """Fetches current media info from Windows System Media Transport Controls."""
    try:
        sessions = await SessionManager.request_async()
        current_session = sessions.get_current_session()
        if current_session:
            info = await current_session.try_get_media_properties_async()
            playback = current_session.get_playback_info()
            
            # 4 = Playing, 5 = Paused
            if playback.playback_status == 4:
                return {
                    "title": info.title,
                    "artist": info.artist,
                }
    except Exception as e:
        print(f"Media Fetch Error: {e}")
    return None

def rpc_worker():
    """Background thread to handle Discord Rich Presence updates."""
    rpc = Presence(CLIENT_ID)
    connected = False

    while is_running:
        try:
            if not connected:
                rpc.connect()
                connected = True
                print("Connected to Discord")

            song_data = asyncio.run(get_media_info())
            
            if song_data:
                title, artist = song_data['title'], song_data['artist']
                query = urllib.parse.quote(f"{title} {artist}")
                
                rpc.update(
                    details=title[:128],
                    state=f"by {artist[:128]}",
                    large_image="music_icon", # Ensure this exists in your Discord Dev Portal
                    buttons=[{"label": "Search on YouTube", "url": f"https://www.youtube.com/results?search_query={query}"}]
                )
            else:
                rpc.clear()
        except Exception as e:
            print(f"RPC Error: {e}")
            connected = False # Reset connection on error
        
        time.sleep(15) # Discord Rate Limit is 15 seconds

def create_simple_icon():
    """Creates a basic placeholder icon for the system tray."""
    image = Image.new('RGB', (64, 64), (114, 137, 218))
    d = ImageDraw.Draw(image)
    d.rectangle([16, 16, 48, 48], fill=(255, 255, 255))
    return image

def exit_action(icon):
    global is_running
    is_running = False
    icon.stop()

if __name__ == "__main__":
    # Start the Discord logic in a background thread
    threading.Thread(target=rpc_worker, daemon=True).start()

    # Create a System Tray icon so the app can be managed
    icon = Icon("MediaRPC", create_simple_icon(), menu=Menu(
        MenuItem("Exit", exit_action)
    ))
    icon.run()
