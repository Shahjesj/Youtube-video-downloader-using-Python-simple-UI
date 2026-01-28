import yt_dlp
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import os
import time
from datetime import datetime

# Global variables
resolution_options = ['360p (H.264)', '480p (H.264)', '720p (H.264)', '1080p (H.264)']
pause_flag = False
cancel_flag = False

def toggle_pause_resume():
    global pause_flag
    pause_flag = not pause_flag
    pause_button.config(text="Resume" if pause_flag else "Pause")
    status_label.config(text="Paused" if pause_flag else "Resuming...", foreground="orange" if pause_flag else "blue")

def cancel_download():
    global cancel_flag
    cancel_flag = True
    status_label.config(text="Download Cancelled", foreground="orange")
    download_button.config(state=tk.NORMAL)
    pause_button.config(state=tk.NORMAL)

def safe_divide(a, b):
    """Safely handle division when values might be None"""
    if a is None or b is None or b == 0:
        return None
    return a / b

def progress_hook(d):
    global cancel_flag, pause_flag

    if cancel_flag:
        return

    while pause_flag:
        time.sleep(0.5)
        if cancel_flag:
            return

    if d['status'] == 'downloading':
        try:
            # Safely calculate all values
            downloaded_bytes = d.get('downloaded_bytes')
            total_bytes = d.get('total_bytes')
            speed_bytes = d.get('speed', 0)
            
            # Convert to MB
            downloaded = safe_divide(downloaded_bytes, 1024*1024) if downloaded_bytes else 0
            total = safe_divide(total_bytes, 1024*1024) if total_bytes else None
            speed = safe_divide(speed_bytes, 1024*1024) if speed_bytes else 0
            
            # Update downloaded amount
            downloaded_label.config(text=f"Downloaded: {downloaded:.2f} MB" if downloaded is not None else "Downloaded: Calculating...")
            
            # Update total size if available
            if total is not None:
                total_label.config(text=f"Total: {total:.2f} MB")
                progress = safe_divide(downloaded_bytes, total_bytes) * 100 if downloaded_bytes and total_bytes else 0
                progress_var.set(progress if progress is not None else 0)
                progress_percent.config(text=f"{progress:.1f}%" if progress is not None else "--%")
                
                # Calculate ETA if we have speed and remaining data
                if speed and total and downloaded:
                    remaining = total - downloaded
                    eta_seconds = safe_divide(remaining, speed)
                    if eta_seconds:
                        eta_str = str(datetime.utcfromtimestamp(eta_seconds).strftime('%H:%M:%S'))
                        eta_label.config(text=f"ETA: {eta_str}")
            else:
                total_label.config(text="Total: Calculating...")
                progress_var.set(0)
                progress_percent.config(text="--%")
                eta_label.config(text="ETA: --:--:--")
            
            # Always update speed if available
            speed_label.config(text=f"Speed: {speed:.2f} MB/s" if speed is not None else "Speed: Calculating...")
            
        except Exception as e:
            print(f"Progress update error: {e}")
        finally:
            root.update()

def download_video():
    global cancel_flag, pause_flag
    cancel_flag = False
    pause_flag = False

    video_url = url_entry.get().strip()
    chosen_resolution = resolution_var.get().split(' ')[0]  # Get just the resolution number
    download_path = path_var.get()

    if not download_path:
        messagebox.showerror("Error", "Please select a download directory")
        return
    if not video_url:
        messagebox.showerror("Error", "Please enter a YouTube URL")
        return

    # Reset UI
    download_button.config(state=tk.DISABLED)
    pause_button.config(state=tk.NORMAL)
    cancel_button.config(state=tk.NORMAL)
    progress_var.set(0)
    progress_percent.config(text="0%")
    status_label.config(text="Preparing download...", foreground="blue")
    
    # Clear previous progress
    downloaded_label.config(text="Downloaded: 0 MB")
    total_label.config(text="Total: 0 MB")
    speed_label.config(text="Speed: 0 MB/s")
    eta_label.config(text="ETA: --:--:--")
    
    root.update()  # Force UI update before download starts

    options = {
        'format': f'bv*[height<={chosen_resolution}][vcodec^=avc1]+ba/b[height<={chosen_resolution}]',
        'outtmpl': os.path.join(download_path, '%(title)s.%(ext)s'),
        'merge_output_format': 'mp4',
        'postprocessors': [
            {
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4',
            },
            {
                'key': 'FFmpegMetadata'
            }
        ],
        'postprocessor_args': [
            '-r', '30',                   # Force 30fps
            '-vsync', 'cfr',              # Constant frame rate
            '-movflags', '+faststart',    # Enable streaming
            '-c:v', 'libx264',            # H.264 codec
            '-preset', 'fast',            # Balanced encoding
            '-crf', '23',                 # Quality setting
            '-pix_fmt', 'yuv420p',        # Standard pixel format
        ],
        'progress_hooks': [progress_hook],
        'retries': 10,
        'fragment_retries': 10,
        'extract_flat': False,
        'quiet': True,
        'no_warnings': True
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            # First extract info to get video title
            try:
                info = ydl.extract_info(video_url, download=False)
                video_title = info.get('title', 'video')
                status_label.config(text=f"Downloading: {video_title[:30]}...")
                root.update()
            except Exception as e:
                status_label.config(text="Failed to get video info", foreground="red")
                messagebox.showerror("Error", f"Failed to get video information: {str(e)}")
                return
            
            # Then perform the download
            try:
                ydl.download([video_url])
            except Exception as e:
                if not cancel_flag:
                    raise e
        
        if not cancel_flag:
            status_label.config(text="Download Complete!", foreground="green")
            messagebox.showinfo("Success", f"Successfully downloaded:\n{video_title}")
    except Exception as e:
        if not cancel_flag:
            status_label.config(text="Download Failed", foreground="red")
            messagebox.showerror("Error", f"Download failed: {str(e)}")
    finally:
        download_button.config(state=tk.NORMAL)
        pause_button.config(state=tk.DISABLED)
        cancel_button.config(state=tk.DISABLED)
        if cancel_flag:
            status_label.config(text="Ready", foreground="black")

# Create main window
root = tk.Tk()
root.title("YouTube Video Downloader (Premiere Pro Compatible)")
root.geometry("700x520")
root.resizable(False, False)

# Style configuration
style = ttk.Style()
style.configure('TFrame', background='#f0f0f0')
style.configure('TLabel', background='#f0f0f0')

# Button styles with black text
style.configure('Download.TButton', foreground='black', background='#4CAF50', font=('Helvetica', 10, 'bold'))
style.map('Download.TButton', background=[('active', '#45a049')])

style.configure('Pause.TButton', foreground='black', background='#FFC107', font=('Helvetica', 10))
style.map('Pause.TButton', background=[('active', '#e6b800')])

style.configure('Cancel.TButton', foreground='black', background='#F44336', font=('Helvetica', 10))
style.map('Cancel.TButton', background=[('active', '#d32f2f')])

# Main frame
main_frame = ttk.Frame(root, padding="15")
main_frame.pack(fill=tk.BOTH, expand=True)

# URL Section
url_frame = ttk.LabelFrame(main_frame, text="Video URL", padding=10)
url_frame.pack(fill=tk.X, pady=5)

url_entry = ttk.Entry(url_frame, width=70)
url_entry.pack(fill=tk.X)

# Settings Section
settings_frame = ttk.LabelFrame(main_frame, text="Download Settings", padding=10)
settings_frame.pack(fill=tk.X, pady=5)

# Resolution
ttk.Label(settings_frame, text="Resolution:").grid(row=0, column=0, sticky=tk.W, padx=5)
resolution_var = tk.StringVar(value=resolution_options[2])
resolution_menu = ttk.Combobox(settings_frame, textvariable=resolution_var, 
                              values=resolution_options, state='readonly', width=15)
resolution_menu.grid(row=0, column=1, sticky=tk.W, padx=5)

# Download Location
ttk.Label(settings_frame, text="Save to:").grid(row=1, column=0, sticky=tk.W, padx=5)
path_var = tk.StringVar()
path_entry = ttk.Entry(settings_frame, textvariable=path_var, state='readonly', width=45)
path_entry.grid(row=1, column=1, padx=5)
ttk.Button(settings_frame, text="Browse", command=lambda: path_var.set(filedialog.askdirectory())).grid(row=1, column=2)

# Progress Section
progress_frame = ttk.LabelFrame(main_frame, text="Download Progress", padding=10)
progress_frame.pack(fill=tk.X, pady=5)

# Progress bar and percentage
progress_bar_frame = ttk.Frame(progress_frame)
progress_bar_frame.pack(fill=tk.X, pady=5)

progress_var = tk.DoubleVar()
progress_bar = ttk.Progressbar(progress_bar_frame, variable=progress_var, maximum=100, length=450)
progress_bar.pack(side=tk.LEFT, expand=True)

progress_percent = ttk.Label(progress_bar_frame, text="0%", width=5)
progress_percent.pack(side=tk.RIGHT)

# Progress labels
progress_labels_top = ttk.Frame(progress_frame)
progress_labels_top.pack(fill=tk.X)

downloaded_label = ttk.Label(progress_labels_top, text="Downloaded: 0 MB")
downloaded_label.pack(side=tk.LEFT, padx=5)

speed_label = ttk.Label(progress_labels_top, text="Speed: 0 MB/s")
speed_label.pack(side=tk.LEFT, padx=5)

eta_label = ttk.Label(progress_labels_top, text="ETA: --:--:--")
eta_label.pack(side=tk.RIGHT, padx=5)

progress_labels_bottom = ttk.Frame(progress_frame)
progress_labels_bottom.pack(fill=tk.X)

total_label = ttk.Label(progress_labels_bottom, text="Total: 0 MB")
total_label.pack(side=tk.LEFT, padx=5)

# Status label
status_label = ttk.Label(main_frame, text="Ready", font=('Helvetica', 10, 'bold'))
status_label.pack(pady=5)

# Button Section
button_frame = ttk.Frame(main_frame)
button_frame.pack(pady=15)

download_button = ttk.Button(
    button_frame, 
    text="DOWNLOAD", 
    style='Download.TButton',
    command=lambda: threading.Thread(target=download_video, daemon=True).start()
)
download_button.pack(side=tk.LEFT, padx=10, ipadx=10)

pause_button = ttk.Button(
    button_frame, 
    text="PAUSE", 
    style='Pause.TButton',
    state=tk.DISABLED,
    command=toggle_pause_resume
)
pause_button.pack(side=tk.LEFT, padx=10, ipadx=10)

cancel_button = ttk.Button(
    button_frame, 
    text="CANCEL", 
    style='Cancel.TButton',
    state=tk.DISABLED,
    command=cancel_download
)
cancel_button.pack(side=tk.LEFT, padx=10, ipadx=10)

# Start the application
root.mainloop()