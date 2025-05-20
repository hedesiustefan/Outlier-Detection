import paramiko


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
        transport = paramiko.Transport((ssh_host, 22))
        if ssh_key_path:
            private_key = paramiko.RSAKey.from_private_key_file(ssh_key_path)
            transport.connect(username=ssh_user, pkey=private_key)
        else:
            transport.connect(username=ssh_user, password=ssh_password)
        sftp = paramiko.SFTPClient.from_transport(transport)
        if status_callback:
            status_callback(f"Downloading {remote_path} to {local_path}...")
        sftp.get(remote_path, local_path)
        sftp.close()
        transport.close()
        if status_callback:
            status_callback(f"Download complete: {local_path}")
    except Exception as e:
        if status_callback:
            status_callback(f"Download failed: {e}")
        raise
