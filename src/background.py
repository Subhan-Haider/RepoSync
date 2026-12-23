"""Windows per-user startup, crash recovery and power/network policy."""
import ctypes,os,subprocess,sys,time
from pathlib import Path
if os.name=='nt':
    import winreg
    from winrt.windows.networking.connectivity import NetworkInformation,NetworkCostType,NetworkConnectivityLevel

def state(cfg):
    if os.name!='nt':
        return ''
    power=(ctypes.c_ubyte*12)()
    if cfg.get('battery') and ctypes.windll.kernel32.GetSystemPowerStatus(power) and power[0]==0:
        return 'On battery'
    try:
        profile=NetworkInformation.get_internet_connection_profile()
        if not profile or profile.get_network_connectivity_level()!=NetworkConnectivityLevel.INTERNET_ACCESS:
            return 'Offline'
        if cfg.get('metered'):
            cost=profile.get_connection_cost()
            if cost.roaming or cost.over_data_limit or cost.network_cost_type in (NetworkCostType.FIXED,NetworkCostType.VARIABLE):
                return 'Metered connection'
    except (OSError,RuntimeError):
        if cfg.get('metered'):
            return 'Connection cost unknown'
    return ''

def command():
    args=[sys.executable]
    if not getattr(sys,'frozen',False):
        pythonw=Path(sys.executable).with_name('pythonw.exe')
        if pythonw.exists():
            args[0]=str(pythonw)
        args.append(str(Path(__file__).with_name('app.py').resolve()))
    if '--portable' in sys.argv:
        args.append('--portable')
    return args

def startup(enabled):
    if os.name!='nt':return
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
        if enabled:
            winreg.SetValueEx(key,'Branchport',0,winreg.REG_SZ,subprocess.list2cmdline(command()+['--tray']))
        else:
            try:
                winreg.DeleteValue(key,'Branchport')
            except FileNotFoundError:
                pass

def supervise(old,enabled):
    if os.name!='nt':return
    if old and old.poll() is None:
        if enabled:
            return old
        old.terminate()
        old.wait(timeout=5)
    if enabled:
        env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1')
        return subprocess.Popen(command()+['--watch',str(os.getpid())],creationflags=subprocess.CREATE_NO_WINDOW,env=env)

def watch(pid):
    # A process handle stays bound to this instance even if Windows reuses the PID.
    kernel=ctypes.windll.kernel32
    kernel.OpenProcess.restype=ctypes.c_void_p
    handle=ctypes.c_void_p(kernel.OpenProcess(0x101000,False,pid))
    if not handle:
        return
    started=time.monotonic()
    code=ctypes.c_ulong()
    try:
        if kernel.WaitForSingleObject(handle,-1)!=0 or not kernel.GetExitCodeProcess(handle,ctypes.byref(code)):
            return
    finally:
        kernel.CloseHandle(handle)
    if code.value and time.monotonic()-started>=20:
        time.sleep(3)
        subprocess.Popen(command()+['--tray','--recovered'],creationflags=subprocess.CREATE_NO_WINDOW,
                         env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1'))
