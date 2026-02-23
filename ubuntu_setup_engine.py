import tkinter as tk
from tkinter import messagebox
import subprocess
import os
import tempfile
import threading
import webbrowser
import time
import sys

USER_HOME = os.path.expanduser("~")

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- DATABASE OF PACKAGES & TWEAKS ---
APPS_DB = {
    "Web Browsers": [
        {"name": "Google Chrome", "desc": "Official APT repository installation.", "check": "dpkg -l | grep -q google-chrome-stable", "install": "wget -qO- https://dl.google.com/linux/linux_signing_key.pub | gpg --dearmor | tee /usr/share/keyrings/google-chrome.gpg >/dev/null && echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main' | tee /etc/apt/sources.list.d/google-chrome.list >/dev/null && apt update && apt install -y google-chrome-stable", "uninstall": "apt purge -y google-chrome-stable && rm -f /etc/apt/sources.list.d/google-chrome.list"},
        {"name": "Microsoft Edge", "desc": "Official APT repository installation.", "check": "dpkg -l | grep -q microsoft-edge-stable", "install": "curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor | tee /usr/share/keyrings/microsoft.gpg >/dev/null && echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/edge stable main' | tee /etc/apt/sources.list.d/microsoft-edge.list >/dev/null && apt update && apt install -y microsoft-edge-stable", "uninstall": "apt purge -y microsoft-edge-stable && rm -f /etc/apt/sources.list.d/microsoft-edge.list"},
        {"name": "Brave Browser", "desc": "Privacy-focused browser via official APT.", "check": "dpkg -l | grep -q brave-browser", "install": "curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg && echo 'deb [signed-by=/usr/share/keyrings/brave-browser-archive-keyring.gpg] https://brave-browser-apt-release.s3.brave.com/ stable main' | tee /etc/apt/sources.list.d/brave-browser-release.list && apt update && apt install -y brave-browser", "uninstall": "apt purge -y brave-browser && rm -f /etc/apt/sources.list.d/brave-browser-release.list"},
        {"name": "Purge & Block Firefox", "desc": "Removes Firefox completely and blocks reinstall.", "check": "test -f /etc/apt/preferences.d/no-firefox.pref", "install": "snap remove --purge firefox || true && apt purge -y firefox firefox-esr || true && rm -rf $HOME/.mozilla $HOME/.cache/mozilla $HOME/snap/firefox || true && echo 'Package: firefox*\\nPin: release *\\nPin-Priority: -1' | tee /etc/apt/preferences.d/no-firefox.pref", "uninstall": "rm -f /etc/apt/preferences.d/no-firefox.pref"}
    ],
    "Dev Tools & Utilities": [
        {"name": "Visual Studio Code", "desc": "Microsoft IDE via official APT repo.", "check": "dpkg -l | grep -q code", "install": "wget -qO- https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor | tee /usr/share/keyrings/microsoft-vscode.gpg >/dev/null && echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-vscode.gpg] https://packages.microsoft.com/repos/code stable main' | tee /etc/apt/sources.list.d/vscode.list >/dev/null && apt update && apt install -y code", "uninstall": "apt purge -y code && rm -f /etc/apt/sources.list.d/vscode.list"},
        {"name": "C/C++ Build Tools", "desc": "Installs gcc, gdb, and build-essential.", "check": "dpkg -l | grep -q build-essential", "install": "apt install -y build-essential gdb", "uninstall": "apt purge -y build-essential gdb"},
        {"name": "Scrcpy (Wireless ADB)", "desc": "Android screen mirroring (Snap package).", "check": "snap list | grep -q scrcpy", "install": "snap install scrcpy", "uninstall": "snap remove --purge scrcpy"},
        {"name": "Extension Manager", "desc": "Native tool to install GNOME extensions.", "check": "dpkg -l | grep -q gnome-shell-extension-manager", "install": "apt install -y gnome-shell-extension-manager", "uninstall": "apt purge -y gnome-shell-extension-manager"}
    ],
    "Media & Productivity": [
        {"name": "Flatpak & Flathub Support", "desc": "Enables the Flatpak package manager.", "check": "dpkg -l | grep -q flatpak", "install": "apt install -y flatpak gnome-software-plugin-flatpak && flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo", "uninstall": "apt purge -y flatpak gnome-software-plugin-flatpak"},
        {"name": "Parabolic (Tube Converter)", "desc": "Video downloader (Requires Flatpak!).", "check": "flatpak list | grep -q org.nickvision.tubeconverter", "install": "flatpak install -y flathub org.nickvision.tubeconverter", "uninstall": "flatpak uninstall -y org.nickvision.tubeconverter && rm -rf $HOME/.var/app/org.nickvision.tubeconverter"},
        {"name": "OnlyOffice Editors", "desc": "Microsoft Office alternative via Snap.", "check": "snap list | grep -q onlyoffice-desktopeditors", "install": "snap install onlyoffice-desktopeditors", "uninstall": "snap remove --purge onlyoffice-desktopeditors"},
        {"name": "VLC Media Player", "desc": "The ultimate media player and codecs.", "check": "dpkg -l | grep -q vlc", "install": "echo 'ttf-mscorefonts-installer msttcorefonts/accepted-mscorefonts-eula select true' | debconf-set-selections && apt install -y ubuntu-restricted-extras vlc", "uninstall": "apt purge -y vlc ubuntu-restricted-extras"},
        {"name": "Discord", "desc": "Voice and text chat app via Snap.", "check": "snap list | grep -q discord", "install": "snap install discord", "uninstall": "snap remove --purge discord"},
        {"name": "Cheese (Camera App)", "desc": "Standard GNOME webcam application.", "check": "dpkg -l | grep -q cheese", "install": "apt install -y cheese", "uninstall": "apt purge -y cheese"}
    ],
    "Battery & System Tweaks": [
        {"name": "TLP + Thermald (Intel Battery Tuning)", "desc": "Disables GNOME power profiles, installs TLP.", "check": "dpkg -l | grep -q tlp", "install": "systemctl disable --now power-profiles-daemon || true && apt install -y tlp tlp-rdw powertop thermald && systemctl enable --now tlp && systemctl enable --now thermald && echo 'CPU_SCALING_GOVERNOR_ON_AC=performance\\nCPU_SCALING_GOVERNOR_ON_BAT=powersave\\nCPU_BOOST_ON_AC=1\\nCPU_BOOST_ON_BAT=0' > /etc/tlp.d/99-custom.conf && tlp start", "uninstall": "apt purge -y tlp tlp-rdw powertop thermald && rm -f /etc/tlp.d/99-custom.conf"},
        {"name": "SSD & Memory Optimizer", "desc": "Enables TRIM for SSDs and reduces RAM swap.", "check": "test -f /etc/sysctl.d/99-swappiness.conf", "install": "systemctl enable --now fstrim.timer && echo 'vm.swappiness=10' | tee /etc/sysctl.d/99-swappiness.conf && sysctl -p /etc/sysctl.d/99-swappiness.conf", "uninstall": "rm -f /etc/sysctl.d/99-swappiness.conf"},
        {"name": "UFW Firewall Strict", "desc": "Enables Uncomplicated Firewall.", "check": "ufw status | grep -q 'Status: active'", "install": "apt install -y ufw && ufw default deny incoming && ufw default allow outgoing && ufw --force enable", "uninstall": "ufw --force disable"}
    ]
}

# --- COLOR PALETTE ---
BG_DARK = "#050A1F"
BG_PANEL = "#0A1433"
CYAN = "#00E5FF"
BLUE = "#004488"
GREEN = "#00FF66"
RED = "#FF3333"
WHITE = "#FFFFFF"

class SetupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ubuntu Setup Engine")
        self.root.geometry("950x650")
        self.root.configure(bg=BG_DARK)
        
        # --- NEW LOGO INJECTION ---
        try:
            logo_img = tk.PhotoImage(file=resource_path("logo.png"))
            self.root.iconphoto(True, logo_img)
        except Exception as e:
            print(f"Logo skipped: {e}")
        # --------------------------
        
        self.install_vars = {}
        self.purge_vars = {}
        
        self.build_ui()
        self.scan_system()

    def draw_gradient(self, canvas, width, height):
        for i in range(height):
            r = 0
            g = int((i / height) * 150)
            b = int(50 + (i / height) * 150)
            color = f'#{r:02x}{g:02x}{b:02x}'
            canvas.create_line(0, i, width, i, fill=color)

    def build_ui(self):
        # Sidebar
        self.sidebar = tk.Canvas(self.root, width=220, highlightthickness=0)
        self.sidebar.pack(side="left", fill="y")
        self.draw_gradient(self.sidebar, 220, 1000)
        
        self.sidebar.create_text(110, 40, text="UBUNTU\nENGINE", fill=CYAN, font=("Helvetica", 18, "bold"), justify="center")
        
        self.btn_inst = tk.Button(self.sidebar, text="📦 Install Apps", font=("Helvetica", 12, "bold"), bg=BLUE, fg=WHITE, bd=0, activebackground=CYAN, command=lambda: self.show_frame(self.frame_install))
        self.sidebar.create_window(110, 120, window=self.btn_inst, width=180, height=40)
        
        self.btn_purge = tk.Button(self.sidebar, text="💀 Deep Purge", font=("Helvetica", 12, "bold"), bg=BG_DARK, fg=RED, bd=0, activebackground=RED, command=lambda: self.show_frame(self.frame_purge))
        self.sidebar.create_window(110, 180, window=self.btn_purge, width=180, height=40)
        
        self.btn_tools = tk.Button(self.sidebar, text="⚙️ Utilities", font=("Helvetica", 12, "bold"), bg=BG_DARK, fg=CYAN, bd=0, activebackground=CYAN, command=lambda: self.show_frame(self.frame_tools))
        self.sidebar.create_window(110, 240, window=self.btn_tools, width=180, height=40)
        
        self.btn_log = tk.Button(self.sidebar, text="📝 Execution Log", font=("Helvetica", 12, "bold"), bg=BG_DARK, fg=WHITE, bd=0, activebackground=CYAN, command=lambda: self.show_frame(self.frame_log))
        self.sidebar.create_window(110, 300, window=self.btn_log, width=180, height=40)
        
        self.sidebar.create_text(110, 560, text="Developer:", fill=WHITE, font=("Helvetica", 10))
        self.sidebar.create_text(110, 580, text="Md Shoaib Mahmud", fill=CYAN, font=("Helvetica", 11, "bold"))
        web_btn = tk.Button(self.sidebar, text="shoaib.pro.bd", bg=BG_PANEL, fg=GREEN, bd=0, command=lambda: webbrowser.open_new("http://shoaib.pro.bd"))
        self.sidebar.create_window(110, 610, window=web_btn)

        self.container = tk.Frame(self.root, bg=BG_DARK)
        self.container.pack(side="right", fill="both", expand=True)
        
        self.frame_install = tk.Frame(self.container, bg=BG_DARK)
        self.frame_purge = tk.Frame(self.container, bg=BG_DARK)
        self.frame_tools = tk.Frame(self.container, bg=BG_DARK)
        self.frame_log = tk.Frame(self.container, bg=BG_DARK)
        
        self.setup_install_ui()
        self.setup_purge_ui()
        self.setup_tools_ui()
        self.setup_log_ui()
        self.show_frame(self.frame_install)

    def show_frame(self, frame):
        for f in (self.frame_install, self.frame_purge, self.frame_tools, self.frame_log): f.pack_forget()
        frame.pack(fill="both", expand=True)

    def create_scrollable(self, parent):
        canvas = tk.Canvas(parent, bg=BG_DARK, highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview, bg=BG_PANEL)
        scrollable_frame = tk.Frame(canvas, bg=BG_DARK)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True, padx=20, pady=20)
        scrollbar.pack(side="right", fill="y")
        return scrollable_frame

    def setup_install_ui(self):
        self.inst_inner = self.create_scrollable(self.frame_install)
        tk.Button(self.frame_install, text="🚀 Execute Selected Installations", font=("Helvetica", 14, "bold"), bg=GREEN, fg="black", bd=0, command=self.run_installs).pack(side="bottom", fill="x", ipady=10)

    def setup_purge_ui(self):
        self.purge_inner = self.create_scrollable(self.frame_purge)
        tk.Button(self.frame_purge, text="💀 Execute Deep Purge", font=("Helvetica", 14, "bold"), bg=RED, fg="white", bd=0, command=self.run_purges).pack(side="bottom", fill="x", ipady=10)

    def setup_tools_ui(self):
        tk.Label(self.frame_tools, text="GNOME Wallpaper Injector", font=("Helvetica", 16, "bold"), bg=BG_DARK, fg=CYAN).pack(pady=(40, 10))
        tk.Label(self.frame_tools, text="Replaces system defaults with your custom images and generates the XML catalog.", bg=BG_DARK, fg=WHITE, wraplength=500).pack()
        tk.Button(self.frame_tools, text="Inject Wallpapers", font=("Helvetica", 12, "bold"), bg=BLUE, fg=WHITE, bd=0, command=self.run_wallpaper_engine).pack(pady=20, ipadx=20, ipady=10)

    def setup_log_ui(self):
        # Progress Bar Canvas
        self.prog_canvas = tk.Canvas(self.frame_log, height=25, bg=BG_PANEL, highlightthickness=0)
        self.prog_canvas.pack(fill="x", padx=10, pady=(10, 0))
        self.prog_bar = self.prog_canvas.create_rectangle(0, 0, 0, 25, fill=GREEN)
        self.prog_text = self.prog_canvas.create_text(360, 12, text="0%", fill=WHITE, font=("Helvetica", 11, "bold"))
        
        # Log Text Box
        self.log_text = tk.Text(self.frame_log, bg="#000000", fg=GREEN, font=("Consolas", 10), bd=0, highlightthickness=0)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=10)

    def update_progress(self, percent):
        width = self.prog_canvas.winfo_width()
        fill_width = (percent / 100) * width
        self.prog_canvas.coords(self.prog_bar, 0, 0, fill_width, 25)
        self.prog_canvas.itemconfig(self.prog_text, text=f"{int(percent)}%")
        self.root.update_idletasks()

    def scan_system(self):
        for widget in self.inst_inner.winfo_children(): widget.destroy()
        for widget in self.purge_inner.winfo_children(): widget.destroy()
        self.log_safe("Scanning system state... Please wait.\n")
        self.update_progress(0)
        
        for category, apps in APPS_DB.items():
            tk.Label(self.inst_inner, text=category, font=("Helvetica", 14, "bold"), bg=BG_DARK, fg=CYAN).pack(anchor="w", pady=(15,5))
            tk.Label(self.purge_inner, text=category, font=("Helvetica", 14, "bold"), bg=BG_DARK, fg=RED).pack(anchor="w", pady=(15,5))
            
            for app in apps:
                is_installed = subprocess.run(app["check"], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
                if not is_installed:
                    var = tk.BooleanVar()
                    self.install_vars[app["name"]] = {"var": var, "cmd": app["install"]}
                    cb = tk.Checkbutton(self.inst_inner, text=f" {app['name']} - {app['desc']}", variable=var, bg=BG_DARK, fg=WHITE, selectcolor=BG_PANEL, activebackground=BG_DARK, activeforeground=CYAN, font=("Helvetica", 10))
                    cb.pack(anchor="w", padx=10, pady=2)
                else:
                    var = tk.BooleanVar()
                    self.purge_vars[app["name"]] = {"var": var, "cmd": app["uninstall"]}
                    cb = tk.Checkbutton(self.purge_inner, text=f" {app['name']} - {app['desc']}", variable=var, bg=BG_DARK, fg=WHITE, selectcolor=BG_PANEL, activebackground=BG_DARK, activeforeground=RED, font=("Helvetica", 10))
                    cb.pack(anchor="w", padx=10, pady=2)
                    tk.Label(self.inst_inner, text=f"   ✔️ {app['name']} (Already Installed)", bg=BG_DARK, fg=GREEN, font=("Helvetica", 10, "italic")).pack(anchor="w", padx=10, pady=2)
        self.log_safe("Scan complete. UI Updated.\n")

    def run_wallpaper_engine(self):
        msg = f"WARNING: \n\nEnsure your images are located EXACTLY in:\n{USER_HOME}/Downloads/wallpapers/\n\nThis will delete all current system wallpapers. Proceed?"
        if messagebox.askyesno("Wallpaper Engine", msg):
            self.show_frame(self.frame_log)
            self.update_progress(0)
            script = f"""
            SOURCE_DIR="{USER_HOME}/Downloads/wallpapers"
            TARGET_DIR="/usr/share/backgrounds"
            XML_DIR="/usr/share/gnome-background-properties"
            XML_FILE="$XML_DIR/custom-wallpapers.xml"
            if [ ! -d "$SOURCE_DIR" ]; then echo "ERROR: Folder $SOURCE_DIR not found!"; exit 1; fi
            rm -rf "$TARGET_DIR"/*
            cp -a "$SOURCE_DIR/." "$TARGET_DIR/"
            chown -R root:root "$TARGET_DIR"
            chmod -R 755 "$TARGET_DIR"
            mkdir -p "$XML_DIR"
            echo '<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE wallpapers SYSTEM "gnome-wp-list.dtd"><wallpapers>' > "$XML_FILE"
            for img in "$TARGET_DIR"/*; do
                if [ -f "$img" ]; then
                    filename=$(basename "$img")
                    name="${{filename%.*}}"
                    echo "  <wallpaper deleted=\\"false\\"><name>$name</name><filename>$img</filename><options>zoom</options></wallpaper>" >> "$XML_FILE"
                fi
            done
            echo '</wallpapers>' >> "$XML_FILE"
            chmod 644 "$XML_FILE"
            killall gnome-control-center || true
            echo "[PROGRESS] 1/1"
            echo "✅ Wallpapers successfully injected."
            """
            self.execute_script(script)

    def run_installs(self):
        tasks = [(name, data["cmd"]) for name, data in self.install_vars.items() if data["var"].get()]
        if not tasks: return
        self.show_frame(self.frame_log)
        self.update_progress(0)
        self.log_text.delete(1.0, tk.END)
        
        lines = []
        total_steps = len(tasks) + 1 # +1 for the final cleanup
        for i, (name, cmd) in enumerate(tasks, 1):
            lines.append(f"echo '--- Installing: {name} ---'")
            lines.append(cmd)
            lines.append(f"echo '[PROGRESS] {i}/{total_steps}'")
            
        lines.append("echo '--- Running Cleanup ---'")
        lines.append("apt autoremove -y && apt clean")
        lines.append(f"echo '[PROGRESS] {total_steps}/{total_steps}'")
        lines.append("echo '✅ INSTALLATIONS COMPLETE!'")
        
        self.execute_script("\n".join(lines))

    def run_purges(self):
        tasks = [(name, data["cmd"]) for name, data in self.purge_vars.items() if data["var"].get()]
        if not tasks: return
        if not messagebox.askyesno("Confirm Purge", "Permanently delete selected apps and configs?"): return
        
        self.show_frame(self.frame_log)
        self.update_progress(0)
        self.log_text.delete(1.0, tk.END)
        
        lines = []
        total_steps = len(tasks) + 1
        for i, (name, cmd) in enumerate(tasks, 1):
            lines.append(f"echo '--- Purging: {name} ---'")
            lines.append(cmd)
            lines.append(f"echo '[PROGRESS] {i}/{total_steps}'")
            
        lines.append("echo '--- Running Deep Cleanup ---'")
        lines.append("apt autoremove --purge -y && apt clean")
        lines.append(f"echo '[PROGRESS] {total_steps}/{total_steps}'")
        lines.append("echo '✅ DEEP PURGE COMPLETE!'")
        
        self.execute_script("\n".join(lines))

    def execute_script(self, bash_commands):
        script_content = f"#!/usr/bin/env bash\nset -e\n{bash_commands}"
        fd, path = tempfile.mkstemp(suffix=".sh")
        with open(fd, 'w') as f: 
            f.write(script_content)
        os.chmod(path, 0o755)

        def task():
            self.log_safe("--- Waiting for Authentication (Check Popup) ---\n")
            
            # Using pkexec for native GUI password prompt. Reading stdout to update progress.
            process = subprocess.Popen(['pkexec', 'bash', path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            
            for line in iter(process.stdout.readline, ''):
                if line.startswith("[PROGRESS]"):
                    try:
                        # Parse the "[PROGRESS] 1/4" tag injected by our script
                        fraction = line.strip().split()[1]
                        current, total = map(int, fraction.split('/'))
                        pct = (current / total) * 100
                        self.root.after(0, self.update_progress, pct)
                    except:
                        pass
                else:
                    self.log_safe(line)
            
            process.wait()
            os.remove(path)
            self.log_safe("\n--- Operation Finished ---\n")
            self.root.after(0, self.scan_system)

        threading.Thread(target=task, daemon=True).start()

    def log_safe(self, text):
        # Thread-safe logging
        self.root.after(0, self.log, text)
        
    def log(self, text):
        self.log_text.insert(tk.END, text)
        self.log_text.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = SetupApp(root)
    root.mainloop()