import os
import subprocess
import re

def change_volume(action):
    """Adjusts Windows master volume using pycaw API if available."""
    try:
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = interface.QueryInterface(IAudioEndpointVolume)
        
        if action == "mute":
            volume.SetMute(1, None)
            return "System volume muted."
        elif action == "unmute":
            volume.SetMute(0, None)
            return "System volume unmuted."
        else:
            current = volume.GetMasterVolumeLevelScalar()
            if action == "up":
                new_vol = min(1.0, current + 0.15)
                volume.SetMasterVolumeLevelScalar(new_vol, None)
                return f"Volume increased to {int(new_vol * 100)}%."
            elif action == "down":
                new_vol = max(0.0, current - 0.15)
                volume.SetMasterVolumeLevelScalar(new_vol, None)
                return f"Volume decreased to {int(new_vol * 100)}%."
    except Exception as e:
        # Fallback using shell commands/sound keys if pycaw encounters setup errors
        print(f"[Volume Error]: {e}")
        return "Could not adjust system volume. Verification of Audio Speaker drivers needed."

def run(state):
    query = state["input"].strip()
    query_lower = query.lower()
    
    # 1. Power Operations
    if "shut down" in query_lower or "shutdown" in query_lower:
        try:
            os.system("shutdown /s /t 60")
            return {"output": "🖥️ System shutdown scheduled in 60 seconds. Say 'abort shutdown' or type 'abort' to cancel."}
        except Exception as e:
            return {"output": f"❌ Failed to run shutdown: {e}"}
            
    elif "restart" in query_lower:
        try:
            os.system("shutdown /r /t 60")
            return {"output": "🖥️ System restart scheduled in 60 seconds. Say 'abort shutdown' or type 'abort' to cancel."}
        except Exception as e:
            return {"output": f"❌ Failed to run restart: {e}"}
            
    elif "abort" in query_lower or "cancel shutdown" in query_lower or "cancel restart" in query_lower:
        try:
            os.system("shutdown /a")
            return {"output": "✅ Scheduled power operations cancelled successfully."}
        except Exception as e:
            return {"output": f"❌ Failed to abort scheduled shutdown/restart: {e}"}
            
    elif "lock screen" in query_lower or "lock pc" in query_lower or "lock laptop" in query_lower or "lock computer" in query_lower:
        try:
            # Invokes Lock WorkStation DLL wrapper
            subprocess.run("rundll32.exe user32.dll,LockWorkStation", shell=True)
            return {"output": "🔒 Workstation locked successfully."}
        except Exception as e:
            return {"output": f"❌ Failed to lock workstation: {e}"}

    # 2. Volume Controls
    elif "volume up" in query_lower or "increase volume" in query_lower or "raise volume" in query_lower:
        res = change_volume("up")
        return {"output": f"🔊 {res}"}
        
    elif "volume down" in query_lower or "decrease volume" in query_lower or "lower volume" in query_lower:
        res = change_volume("down")
        return {"output": f"🔉 {res}"}
        
    elif "mute" in query_lower and "unmute" not in query_lower:
        res = change_volume("mute")
        return {"output": f"🔇 {res}"}
        
    elif "unmute" in query_lower:
        res = change_volume("unmute")
        return {"output": f"🔊 {res}"}

    # 3. Custom File/Folder Opening
    file_match = re.search(r"open (file|folder) (.*)$", query_lower)
    if file_match:
        raw_path = file_match.group(2).strip()
        # Strip wrapping string quotation marks
        clean_path = raw_path.strip('\'"')
        
        if os.path.exists(clean_path):
            try:
                os.startfile(clean_path)
                return {"output": f"📂 System action: Opening `{clean_path}`"}
            except Exception as e:
                return {"output": f"❌ System failed to launch path: {e}"}
        else:
            return {"output": f"❌ The absolute file path `{clean_path}` could not be found. Please check spelling."}

    # 4. Standard Tool Openers
    elif "notepad" in query_lower:
        try:
            subprocess.Popen("notepad.exe")
            return {"output": "📝 Opening Notepad editor..."}
        except Exception as e:
            return {"output": f"❌ Notepad failed to launch: {e}"}
            
    elif "paint" in query_lower:
        try:
            subprocess.Popen("mspaint.exe")
            return {"output": "🎨 Opening Microsoft Paint..."}
        except Exception as e:
            return {"output": f"❌ MS Paint failed to launch: {e}"}
            
    elif "calculator" in query_lower or "calc" in query_lower:
        try:
            subprocess.Popen("calc.exe")
            return {"output": "🧮 Opening Calculator..."}
        except Exception as e:
            return {"output": f"❌ Calculator failed to launch: {e}"}
            
    elif "chrome" in query_lower or "browser" in query_lower or "youtube" in query_lower:
        try:
            import webbrowser
            target = "https://youtube.com" if "youtube" in query_lower else "https://google.com"
            label = "YouTube" if "youtube" in query_lower else "default web browser"
            webbrowser.open(target)
            return {"output": f"🌐 Opening {label}..."}
        except Exception as e:
            return {"output": f"❌ Browser launcher failed: {e}"}
            
    elif "explorer" in query_lower or "my computer" in query_lower or "this pc" in query_lower:
        try:
            subprocess.Popen("explorer.exe")
            return {"output": "📁 Opening File Explorer..."}
        except Exception as e:
            return {"output": f"❌ File Explorer failed to launch: {e}"}

    # 5. Fallback Command Notice
    return {"output": "🖥️ OS Agent: I recognized the system trigger but could not identify the targeted action. Try: 'open notepad', 'mute volume', 'lock laptop', or 'open file D:\\document.pdf'."}
