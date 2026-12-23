"""Bound Git CPU and pace encrypted GitHub traffic without terminating TLS."""
import ctypes,select,socket,threading,time
from contextlib import contextmanager

class Budget:
    def __init__(self):
        self.lock=threading.Lock()
        self.next=0
        self.speed=0
        self.job=None
        self.percent=100

    def configure(self,cfg):
        self.speed=cfg.get('bandwidth',0)*1024
        percent=cfg.get('cpu',100)
        if not hasattr(ctypes,'windll') or percent==self.percent:
            return
        api=ctypes.windll.kernel32
        if not self.job:
            api.CreateJobObjectW.restype=ctypes.c_void_p
            self.job=ctypes.c_void_p(api.CreateJobObjectW(None,None))
            if not self.job:
                raise ctypes.WinError()
        info=(ctypes.c_uint32*2)(5,percent*100)
        if not api.SetInformationJobObject(self.job,15,info,ctypes.sizeof(info)):
            raise ctypes.WinError()
        self.percent=percent

    def attach(self,process):
        if self.job and process.poll() is None:
            if not ctypes.windll.kernel32.AssignProcessToJobObject(self.job,ctypes.c_void_p(int(process._handle))):
                if process.poll() is None:
                    process.kill()
                    raise ctypes.WinError()

    def pace(self,count):
        with self.lock:
            speed=self.speed
            if not speed:
                return
            now=time.monotonic()
            self.next=max(now,self.next)+count/speed
            delay=self.next-now
        time.sleep(delay)

budget=Budget()

def relay(client):
    with client:
        client.settimeout(15)
        request=b''
        while not request.endswith(b'\r\n\r\n'):
            part=client.recv(2048)
            if not part or len(request)>8192:
                return
            request+=part
        if request.split(b' ')[:2]!=[b'CONNECT',b'github.com:443']:
            return
        with socket.create_connection(('github.com',443),timeout=30) as remote:
            client.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
            while True:
                ready,_,_=select.select([client,remote],[],[],120)
                if not ready:
                    return
                for source in ready:
                    chunk=source.recv(8192)
                    if not chunk:
                        return
                    budget.pace(len(chunk))
                    (client if source is remote else remote).sendall(chunk)

def tunnel(client):
    try:
        relay(client)
    except OSError:
        pass

@contextmanager
def throttle(env,active):
    if not active or not budget.speed:
        yield []
        return
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        listener.listen(8)
        def accept():
            while True:
                try:
                    client,_=listener.accept()
                except OSError:
                    return
                threading.Thread(target=tunnel,args=(client,),daemon=True).start()
        threading.Thread(target=accept,daemon=True).start()
        env['NO_PROXY']=''
        yield ['-c','http.proxy=http://127.0.0.1:'+str(listener.getsockname()[1])]
