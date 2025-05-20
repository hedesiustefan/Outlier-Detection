import os
import paramiko
import tempfile


def fetch_remote_db(
    remote_path,
    local_path,
    ssh_host,
    ssh_user,
    ssh_password=None,
    ssh_key_path=None,
    status_callback=None,
):
    if status_callback:
        status_callback(f"Connecting to {ssh_host} to download {remote_path}...")
    try:
        with paramiko.Transport((ssh_host, 22)) as transport:
            if ssh_key_path:
                private_key = paramiko.RSAKey.from_private_key_file(ssh_key_path)
                transport.connect(username=ssh_user, pkey=private_key)
            else:
                if not ssh_password:
                    raise ValueError("SSH password or key required for authentication.")
                transport.connect(username=ssh_user, password=ssh_password)
            with paramiko.SFTPClient.from_transport(transport) as sftp:
                if status_callback:
                    status_callback(f"Downloading {remote_path} to {local_path}...")
                # Download to a temporary file first
                with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                    tmp_path = tmp_file.name
                sftp.get(remote_path, tmp_path)
                # Check file size matches
                remote_size = sftp.stat(remote_path).st_size
                local_size = os.path.getsize(tmp_path)
                if remote_size != local_size:
                    os.remove(tmp_path)
                    raise IOError(
                        f"File size mismatch: remote={remote_size}, local={local_size}"
                    )
                # Move to final destination
                os.replace(tmp_path, local_path)
                # Restrict permissions (owner read/write only)
                os.chmod(local_path, 0o600)
                if status_callback:
                    status_callback(f"Download complete: {local_path}")
    except Exception as e:
        if status_callback:
            status_callback(f"Download failed: {e}")
        raise
