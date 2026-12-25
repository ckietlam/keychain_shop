"""Isolated Windows storefront test. No project env files or external deliveries."""

import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from email import policy
from email.parser import BytesParser
from pathlib import Path

import MySQLdb

ROOT = Path(__file__).resolve().parents[2]
BACK = ROOT / "backend"
FRONT = ROOT / "frontend"
HOST = "127.0.0.1"
MYSQL = Path(
    os.getenv("MYSQLD_EXE", r"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe")
)


def port():
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


@contextmanager
def service(args, cwd, env):
    child = subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=None if args[0] == "node" else subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        yield child
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=15)


def wait_port(server, number):
    for _ in range(100):
        if server.poll() is not None:
            raise RuntimeError(f"Service exited before opening {number}")
        try:
            with socket.create_connection((HOST, number), timeout=0.3):
                return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError(number)


def django(env, *args):
    subprocess.run(
        [sys.executable, "-m", "django", *args],
        cwd=BACK,
        env=env,
        check=True,
        timeout=60,
    )


def verify_mail(folder, web):
    messages = [
        BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        for path in folder.glob("*.log")
    ]
    assert len(messages) == 5, f"Expected 5 emails, got {len(messages)}"
    for message in messages:
        assert message["To"] == "buyer@example.invalid"
        html = message.get_body(preferencelist=("html",)).get_content()
        assert f"{web}/order-lookup?code=MK-" in html
        assert "buyer@example.invalid" not in html
    assert sum("Thanh toán thành công" in str(m["Subject"]) for m in messages) == 1
    print("PASS: five local emails, recipient, lookup links, one payment receipt")


def main():
    if not MYSQL.is_file() or not (FRONT / "node_modules/next").is_dir():
        raise RuntimeError("Install MySQL 8.4 and frontend dependencies first")
    with (
        tempfile.TemporaryDirectory(prefix="craft3d-lab-") as tmp,
        ExitStack() as stack,
    ):
        root = Path(tmp)
        data = root / "data"
        init = root / "init.sql"
        password = secrets.token_hex(24)
        init.write_text(
            f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{password}';\n",
            encoding="ascii",
        )
        mysql = [
            str(MYSQL),
            "--no-defaults",
            f"--datadir={data}",
            "--mysqlx=OFF",
            "--skip-log-bin",
            "--innodb-buffer-pool-size=32M",
            "--console",
        ]
        subprocess.run([*mysql, "--initialize-insecure"], check=True, timeout=90)
        db = port()
        process = stack.enter_context(
            service(
                [
                    *mysql,
                    f"--init-file={init}",
                    f"--bind-address={HOST}",
                    f"--port={db}",
                ],
                root,
                None,
            )
        )
        wait_port(process, db)
        con = stack.enter_context(
            MySQLdb.connect(host=HOST, user="root", passwd=password, port=db)
        )
        cur = con.cursor()
        cur.execute("SELECT @@datadir")
        assert Path(cur.fetchone()[0]).resolve() == data.resolve()
        cur.execute(
            "CREATE DATABASE test02 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )

        def shutdown():
            try:
                cur.execute("SHUTDOWN")
            except MySQLdb.Error:
                pass
            process.wait(timeout=15)

        stack.callback(shutdown)
        api_port, web_port = port(), port()
        while web_port == api_port:
            web_port = port()
        print(f"Lab HTTP ports {api_port}, {web_port}", flush=True)
        web = f"http://{HOST}:{web_port}"
        api = f"http://{HOST}:{api_port}"
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.upper().startswith(
                ("DB_", "NEXT", "GOOGLE_", "SEPAY_", "MAIL_", "AZURE_", "DJANGO_")
            )
        }
        env.update(
            DB_HOST=HOST,
            DB_PORT=str(db),
            DB_NAME="test02",
            DB_USER="root",
            DB_PASSWORD=password,
            DATABASE_URL=f"mysql://root:{password}@{HOST}:{db}/test02",
            ADMIN_API_KEY=secrets.token_hex(32),
            INTERNAL_API_SECRET=secrets.token_hex(32),
            NEXTAUTH_SECRET=secrets.token_hex(32),
            DJANGO_SECRET_KEY=secrets.token_hex(32),
            NEXTAUTH_URL=web,
            FRONTEND_URL=web,
            NEXT_PUBLIC_API_BASE_URL=api,
            INTERNAL_API_BASE_URL=api,
            TEST02_PASSWORD="Aa1!" + secrets.token_hex(12),
            TEST02_PYTHON=sys.executable,
            SEPAY_ENV="sandbox",
            SEPAY_IPN_SECRET=secrets.token_hex(32),
            SEPAY_MERCHANT_ID="TEST02",
            SEPAY_SECRET_KEY=secrets.token_hex(32),
            MOCK_EMAIL="true",
            MAIL_HOST="local.example.invalid",
            MAIL_FROM_ADDRESS="store@example.invalid",
            STORAGE_PROVIDER="local",
            DJANGO_SETTINGS_MODULE="lab_settings",
            PYTHONPATH=tmp,
            PYTHONUTF8="1",
            NODE_ENV="development",
            NEXT_TELEMETRY_DISABLED="1",
        )
        (root / "lab_settings.py").write_text(
            "from config.settings.dev import *\n"
            "EMAIL_BACKEND='django.core.mail.backends.filebased.EmailBackend'\n"
            f"EMAIL_FILE_PATH={str(root / 'mail')!r}\n",
            encoding="utf-8",
        )
        django(env, "migrate", "--noinput", "--verbosity=0")
        django(env, "seed_demo")
        django(
            env,
            "shell",
            "-c",
            "import os; from apps.accounts.services import save_account; "
            "save_account(dict(email='admin@example.invalid', role='admin', "
            "password=os.environ['TEST02_PASSWORD']), True)",
        )
        backend = stack.enter_context(
            service(
                [
                    sys.executable,
                    "-m",
                    "django",
                    "runserver",
                    f"{HOST}:{api_port}",
                    "--noreload",
                ],
                BACK,
                env,
            )
        )
        wait_port(backend, api_port)

        # Reuse installed packages, but copy only source into a separate Next dev directory.
        app = Path(
            stack.enter_context(tempfile.TemporaryDirectory(prefix=".lab-", dir=FRONT))
        )
        for name in (
            "app",
            "components",
            "helpers",
            "hooks",
            "lib",
            "public",
            "services",
            "types",
            "utils",
        ):
            shutil.copytree(FRONT / name, app / name)
        for name in (
            "package.json",
            "tsconfig.json",
            "Providers.tsx",
            "middleware.ts",
            "next.config.mjs",
            "postcss.config.js",
            "tailwind.config.ts",
            "typings.d.ts",
        ):
            shutil.copyfile(FRONT / name, app / name)
        (app / "lab.cjs").write_text("""
          const {startServer} = require('next/dist/server/lib/start-server');
          startServer({hostname:'127.0.0.1',port:Number(new URL(process.env.NEXTAUTH_URL).port),
                       isDev:true,dir:process.cwd(),allowRetry:false});
        """, encoding="utf-8")
        server = stack.enter_context(service(["node", "lab.cjs"], app, env))
        wait_port(server, web_port)
        subprocess.run(
            ["node", str(Path(__file__).with_name("test02-store.cjs"))],
            cwd=ROOT,
            env=env,
            check=True,
            timeout=240,
        )
        django(env, "processoutbox", "--once")
        verify_mail(root / "mail", web)


if __name__ == "__main__":
    main()
