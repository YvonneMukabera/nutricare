"""Start a project-only MySQL instance on loopback."""
from pathlib import Path
import os, subprocess, secrets, time
import pymysql

def start():
    root = Path('.local/desktop').resolve()
    root.mkdir(exist_ok=True,parents=True)
    data = root/'data'
    key = root/'dbkey'
    exe = os.getenv('MYSQLD',r'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe')
    opts = [exe,'--no-defaults','--datadir='+str(data),'--mysqlx=OFF','--bind-address=127.0.0.1','--port=33317','--secure-file-priv=NULL','--innodb-buffer-pool-size=32M']
    if not key.exists():
        key.write_text(secrets.token_hex(24))
    password = key.read_text().strip()
    def ready():
        try:
            pymysql.connect(host='127.0.0.1',port=33317,user='nutricare',password=password,database='nutricare',connect_timeout=2).close()
            return True
        except pymysql.err.OperationalError:
            return False
    if not ready():
        if not data.exists():
            subprocess.run(opts+['--initialize-insecure','--console'],check=True)
        init = root/'init.sql'
        if not (root/'ready').exists():
            admin = root/'admin'
            if not admin.exists():
                admin.write_text(secrets.token_hex(32))
            init.write_text(f"""ALTER USER 'root'@'localhost' IDENTIFIED BY '{admin.read_text()}';
CREATE DATABASE IF NOT EXISTS nutricare CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'nutricare'@'127.0.0.1' IDENTIFIED BY '{password}';
GRANT ALL ON nutricare.* TO 'nutricare'@'127.0.0.1';
""")
            opts.append('--init-file='+str(init))
        proc = subprocess.Popen(opts,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(90):
            time.sleep(1)
            if ready():
                (root/'ready').touch()
                init.unlink(missing_ok=True)
                break
            if proc.poll() is not None:
                raise RuntimeError('See .local/data/*.err for MySQL startup errors')
        else:
            raise TimeoutError('MySQL did not start')
    return f'mysql+pymysql://nutricare:{password}@127.0.0.1:33317/nutricare?charset=utf8mb4'

if __name__ == '__main__':
    start()
    print('MySQL ready')
