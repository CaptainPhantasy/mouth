"""Standalone system tray icon using rumps (no PyQt6/tkinter conflict)."""
import subprocess
import sys
from pathlib import Path


def main():
    """Run a standalone menu bar status item via PyObjC (no Qt/Tk needed)."""
    import objc
    from AppKit import (
        NSApplication, NSStatusBar, NSVariableStatusItemLength,
        NSMenu, NSMenuItem, NSImage, NSApp, NSApplicationActivationPolicyAccessory,
    )
    from PyObjCTools import AppHelper

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)

    status_bar = NSStatusBar.systemStatusBar()
    status_item = status_bar.statusItemWithLength_(NSVariableStatusItemLength)

    # Set icon and title
    icon_path = Path(__file__).parent.parent.parent / "assets" / "logo.png"
    if icon_path.exists():
        icon = NSImage.alloc().initByReferencingFile_(str(icon_path))
        icon.setSize_((18, 18))
        status_item.button().setImage_(icon)
    status_item.button().setTitle_(" MOUTH")

    # Build menu
    menu = NSMenu.alloc().init()

    title_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "My_Whisper - Running", None, ""
    )
    title_item.setEnabled_(False)
    menu.addItem_(title_item)

    menu.addItem_(NSMenuItem.separatorItem())

    quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "Quit", "terminate:", "q"
    )
    menu.addItem_(quit_item)

    status_item.setMenu_(menu)

    AppHelper.runEventLoop()


if __name__ == "__main__":
    main()
