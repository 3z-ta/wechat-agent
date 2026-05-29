"""Install the WeChat Agent as a Windows Service for auto-start on boot.

Usage:
    python install_windows_service.py install
    python install_windows_service.py remove
    python install_windows_service.py start
    python install_windows_service.py stop

Alternative: Use Windows Task Scheduler (simpler, no admin required):
    1. Open Task Scheduler
    2. Create Basic Task -> "WeChat Agent"
    3. Trigger: At system startup
    4. Action: Start a program
       Program: python
       Arguments: run.py
       Start in: C:\Users\<your-name>\wechat_agent
"""

import sys
import os
from pathlib import Path

SERVICE_NAME = "WeChatAgent"
SERVICE_DISPLAY_NAME = "WeChat Agent - 公众号智能体"
SERVICE_DESCRIPTION = "Automated WeChat Official Account article generation and publishing agent"


def install():
    """Install as Windows service."""
    try:
        import win32serviceutil
        import win32service
        import win32event
        import servicemanager
    except ImportError:
        print("Error: pywin32 is required. Run: pip install pywin32")
        sys.exit(1)

    class WeChatAgentService(win32serviceutil.ServiceFramework):
        _svc_name_ = SERVICE_NAME
        _svc_display_name_ = SERVICE_DISPLAY_NAME
        _svc_description_ = SERVICE_DESCRIPTION

        def __init__(self, args):
            win32serviceutil.ServiceFramework.__init__(self, args)
            self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)

        def SvcStop(self):
            self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
            win32event.SetEvent(self.hWaitStop)

        def SvcDoRun(self):
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STARTED,
                (self._svc_name_, ""),
            )
            # Run the agent
            from run import cmd_start
            cmd_start()

    win32serviceutil.HandleCommandLine(WeChatAgentService)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]

    if command == "install":
        install()
    else:
        print(f"Unknown command: {command}")
        print("Use: python install_windows_service.py install|remove|start|stop")
        sys.exit(1)


if __name__ == "__main__":
    main()
