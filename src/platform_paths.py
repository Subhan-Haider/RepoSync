import os, sys, shutil, subprocess
from pathlib import Path

def library_root():
    if os.name == 'nt':
        return Path(os.environ['LOCALAPPDATA'])/'Branchport'
    if sys.platform == 'darwin':
        return Path.home()/'Library/Application Support/Branchport'
    return Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'branchport'

def system_env():
    env = os.environ.copy()
    if getattr(sys, 'frozen', False) and sys.platform.startswith('linux'):
        env.pop('LD_LIBRARY_PATH', None)
        if env.get('LD_LIBRARY_PATH_ORIG'):
            env['LD_LIBRARY_PATH'] = env['LD_LIBRARY_PATH_ORIG']
    return env

def open_folder(path):
    if os.name == 'nt':
        return os.startfile(path)
    if not Path(path).is_dir():
        raise OSError('Folder unavailable')
    subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open', str(path)],env=system_env())

def launch_tool(path, tool):
    if sys.platform=='darwin':
        args=['open','-a','Terminal' if tool=='Terminal' else 'Visual Studio Code',str(path)]
    elif tool=='Terminal':
        args=[next((t for t in ('x-terminal-emulator','gnome-terminal','konsole','xterm') if shutil.which(t)),None)]
    else:
        args=['code',str(path)]
    if not args[0] or not shutil.which(args[0]):
        raise ValueError('Install '+tool+' and make it available on PATH.')
    subprocess.Popen(args,cwd=path,env=system_env())

def mounts():
    from PySide6.QtCore import QStorageInfo
    result={}
    for volume in QStorageInfo.mountedVolumes():
        root=volume.rootPath()
        if not volume.isValid() or not volume.isReady() or not root:
            continue
        if root.startswith(('/proc/', '/sys/', '/dev/', '/System/Volumes/')):
            continue
        try:
            identity=getattr(os.statvfs(root),'f_fsid',os.stat(root).st_dev)
        except (OSError, AttributeError):
            continue
        result[f'{identity:x} @ {root}']=root
    return result

def volume_for(path, drives):
    matches=[(key,root) for key,root in drives.items() if path.is_relative_to(root)]
    if not matches:
        raise OSError('Drive offline')
    key,root=max(matches,key=lambda pair:len(pair[1]))
    if root=='/' and str(path).startswith(('/Volumes/', '/media/', '/run/media/', '/mnt/')):
        raise OSError('Mount the external drive first')
    return key
