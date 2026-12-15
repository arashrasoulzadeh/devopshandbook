"""Upload the static site to an existing FTP document root."""
import ftplib
from contextlib import suppress
from pathlib import Path
import re
import ssl
import sys
from uuid import uuid4

OUTPUT = Path('output')


def read_settings(path):
    settings = {}
    for number, line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, separator, value = line.removeprefix('export ').partition('=')
        key = key.strip()
        if not separator or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
            raise ValueError(f'Invalid assignment in {path} on line {number}.')
        if not key.startswith('FTP_'):
            continue
        value = value.strip()
        if value.startswith(("'", '"')):
            quote = value[0]
            match = re.fullmatch(re.escape(quote) + r'(.*?)' + re.escape(quote) + r'(?:\s*#.*)?', value)
            if not match:
                raise ValueError(f'Unclosed quoted value in {path} on line {number}.')
            value = match[1]
        else:
            value = re.split(r'\s+#', value, maxsplit=1)[0].rstrip()
        settings[key] = value

    missing = [key for key in ('FTP_HOST', 'FTP_USER', 'FTP_PASSWORD') if not settings.get(key)]
    if missing:
        raise ValueError('Missing FTP settings: ' + ', '.join(missing))
    settings.setdefault('FTP_REMOTE_DIR', 'public_html')
    if not settings['FTP_REMOTE_DIR']:
        raise ValueError('FTP_REMOTE_DIR must point to the existing document root.')
    settings.setdefault('FTP_DATA_TLS', 'true')
    if settings['FTP_DATA_TLS'] not in {'true', 'false'}:
        raise ValueError('FTP_DATA_TLS must be true or false.')
    settings.setdefault('FTP_PROTOCOL', 'ftps')
    if settings['FTP_PROTOCOL'] not in {'ftps', 'ftp'}:
        raise ValueError('FTP_PROTOCOL must be ftps (explicit TLS) or ftp.')
    try:
        settings['FTP_PORT'] = int(settings.get('FTP_PORT', '21'))
        if not 1 <= settings['FTP_PORT'] <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError('FTP_PORT must be a port number between 1 and 65535.') from None
    return settings


def ensure_directory(ftp, root, components, created):
    parent = root
    for component in components:
        child = parent.rstrip('/') + '/' + component
        if child not in created:
            ftp.cwd(parent)
            try:
                ftp.cwd(child)
            except ftplib.error_perm as error:
                if not str(error).startswith('550'):
                    raise
                ftp.mkd(component)
                ftp.cwd(child)
            created.add(child)
        parent = child
    return parent


def upload_file(ftp, local):
    temporary = '.upload-' + uuid4().hex
    try:
        with local.open('rb') as stream:
            ftp.storbinary('STOR ' + temporary, stream)
        ftp.rename(temporary, local.name)
    except ftplib.all_errors:
        with suppress(*ftplib.all_errors):
            ftp.delete(temporary)
        raise


def upload_order(path):
    if path == OUTPUT / 'index.html':
        return 3
    if path == OUTPUT / '.htaccess':
        return 2
    return int(path.suffix == '.html')


def main():
    stage = 'read .env'
    try:
        settings = read_settings(Path('.env'))
        stage = 'check build output'
        if not (OUTPUT / 'index.html').is_file():
            raise ValueError('Build output is missing. Run make update.')
        files = sorted((p for p in OUTPUT.rglob('*') if p.is_file()),
                       key=lambda p: (upload_order(p), p.as_posix()))
        stage = 'connect to FTP'
        use_tls = settings['FTP_PROTOCOL'] == 'ftps'
        client = ftplib.FTP_TLS(context=ssl.create_default_context(), timeout=45) if use_tls else ftplib.FTP(timeout=45)
        with client as ftp:
            ftp.connect(settings['FTP_HOST'], settings['FTP_PORT'])
            stage = 'authenticate to FTP'
            ftp.login(settings['FTP_USER'], settings['FTP_PASSWORD'])
            if use_tls:
                if settings['FTP_DATA_TLS'] == 'true':
                    ftp.prot_p()
                else:
                    ftp.prot_c()
            stage = 'open FTP document root'
            ftp.cwd(settings['FTP_REMOTE_DIR'])
            root = ftp.pwd()
            created = {root}
            current = root
            for number, local in enumerate(files, 1):
                relative = local.relative_to(OUTPUT)
                stage = f'upload {relative.as_posix()}'
                destination = ensure_directory(ftp, root, relative.parts[:-1], created)
                if destination != current or relative.parts[:-1]:
                    ftp.cwd(destination)
                current = destination
                upload_file(ftp, local)
                if number % 32 == 0:
                    print(f'Uploaded {number}/{len(files)} files.', flush=True)
        print(f'Uploaded {len(files)} files to the FTP document root.')
        return 0
    except FileNotFoundError:
        print(f'FTP update failed during {stage}. Check the local file or configuration.', file=sys.stderr)
    except ValueError as error:
        print(f'FTP update failed during {stage}: {error}', file=sys.stderr)
    except ssl.SSLCertVerificationError:
        print('FTP update failed: the FTPS server certificate could not be verified.', file=sys.stderr)
    except ftplib.all_errors as error:
        status = re.match(r'^\d{3}\b', str(error))
        detail = f'FTP {status[0]}' if status else type(error).__name__
        print(f'FTP update failed during {stage} ({detail}).', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
