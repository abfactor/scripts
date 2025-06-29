#!/bin/env python

applications = [
    # Tools
    'org.fcitx.Fcitx5',
    'org.fcitx.Fcitx5.Addon.ChineseAddons',
    'org.localsend.localsend_app',
    'com.rustdesk.RustDesk',
    # Graphics
    'io.github.celluloid_player.Celluloid',
    'org.inkscape.Inkscape',
    'org.gimp.GIMP',
    'org.blender.Blender', # Learnning Blender
    # Internet
    'org.qbittorrent.qBittorrent',
    'com.google.Chrome',
    # Games
    'com.valvesoftware.Steam',
    # Utils
    'com.mattjakeman.ExtensionManager',
    'com.github.tchx84.Flatseal',
    # Office
    'org.mozilla.Thunderbird',
    'org.onlyoffice.desktopeditors', # Libreoffce is too bloted
    # Readers
    'org.kde.okular',
    'com.github.johnfactotum.Foliate',
    'org.zealdocs.Zeal',
    # IM
    'org.telegram.desktop',
    'com.tencent.WeChat'
]

import subprocess

def precheck(app: str) -> bool:
    cmd = ['flatpak', 'info',]
    cmd.append(app)
    dev = subprocess.DEVNULL
    result = subprocess.run(cmd, stdout=dev, stderr=dev)
    if result.returncode == 0:
        return True
    else:
        return False

def flatpak_install(app: str) -> None:
    cmd = ['flatpak', 'install', '-y']
    cmd.append(app)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("\n\nFailed install: {}\n\n".format(app))

for app in applications:
    if precheck(app) == True:
        print("Already installd: {}".format(app))
    else:
        flatpak_install(app)
