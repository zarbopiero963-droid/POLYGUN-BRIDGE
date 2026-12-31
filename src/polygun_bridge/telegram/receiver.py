def build_telethon_client(api_id: int, api_hash: str, session_path: str):
    """Import Telethon lazily. Does not connect and does not send a login code."""
    if not api_id or not api_hash or not session_path:
        raise ValueError("missing telegram credentials")
    from telethon import TelegramClient

    return TelegramClient(
        session_path,
        api_id,
        api_hash,
        connection_retries=5,
        retry_delay=5,
        request_retries=0,
        flood_sleep_threshold=0,
    )
